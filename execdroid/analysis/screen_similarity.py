"""
Screen similarity computation for UI state comparison.

This module provides sophisticated algorithms for comparing UI states across different
screens and time points, supporting aep matching and execution validation.
"""

import logging
import numpy as np
from typing import Optional, Tuple, List, Any, Dict, Set
from functools import lru_cache
from execdroid.utils.embedding import OllamaEmbedding, LocalHuggingFaceEmbedding

logger = logging.getLogger(__name__)

# Optional import scipy for Hungarian algorithm
try:
    from scipy.optimize import linear_sum_assignment
    SCIPY_AVAILABLE = True
except ImportError:
    logger.warning("Scipy not installed. Install with: pip install scipy")
    SCIPY_AVAILABLE = False


class ScreenSimilarityComputer:
    """Compute similarity between two UI states using advanced matching algorithms."""

    DEFAULT_WEIGHTS_WITH_ID = (0.4, 0.1, 0.2, 0.2, 0.1)      # id, class, bounds, text, state
    DEFAULT_WEIGHTS_WITHOUT_ID = (0.0, 0.1, 0.4, 0.4, 0.1)   # id=0, class, bounds, text, state

    def __init__(
        self,
        match_algorithm: str = 'hungarian',
        bounds_metric: str = 'manhattan',
        iou_weight: float = 0.5,
        dist_weight: float = 0.5,
        weights_with_id: Optional[Tuple[float, float, float, float, float]] = None,
        weights_without_id: Optional[Tuple[float, float, float, float, float]] = None,
        embedding_cache_size: int = 10000,
        embedding_model: Optional[OllamaEmbedding | LocalHuggingFaceEmbedding] = None
    ):
        """Initialize similarity computer with configuration.
        
        Args:
            match_algorithm: Algorithm for element matching ('greedy' or 'hungarian')
            bounds_metric: Metric for bounds similarity ('euclidean' or 'manhattan')
            iou_weight: Weight of IoU in bounds similarity (0-1)
            dist_weight: Weight of distance in bounds
            weights_with_id: Custom weights for elements with id (must sum to 1.0)
            weights_without_id: Custom weights for elements without id (must sum to 1.0)
            embedding_cache_size: Maximum number of text embeddings to cache
            
        Raises:
            ValueError: If algorithm invalid or weights invalid
        """
        if match_algorithm not in ('greedy', 'hungarian'):
            raise ValueError(f"match_algorithm must be 'greedy' or 'hungarian', got {match_algorithm}")
        if match_algorithm == 'hungarian' and not SCIPY_AVAILABLE:
            logger.warning("scipy not installed, falling back to greedy matching")
            match_algorithm = 'greedy'

        self.match_algorithm = match_algorithm
        self.bounds_metric = bounds_metric
        self.iou_weight = iou_weight
        self.dist_weight = dist_weight

        if embedding_model is None:
            # self.embedding_model = OllamaEmbedding()
            self.embedding_model = LocalHuggingFaceEmbedding(model_path="./model/sentence-transformers/all-MiniLM-L6-v2")
        else:
            self.embedding_model = embedding_model

        # Validate and set weights
        self.weights_with_id = self._validate_weights(weights_with_id or self.DEFAULT_WEIGHTS_WITH_ID, "with_id")
        self.weights_without_id = self._validate_weights(weights_without_id or self.DEFAULT_WEIGHTS_WITHOUT_ID, "without_id")

        # Text embedding cache (LRU limited size)
        from cachetools import LRUCache
        self._text_embeddings_cache = LRUCache(maxsize=embedding_cache_size)

    @staticmethod
    def _validate_weights(weights: Tuple[float, ...], name: str) -> Tuple[float, ...]:
        """Validate that weights sum to 1.0 and are non-negative."""
        if len(weights) != 5:
            raise ValueError(f"{name} weights must have 5 elements (id, class, bounds, text, state)")
        if not all(w >= 0 for w in weights):
            raise ValueError(f"{name} weights must be non-negative")
        if abs(sum(weights) - 1.0) > 1e-6:
            raise ValueError(f"{name} weights must sum to 1.0, got {sum(weights)}")
        return weights

    def _batch_encode_texts(self, texts: List[str]) -> None:
        """Batch encode texts and cache the embeddings."""
        if not texts or self.embedding_model is None:
            logger.warning("No texts to encode or embedding model not available")
            return

        texts_to_encode = [t for t in texts if t and t not in self._text_embeddings_cache]
        if not texts_to_encode:
            return

        try:
            logger.debug(f"Batch encoding {len(texts_to_encode)} texts...")
            embeddings = self.embedding_model.encode(texts_to_encode, show_progress_bar=True)
            for text, emb in zip(texts_to_encode, embeddings):
                self._text_embeddings_cache[text] = emb
            logger.debug(f"Cached {len(texts_to_encode)} text embeddings")
        except Exception as e:
            logger.warning(f"Error in batch encoding: {e}")

    def _get_text_embedding(self, text: str) -> Optional[np.ndarray]:
        """Retrieve embedding from cache or compute on demand."""
        if not text or self.embedding_model is None:
            return None
        if text in self._text_embeddings_cache:
            return self._text_embeddings_cache[text]
        try:
            emb = self.embedding_model.encode([text])[0]
            self._text_embeddings_cache[text] = emb
            return emb
        except Exception as e:
            logger.warning(f"Failed to encode text '{text[:30]}...': {e}")
            return None

    def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate semantic similarity using cached embeddings."""
        if not text1 or not text2:
            return 1.0 if text1 == text2 else 0.0
        if text1 == text2:
            return 1.0

        emb1 = self._get_text_embedding(text1)
        emb2 = self._get_text_embedding(text2)
        if emb1 is None or emb2 is None:
            return 1.0 if text1 == text2 else 0.0

        try:
            return self.embedding_model.similarity(emb1, emb2)
        except Exception as e:
            logger.warning(f"Cosine similarity error: {e}")
            return 1.0 if text1 == text2 else 0.0

    def _extract_element_identifiers(
        self,
        ui_state: List[Dict],
        screen_width: int,
        screen_height: int
    ) -> Set[Tuple[str, str, str, str, Tuple[float, float, float, float]]]:
        """Extract element identifiers from UI state."""
        elements = set()
        for e in ui_state:
            resource_id = e.get('resourceId', '')
            class_name = e.get('className', '')
            text = e.get('text', '')
            state = e.get('state_desc', '')

            bounds_str = e.get('bounds', '')
            if bounds_str and screen_width > 0 and screen_height > 0:
                try:
                    coords = list(map(int, bounds_str.split(',')))
                    if len(coords) == 4:
                        x1, y1, x2, y2 = coords
                        rel_x1 = x1 / screen_width
                        rel_y1 = y1 / screen_height
                        rel_x2 = x2 / screen_width
                        rel_y2 = y2 / screen_height
                        relative_bounds = (
                            round(rel_x1, 4),
                            round(rel_y1, 4),
                            round(rel_x2, 4),
                            round(rel_y2, 4)
                        )
                    else:
                        relative_bounds = (0.0, 0.0, 0.0, 0.0)
                except (ValueError, ZeroDivisionError):
                    relative_bounds = (0.0, 0.0, 0.0, 0.0)
            else:
                relative_bounds = (0.0, 0.0, 0.0, 0.0)

            elements.add((resource_id, class_name, text, state, relative_bounds))

        return elements

    def _bounds_similarity(
        self,
        bounds1: Tuple[float, float, float, float],
        bounds2: Tuple[float, float, float, float],
        metric: str
    ) -> float:
        """Compute similarity between two normalized bounds."""
        left = max(bounds1[0], bounds2[0])
        right = min(bounds1[2], bounds2[2])
        top = max(bounds1[1], bounds2[1])
        bottom = min(bounds1[3], bounds2[3])
        if right > left and bottom > top:
            intersection = (right - left) * (bottom - top)
        else:
            intersection = 0.0
        area1 = (bounds1[2] - bounds1[0]) * (bounds1[3] - bounds1[1])
        area2 = (bounds2[2] - bounds2[0]) * (bounds2[3] - bounds2[1])
        union = area1 + area2 - intersection
        iou = intersection / union if union > 0 else 0.0
        
        # Center point distance
        cx1 = (bounds1[0] + bounds1[2]) / 2
        cy1 = (bounds1[1] + bounds1[3]) / 2
        cx2 = (bounds2[0] + bounds2[2]) / 2
        cy2 = (bounds2[1] + bounds2[3]) / 2

        if metric == 'euclidean':
            distance = ((cx1 - cx2) ** 2 + (cy1 - cy2) ** 2) ** 0.5
            max_dist = 2 ** 0.5
        elif metric == 'manhattan':
            distance = abs(cx1 - cx2) + abs(cy1 - cy2)
            max_dist = 2.0
        else:
            raise ValueError(f"Unsupported bounds metric: {metric}")
        
        return self.dist_weight * max(0.0, 1.0 - distance / max_dist) + self.iou_weight * iou

    def _element_similarity(
        self,
        e1: Tuple[str, str, str, str, Tuple[float, float, float, float]],
        e2: Tuple[str, str, str, str, Tuple[float, float, float, float]]
    ) -> float:
        """Compute weighted similarity between two elements."""
        resource_id1, class_name1, text1, state1, bounds1 = e1
        resource_id2, class_name2, text2, state2, bounds2 = e2

        # Check if element is a View
        is_view1 = (class_name1 == 'View')
        is_view2 = (class_name2 == 'View')

        # Feature similarities
        id_sim = 1.0 if resource_id1 == resource_id2 else 0.0
        class_sim = 1.0 if class_name1 == class_name2 else 0.0
        state_sim = 1.0 if state1 == state2 else 0.0

        # Continuous bounds similarity
        bounds_sim = self._bounds_similarity(bounds1, bounds2, self.bounds_metric)

        # Text similarity with View special handling
        if is_view1 and is_view2:
            text_sim = 1.0
        elif is_view1 or is_view2:
            text_sim = 0.0
        else:
            text_sim = self._calculate_text_similarity(text1, text2)

        # Choose weight set based on whether elements have resource IDs
        has_id_1 = bool(resource_id1)
        has_id_2 = bool(resource_id2)
        if has_id_1 and has_id_2:
            w_id, w_class, w_bounds, w_text, w_state = self.weights_with_id
        elif not has_id_1 and not has_id_2:
            w_id, w_class, w_bounds, w_text, w_state = self.weights_without_id
        else:
            w_id = (self.weights_with_id[0] + self.weights_without_id[0]) / 2
            w_class = (self.weights_with_id[1] + self.weights_without_id[1]) / 2
            w_bounds = (self.weights_with_id[2] + self.weights_without_id[2]) / 2
            w_text = (self.weights_with_id[3] + self.weights_without_id[3]) / 2
            w_state = (self.weights_with_id[4] + self.weights_without_id[4]) / 2

        return (w_id * id_sim +
                w_class * class_sim +
                w_bounds * bounds_sim +
                w_text * text_sim + w_state * state_sim)

    @lru_cache(maxsize=1024)
    def _cached_ui_similarity(
        self,
        elements1_tuple: Tuple[Tuple[str, str, str, str, Tuple[float, float, float, float]], ...],
        elements2_tuple: Tuple[Tuple[str, str, str, str, Tuple[float, float, float, float]], ...],
    ) -> float:
        """Cached calculation of UI similarity using selected matching algorithm."""
        if not elements1_tuple or not elements2_tuple:
            return 0.0

        elems1 = list(elements1_tuple)
        elems2 = list(elements2_tuple)

        if self.match_algorithm == 'greedy':
            return self._greedy_matching_similarity(elems1, elems2)
        else:
            return self._hungarian_matching_similarity(elems1, elems2)

    def _greedy_matching_similarity(
        self,
        elems1: List[Tuple[str, str, str, str, Tuple[float, float, float, float]]],
        elems2: List[Tuple[str, str, str, str, Tuple[float, float, float, float]]]
    ) -> float:
        """Greedy matching: each elem1 picks its best match in elem2."""
        total_sim = 0.0
        for e1 in elems1:
            best = 0.0
            for e2 in elems2:
                sim = self._element_similarity(e1, e2)
                if sim > best:
                    best = sim
            total_sim += best
        return total_sim / len(elems1) if elems1 else 0.0

    def _hungarian_matching_similarity(
        self,
        elems1: List[Tuple[str, str, str, str, Tuple[float, float, float, float]]],
        elems2: List[Tuple[str, str, str, str, Tuple[float, float, float, float]]]
    ) -> float:
        """Hungarian matching: one-to-one assignment maximizing total similarity."""
        n, m = len(elems1), len(elems2)
        cost = [[1.0 - self._element_similarity(e1, e2) for e2 in elems2] for e1 in elems1]

        row_ind, col_ind = linear_sum_assignment(cost)
        matched_pairs = len(row_ind)
        total_sim = sum(1.0 - cost[row_ind[i]][col_ind[i]] for i in range(matched_pairs))

        return total_sim / max(n, m) if max(n, m) > 0 else 0.0

    def calculate_ui_similarity(
        self, 
        ui_state1: List[Dict], 
        ui_state2: List[Dict], 
        screen_width1: int, 
        screen_height1: int, 
        screen_width2: int, 
        screen_height2: int
    ) -> float:
        """Calculate similarity between two UI states."""
        if not ui_state1 or not ui_state2:
            return 0.0

        elements1 = self._extract_element_identifiers(ui_state1, screen_width1, screen_height1)
        elements2 = self._extract_element_identifiers(ui_state2, screen_width2, screen_height2)

        return self._cached_ui_similarity(
            tuple(sorted(elements1)),
            tuple(sorted(elements2))
        )

    def calculate_all_similarities(
        self, 
        ui_states: List[Dict[str, Any]], 
        screen_width: List[int], 
        screen_height: List[int]
    ) -> List[List[float]]:
        """Calculate similarity matrix for all UI states with batch text encoding."""
        n = len(ui_states)
        if n == 0:
            return []

        # Collect all texts for batch encoding
        all_texts = set()
        for state in ui_states:
            for elem in state:
                if elem.get('className') != 'View' and elem.get('text'):
                    all_texts.add(elem['text'])

        if all_texts:
            self._batch_encode_texts(list(all_texts))

        # Initialize similarity matrix
        sim_mat = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
        for i in range(n):
            for j in range(i + 1, n):
                sim = self.calculate_ui_similarity(
                    ui_states[i], ui_states[j], 
                    screen_width[i], screen_height[i], 
                    screen_width[j], screen_height[j]
                )
                sim_mat[i][j] = sim
                sim_mat[j][i] = sim

        logger.debug(f"Calculated {n}x{n} similarity matrix")
        return sim_mat
