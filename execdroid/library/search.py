"""
AEP library search and retrieval functionality.

Provides semantic search using embeddings, keyword matching, and LLM-based selection.
"""

import json
import logging
import numpy as np
from typing import Any, Dict, List, Optional, Set, Tuple

from sentence_transformers import CrossEncoder

from execdroid.core.aep import AEP, AEPLevel
from execdroid.library.metadata import AEPMetadata
from execdroid.utils.embedding import OllamaEmbedding, LocalHuggingFaceEmbedding
from execdroid.utils.keywords import KeywordExtractor

logger = logging.getLogger("ExecDroid.library.search")


class AEPSearchEngine:
    """Handles aep search and retrieval operations."""
    
    def __init__(
        self,
        embedding_model: OllamaEmbedding | LocalHuggingFaceEmbedding,
        cross_encoder_path: str,
        llm_api_key: str = None,
        llm_api_base: str = None,
        llm_model: str = "qwen3-coder-plus"
    ):
        self.model = embedding_model
        self.keyword_extractor = KeywordExtractor()
        self._cross_encoder = CrossEncoder(cross_encoder_path)
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model
    
    def search_aeps(
        self,
        query: str,
        aep_metadata: Dict[str, AEPMetadata],
        aep_loader,
        cos_top_k: int = 20,
        rerank_top_k: int = 5,
        similarity_threshold: float = 0.3
    ) -> List[Tuple[AEP, float]]:
        """Search for aeps using keyword + embedding + reranking."""
        keywords = self.keyword_extractor.extract(query)
        keywords_lower = [kw.lower() for kw in keywords]
        
        candidate_names = set()
        
        for aep_name, metadata in aep_metadata.items():
            tags_lower = [tag.lower() for tag in metadata.tags]
            
            for kw in keywords_lower:
                if kw in tags_lower:
                    candidate_names.add(aep_name)
                    break
        
        if not candidate_names:
            logger.info(f"No keyword matches for query '{query}', using all aeps")
            candidate_names = set(aep_metadata.keys())
        else:
            logger.info(
                f"Filtered {len(candidate_names)} aeps from "
                f"{len(aep_metadata)} using keywords: {keywords}"
            )
        
        query_embedding = self.model.encode([query])[0]
        
        coarse_results = []
        for aep_name in candidate_names:
            metadata = aep_metadata[aep_name]
            
            if metadata.embedding is None:
                continue
            
            aep_embedding = np.array(metadata.embedding)
            similarity = self.model.similarity(query_embedding, aep_embedding)
            
            if similarity >= similarity_threshold:
                aep = aep_loader(aep_name, metadata.level)
                if aep:
                    coarse_results.append((aep, similarity))
        
        reranked_results = self._rerank_candidates(query, coarse_results[:cos_top_k], top_k=rerank_top_k)

        level_priority = {
            AEPLevel.WORKFLOW: 3,
            AEPLevel.REASONING: 2,
            AEPLevel.COMPOSITE: 1,
        }
        
        reranked_results_with_levels = []
        for aep, score in reranked_results:
            # Use aep.aep_level directly instead of metadata.level for consistency
            if aep.aep_level == AEPLevel.WORKFLOW:
                reranked_results_with_levels.append((aep, score, aep.aep_level))
            else:
                logger.debug(f"Filtering out non-WORKFLOW aep: {aep.name} (level: {aep.aep_level.value})")
        
        if not reranked_results_with_levels:
            logger.warning("No WORKFLOW aeps found in reranked results, returning empty list")
            return []
             
        reranked_results_with_levels.sort(key=lambda x: (level_priority[x[2]], x[1]), reverse=True)
        
        logger.info(f"Final filtered results (WORKFLOW only): {[(s.name, sc) for s, sc, _ in reranked_results_with_levels]}")
        return [(aep, score) for aep, score, _ in reranked_results_with_levels]
    
    def _rerank_candidates(self, query: str, candidates: List[Tuple[AEP, float]], top_k=5) -> List[Tuple[AEP, float]]:
        """Use Cross-Encoder to rerank candidates."""
        if not candidates:
            return []

        pairs = [(query, cand[0].history[-1] if cand[0].aep_level == AEPLevel.WORKFLOW else cand[0].description) for cand in candidates]
        scores = self._cross_encoder.predict(pairs, show_progress_bar=False)

        scored = [(candidates[i][0], float(scores[i])) for i in range(len(candidates))]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]
    
    def build_aep_selector_context(self, candidates: List[Tuple[AEP, float]]) -> str:
        """Build hierarchical context for LLM aep selection."""
        groups = {
            AEPLevel.WORKFLOW: [],
            AEPLevel.REASONING: [],
            AEPLevel.COMPOSITE: [],
        }
        for aep, score in candidates:
            logger.info(f"{aep.name}: {score:.3f}")
            groups[aep.aep_level].append((aep, score))

        parts = []
        level_order = [AEPLevel.WORKFLOW, AEPLevel.REASONING, AEPLevel.COMPOSITE]
        for level in level_order:
            items = groups[level]
            if not items:
                continue
            parts.append(f"\n## {level.value.upper()} AEPs ##")
            for i, (aep, score) in enumerate(items, 1):
                param = ", ".join([f"{p.name}: {p.param_type} default: {p.default_value}" for p in aep.parameters])
                parts.append(
                    f"  [{i}] Name: {aep.name}\n"
                    f"      Description: {aep.description}\n"
                    f"      Parameters: {param}\n"
                    # f"      Score: {score:.3f}"
                )
        return "\n".join(parts)
    
    async def llm_select_aep_and_params(
        self,
        context: str,
        candidates: List[AEP],
        query: str
    ) -> Tuple[Optional[AEP], Dict[str, Any], Dict[str, int]]:
        """Use LLM to select the most appropriate aep and extract parameters.
        
        Returns:
            Tuple containing:
                - Selected aep (or None)
                - Extracted parameters
                - Token usage dict with keys: prompt_tokens, completion_tokens, total_tokens
        """
        if not candidates:
            return None, {}, {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

        from openai import AsyncOpenAI
        client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)

        system_prompt = """
You are a strict aep selector for mobile task automation.

## RULES (must follow, never violate)
1. Only select a aep if the user query's intent **exactly matches** the aep description.
2. If the aep's description contains a hardcoded location (e.g., "Malbun"), the user must request that exact location. Otherwise return "NONE".
3. For every parameter listed in the aep's `Parameters` array, you must extract a concrete value from the user query. If any parameter is missing, do NOT select that aep. You must follow the parameter types strictly (e.g., if a parameter is of type "integer", you must extract an integer value).
4. The format of the parameters must comply with default.
5. Return ONLY a valid JSON object with keys: "selected_aep_name" (string or "NONE") and "parameters" (dictionary).
6. No markdown, no explanation, no extra text.

## OUTPUT FORMAT EXAMPLE
{"selected_aep_name": "aep_name", "parameters": {"param1": x, "param2": y}}
If no aep fits: {"selected_aep_name": "NONE", "parameters": {}}
"""

        user_prompt = f"""
QUERY DESCRIPTION: "{query}"

CANDIDATE AEPS:
{context}
"""
        logger.info(f" LLM PROMPT:\n {user_prompt}")
        try:
            response = await client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,
            )
            
            # Extract token usage information
            token_usage = {
                "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                "total_tokens": response.usage.total_tokens if response.usage else 0
            }
            logger.info(f"LLM token usage - Prompt: {token_usage['prompt_tokens']}, "
                       f"Completion: {token_usage['completion_tokens']}, "
                       f"Total: {token_usage['total_tokens']}")
            
            content = response.choices[0].message.content.strip()
            logger.info(f"LLM selection response: {content}")
            import re
            
            # Remove markdown code blocks if present
            content = re.sub(r'^```(?:json)?\s*|\s*```$', '', content, flags=re.MULTILINE)
            # Remove <think> tags and their content
            content = re.sub(r'<think>.*?</think>', '', content, flags=re.DOTALL)
            # Remove any other common XML-like tags
            content = re.sub(r'<thinking>.*?</thinking>', '', content, flags=re.DOTALL)
            content = content.strip()
            
            try:
                result = json.loads(content)
            except json.JSONDecodeError as e:
                logger.warning(f"Initial JSON parsing failed: {e}")
                # Try to extract JSON object from the response
                match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content)
                if match:
                    try:
                        result = json.loads(match.group())
                    except json.JSONDecodeError:
                        logger.error(f"Failed to parse extracted JSON: {match.group()}")
                        return None, {}, token_usage
                else:
                    logger.error(f"Failed to find JSON in LLM response: {content}")
                    return None, {}, token_usage

            selected_name = result.get("selected_aep_name", "NONE")
            parameters = result.get("parameters", {})

            if selected_name == "NONE":
                logger.info("LLM selected 'NONE', returning None")
                return None, {}, token_usage

            for aep in candidates:
                if aep.name == selected_name:
                    return aep, parameters, token_usage

            logger.warning(f"LLM selected unknown aep '{selected_name}', falling back to top-1")
            return candidates[0], parameters, token_usage

        except Exception as e:
            logger.error(f"LLM aep selection failed: {e}")
            return None, {}, {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
