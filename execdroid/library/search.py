"""
AEP library search and retrieval functionality.

Provides semantic search using embeddings, keyword matching, and LLM-based selection.
"""

import json
import logging
import re
import numpy as np
from typing import Any, Dict, List, Optional, Tuple

from sentence_transformers import CrossEncoder

from execdroid.core.aep import AEP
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
            logger.info("No keyword matches; using all AEPs")
            candidate_names = set(aep_metadata.keys())
        else:
            logger.info(
                f"Filtered {len(candidate_names)} aeps from "
                f"{len(aep_metadata)} using keyword matching"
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
                aep = aep_loader(aep_name)
                if aep:
                    coarse_results.append((aep, similarity))
        
        coarse_results.sort(key=lambda item: (-float(item[1]), item[0].name))
        return self._rerank_candidates(query, coarse_results[:cos_top_k], top_k=rerank_top_k)

    def _rerank_candidates(self, query: str, candidates: List[Tuple[AEP, float]], top_k=5) -> List[Tuple[AEP, float]]:
        """Use Cross-Encoder to rerank candidates."""
        if not candidates:
            return []

        pairs = [(query, cand[0].history[-1] if cand[0].history else cand[0].description) for cand in candidates]
        scores = self._cross_encoder.predict(pairs, show_progress_bar=False)

        scored = [(candidates[i][0], float(scores[i])) for i in range(len(candidates))]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]
    
    def build_aep_selector_context(self, candidates: List[Tuple[AEP, float]]) -> str:
        """Build context for selection from executable AEPs."""
        parts = []
        for i, (aep, score) in enumerate(candidates, 1):
            param = ", ".join(
                f"{p.name}: {getattr(p.param_type, 'value', p.param_type)} example: {p.default_value}"
                for p in aep.parameters
            )
            parts.append(f"[{i}] Name: {aep.name}\nDescription: {aep.description}\nParameters: {param}\n")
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
        token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        if not candidates:
            return None, {}, token_usage

        from openai import AsyncOpenAI

        system_prompt = """
You are a strict aep selector for mobile task automation.

## RULES (must follow, never violate)
1. Only select a aep if the user query's intent **exactly matches** the aep description.
2. If the aep's description contains a hardcoded location (e.g., "Malbun"), the user must request that exact location. Otherwise return "NONE".
3. For every parameter listed in the aep's `Parameters` array, you must extract a concrete value from the user query. If any parameter is missing, do NOT select that aep. You must follow the parameter types strictly (e.g., if a parameter is of type "integer", you must extract an integer value).
   list[T] means a homogeneous list of any length; list[T1,T2,...] with two or more types means a fixed-length list matching types by position. Nested types are allowed.
4. Use the examples only as format guidance. Never fill a missing parameter with a historical example.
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
        logger.debug("Requesting AEP selection from LLM")
        try:
            client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)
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
            
            if not response.choices:
                logger.warning("LLM returned no selection choices")
                return None, {}, token_usage
            content = response.choices[0].message.content
            if not isinstance(content, str) or not content.strip():
                logger.warning("LLM returned no selection content")
                return None, {}, token_usage

            logger.debug("Received AEP selection response")
            result = self._parse_selection_response(content)
            if not isinstance(result, dict):
                logger.warning("LLM selection must be a JSON object")
                return None, {}, token_usage

            selected_name = result.get("selected_aep_name")
            parameters = result.get("parameters")
            if not isinstance(selected_name, str) or not isinstance(parameters, dict):
                logger.warning("Invalid AEP selection name or parameters")
                return None, {}, token_usage
            if selected_name == "NONE":
                return None, {}, token_usage

            for aep in candidates:
                if aep.name == selected_name:
                    validation = aep.validate_parameters(parameters)
                    if not validation["valid"]:
                        logger.warning("Invalid parameters for AEP '%s' (%d validation errors)",
                                       aep.name, len(validation["errors"]))
                        return None, {}, token_usage
                    return aep, parameters, token_usage

            logger.warning(f"LLM selected unknown aep '{selected_name}'")
            return None, {}, token_usage

        except Exception as e:
            logger.error(f"LLM aep selection failed: {e}")
            return None, {}, token_usage

    @staticmethod
    def _parse_selection_response(content: str) -> Any:
        """Parse a complete JSON response, optionally wrapped by model formatting."""
        content = content.strip()
        # Remove only leading reasoning blocks, not text inside JSON values.
        content = re.sub(
            r"^(?:<(think|thinking)>.*?</\1>\s*)+",
            "", content, flags=re.DOTALL,
        ).strip()
        fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", content, flags=re.DOTALL | re.IGNORECASE)
        if fenced:
            content = fenced.group(1)

        def reject_constant(value):
            raise ValueError(f"Invalid JSON constant: {value}")

        def unique_keys(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError(f"Duplicate JSON key: {key}")
                result[key] = value
            return result

        # Do not recover an arbitrary inner object from malformed output.
        return json.loads(content, parse_constant=reject_constant, object_pairs_hook=unique_keys)
