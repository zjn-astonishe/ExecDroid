"""
Trajectory merging utilities using dynamic programming and LLM.

This module provides tools for:
- Merging similar actions based on UI state analysis
- Using LLM for semantic grouping
- Dynamic programming optimization for segmentation
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from openai import AsyncOpenAI

from execdroid.trajectory.actions import SubGoal
from execdroid.trajectory.loader import TrajectoryLoader
from execdroid.analysis.screen_similarity import ScreenSimilarityComputer

logger = logging.getLogger(__name__)


class TrajectoryMerger:
    """
    Merge similar actions in trajectories based on UI state analysis.
    """
    
    def __init__(
        self,
        segment_penalty: float = 0.3,
        match_algorithm: str = 'hungarian',
        bounds_metric: str = 'manhattan',
        iou_weight: float = 0.5,
        dist_weight: float = 0.5,
        weights_with_id: Optional[Tuple[float, float, float, float, float]] = None,
        weights_without_id: Optional[Tuple[float, float, float, float, float]] = None,
        embedding_cache_size: int = 10000,
        embedding_model: Optional[Any] = None,
        llm_api_key: Optional[str] = None,
        llm_api_base: Optional[str] = None,
        llm_model: str = "gpt-4",
    ):
        """Initialize merger with configuration."""
        if segment_penalty < 0:
            raise ValueError(f"segment_penalty must be non-negative, got {segment_penalty}")

        self.segment_penalty = segment_penalty
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model
        
        self.similarity_computer = ScreenSimilarityComputer(
            match_algorithm=match_algorithm,
            bounds_metric=bounds_metric,
            iou_weight=iou_weight,
            dist_weight=dist_weight,
            weights_with_id=weights_with_id,
            weights_without_id=weights_without_id,
            embedding_cache_size=embedding_cache_size,
            embedding_model=embedding_model
        )

    def _clean_ui_element(self, element: Dict[str, Any]) -> Dict[str, Any]:
        """Remove unnecessary fields from UI element."""
        cleaned = {k: v for k, v in element.items() if k not in ('children',)}
        return cleaned

    def _merge_ui_states(self, ui_states: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Merge multiple UI states into one by union of unique elements."""
        if not ui_states:
            return []

        unique = {}
        for state in ui_states:
            for elem in state:
                key = (
                    elem.get('index', ''),
                    elem.get('resourceId', ''),
                    elem.get('className', ''),
                    elem.get('text', '')
                )
                if key not in unique:
                    unique[key] = self._clean_ui_element(elem)
        return list(unique.values())

    async def merge_subgoals(
        self,
        subgoals: List[SubGoal],
    ) -> List[Dict[str, Any]]:
        """Merge subgoals using LLM-based semantic grouping."""
        if not subgoals:
            return []

        n = len(subgoals)
        if n == 1:
            sub_dict = subgoals[0].to_dict()
            app_state = sub_dict.pop('app_state', {})
            return [{
                'type': 'standalone',
                'step': sub_dict,
                'app_state': app_state,
            }]

        segments = await self.merge_llm(subgoals, self.llm_api_key, self.llm_api_base, self.llm_model)

        steps = []
        for segment_indices in segments:
            if len(segment_indices) == 1:
                idx = segment_indices[0]
                sub_dict = subgoals[idx].to_dict()
                app_state = sub_dict.pop('app_state', {})
                steps.append({
                    'type': 'standalone',
                    'step': sub_dict,
                    'app_state': app_state,
                })
            else:
                ui_states_to_merge = [subgoals[idx].app_state.get('ui_state', []) for idx in segment_indices]
                merged_ui = self._merge_ui_states(ui_states_to_merge)
                pkgs = []
                acts = []
                for idx in segment_indices:
                    pkg = subgoals[idx].app_state.get('package_name', '')
                    if pkg not in pkgs:
                        pkgs.append(pkg)
                    act = subgoals[idx].app_state.get('activity_name', '')
                    if act not in acts:
                        acts.append(act)

                from collections import Counter
                merged_app_state = {
                    'package_name': Counter(pkgs).most_common(1)[0][0] if len(pkgs) > 1 else pkgs[0],
                    'activity_name': Counter(acts).most_common(1)[0][0] if len(acts) > 1 else acts[0],
                    'ui_state': merged_ui,
                }

                merged_steps = []
                for idx in segment_indices:
                    step_dict = subgoals[idx].to_dict()
                    step_dict.pop('app_state', None)
                    merged_steps.append(step_dict)

                steps.append({
                    'type': 'merged',
                    'steps': merged_steps,
                    'app_state': merged_app_state,
                })

        logger.debug(f"Merged {n} subgoals into {len(steps)} groups")
        return steps

    def _extract_response_text(self, completion: Any) -> str:
        """Extract raw text from OpenAI Responses or chat completion outputs."""
        output_text = getattr(completion, "output_text", None)
        if isinstance(output_text, str):
            return output_text.strip()

        output_items = getattr(completion, "output", None)
        if output_items:
            texts = []
            try:
                for item in output_items:
                    item_content = getattr(item, "content", None)
                    if item_content is None and isinstance(item, dict):
                        item_content = item.get("content")
                    if not item_content:
                        continue
                    if isinstance(item_content, list):
                        for part in item_content:
                            text_val = getattr(part, "text", None)
                            if text_val is None and isinstance(part, dict):
                                text_val = part.get("text")
                            if text_val:
                                texts.append(text_val)
                    else:
                        text_val = getattr(item_content, "text", None)
                        if text_val is None and isinstance(item_content, dict):
                            text_val = item_content.get("text")
                        if text_val:
                            texts.append(text_val)
                if texts:
                    return "".join(texts).strip()
            except Exception:
                logger.debug("Failed to parse completion.output", exc_info=True)

        choices = getattr(completion, "choices", None)
        if choices:
            try:
                first_choice = choices[0]
                text_attr = getattr(first_choice, "text", None)
                if text_attr is None and isinstance(first_choice, dict):
                    text_attr = first_choice.get("text")
                if isinstance(text_attr, str):
                    return text_attr.strip()

                message = getattr(first_choice, "message", None)
                if message is None and isinstance(first_choice, dict):
                    message = first_choice.get("message")
                if message:
                    message_content = getattr(message, "content", None)
                    if message_content is None and isinstance(message, dict):
                        message_content = message.get("content")
                    if isinstance(message_content, str):
                        return message_content.strip()
                    if isinstance(message_content, list):
                        parts = []
                        for part in message_content:
                            text_val = getattr(part, "text", None)
                            if text_val is None and isinstance(part, dict):
                                text_val = part.get("text")
                            if text_val:
                                parts.append(text_val)
                        if parts:
                            return "".join(parts).strip()
            except Exception:
                logger.debug("Failed to parse choices message content", exc_info=True)

        content_attr = getattr(completion, "content", None)
        if isinstance(content_attr, str):
            return content_attr.strip()

        raise ValueError("Could not extract text from LLM response")


    async def merge_llm(
        self, 
        subgoals: List[SubGoal],
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str
    ) -> List[List[int]]:
        """Merge subgoals using LLM-based summarization and clustering."""
        
        if not subgoals:
            return []
        
        subgoal_descriptions = []
        for idx, sg in enumerate(subgoals):
            subgoal_descriptions.append({
                "index": idx,
                "thought": sg.thought,
                "description": sg.description,
            })
        
        try:
            client = AsyncOpenAI(api_key=llm_api_key, base_url=llm_api_base)
        except Exception as e:
            logger.warning(f"Could not initialize LLM client: {e}")
            return [[i] for i in range(len(subgoals))]
        
        system_prompt = """
You are an expert at understanding mobile automation workflows. Group similar subgoals together based on semantic meaning and purpose.

Rules:
- Group subgoals with similar purposes
- Sequential subgoals forming a logical workflow should be grouped
- Each index must appear exactly once
- Avoid mixing unrelated tasks

Respond with a JSON object containing an array named "groups", where each group is an array of indices.

Expected JSON response format:
{
  "groups": [
    [0, 1, 4],
    [2, 3],
    [5, 6, 7]
  ]
}
"""
        user_prompt = f"""
Subgoals:
{json.dumps(subgoal_descriptions, indent=2)}
"""
        try:
            completion = await client.chat.completions.create(
                model=llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=1000,
                response_format={"type": "json_object"}
            )

            # completion = await client.responses.create(
            #     # model="qwen3.6-plus",
            #     model = llm_model,
            #     input=[
            #         {"role": "system", "content": system_prompt},
            #         {"role": "user", "content": user_prompt},
            #     ],
            #     max_output_tokens=4096,
            # )

            response_text = self._extract_response_text(completion)
            # response_text = completion.choices[0].message.content.strip()
            result = json.loads(response_text)
            
            if "groups" in result:
                groups = result["groups"]
                all_indices = [idx for group in groups for idx in group]
                if sorted(all_indices) == sorted(range(len(subgoals))) and len(all_indices) == len(subgoals):
                    logger.debug(f"LLM-based merging completed, created {len(groups)} groups")
                    return groups
                    
        except Exception as e:
            logger.error(f"Error during LLM-based merging: {e}")
            
        return [[i] for i in range(len(subgoals))]

    async def process_trajectory(self, trajectory_dir: Path) -> Dict[str, Any]:
        """Process a trajectory and merge similar actions."""
        logger.debug(f"Processing trajectory: {trajectory_dir}")

        try:
            loader = TrajectoryLoader(trajectory_dir, use_ocr=False)
            trajectory = loader.load_trajectory()
            ui_states, final_ui_state = loader.load_all_ui_states()
            subgoals = loader.load_subgoals(trajectory['events'], ui_states)
            
            merged = await self.merge_subgoals(subgoals)

            return {'steps': merged, 'final_ui_state': final_ui_state}

        except Exception as e:
            logger.error(f"Error processing trajectory: {e}")
            raise
