"""
Intelligent clustering engine for SocialPulse-CLI.

Groups related items across sources using keyword-overlap similarity
(Jaccard similarity on keyword sets). Items with similarity above a
configurable threshold are merged into topic clusters.
"""

import uuid
from collections import Counter
from typing import Any, Dict, List, Optional, Set


class ClusteringError(Exception):
    """Raised when clustering operations fail."""

    pass


class TopicCluster:
    """Represents a group of related items that discuss the same topic.

    Attributes:
        id: Unique cluster identifier (UUID string).
        representative_title: Best title representing the cluster topic.
        items: List of item dicts belonging to this cluster.
        combined_score: Aggregated score from all items.
        top_keywords: Top keywords across all cluster items.
        sources: Set of source identifiers present in this cluster.
    """

    def __init__(
        self,
        items: Optional[List[Dict[str, Any]]] = None,
        cluster_id: Optional[str] = None,
    ) -> None:
        """Initialize a topic cluster.

        Args:
            items: Optional initial list of items.
            cluster_id: Optional explicit ID; defaults to a new UUID.
        """
        self.id: str = cluster_id or str(uuid.uuid4())[:8]
        self.items: List[Dict[str, Any]] = list(items or [])
        self.representative_title: str = ""
        self.combined_score: float = 0.0
        self.top_keywords: List[str] = []
        self.sources: Set[str] = set()

        if self.items:
            self._recalculate()

    def add_item(self, item: Dict[str, Any]) -> None:
        """Add an item to the cluster and recalculate metrics.

        Args:
            item: Normalized item dict.
        """
        self.items.append(item)
        self._recalculate()

    def _recalculate(self) -> None:
        """Recalculate derived fields from current items."""
        if not self.items:
            return

        # Representative title: title of the highest-scored item
        best = max(self.items, key=lambda x: x.get("score", 0))
        self.representative_title = best.get("title", "")

        # Combined score: sum of all item scores
        self.combined_score = sum(item.get("score", 0) for item in self.items)

        # Top keywords: aggregate keyword counts across all items
        kw_counter: Counter = Counter()
        for item in self.items:
            for kw in item.get("keywords", []):
                kw_counter[kw.lower()] += 1
        self.top_keywords = [w for w, _c in kw_counter.most_common(10)]

        # Sources
        self.sources = {item.get("source", "") for item in self.items}

    def get_keyword_set(self) -> Set[str]:
        """Get the union of all keyword sets in this cluster.

        Returns:
            Set of lowercase keyword strings.
        """
        kws: Set[str] = set()
        for item in self.items:
            for kw in item.get("keywords", []):
                kws.add(kw.lower())
        return kws

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the cluster to a dictionary.

        Returns:
            Dictionary representation of the cluster.
        """
        return {
            "id": self.id,
            "representative_title": self.representative_title,
            "combined_score": self.combined_score,
            "top_keywords": self.top_keywords,
            "sources": list(self.sources),
            "item_count": len(self.items),
            "items": self.items,
        }


# ===================================================================
# Jaccard similarity
# ===================================================================

def jaccard_similarity(set_a: Set[str], set_b: Set[str]) -> float:
    """Compute Jaccard similarity between two sets.

    J(A, B) = |A intersection B| / |A union B|

    Args:
        set_a: First keyword set.
        set_b: Second keyword set.

    Returns:
        Similarity score between 0.0 and 1.0. Returns 0.0 if both
        sets are empty.
    """
    if not set_a and not set_b:
        return 0.0
    intersection = set_a & set_b
    union = set_a | set_b
    return len(intersection) / len(union)


# ===================================================================
# Clustering Engine
# ===================================================================

class ClusterEngine:
    """Group items into topic clusters using keyword-overlap similarity.

    The algorithm:
    1. Build keyword sets for each item.
    2. Compare each pair of items using Jaccard similarity.
    3. Items with similarity above the threshold are placed in the
       same cluster (single-linkage approach).
    4. Merge clusters whose representatives are similar.

    Args:
        threshold: Minimum Jaccard similarity to group items (0.0-1.0).
    """

    def __init__(self, threshold: float = 0.3) -> None:
        """Initialize the clustering engine.

        Args:
            threshold: Similarity threshold for clustering.
        """
        self.threshold = threshold

    def cluster_items(self, items: List[Dict[str, Any]]) -> List[TopicCluster]:
        """Cluster a list of items into topic groups.

        Args:
            items: List of normalized item dicts (must have 'keywords' field).

        Returns:
            List of TopicCluster objects, sorted by combined_score descending.
        """
        if not items:
            return []

        # Build keyword sets for each item
        item_kw_sets: List[Set[str]] = []
        for item in items:
            kw_set = {kw.lower() for kw in item.get("keywords", [])}
            item_kw_sets.append(kw_set)

        # Initialize: each item is its own cluster
        clusters: List[TopicCluster] = []
        for item in items:
            clusters.append(TopicCluster(items=[item]))

        # Merge clusters that are similar (single-linkage)
        merged = True
        while merged:
            merged = False
            new_clusters: List[TopicCluster] = []
            used: List[bool] = [False] * len(clusters)

            for i in range(len(clusters)):
                if used[i]:
                    continue
                current = clusters[i]
                used[i] = True

                for j in range(i + 1, len(clusters)):
                    if used[j]:
                        continue
                    sim = self._cluster_similarity(current, clusters[j])
                    if sim >= self.threshold:
                        # Merge j into i
                        for item in clusters[j].items:
                            current.add_item(item)
                        used[j] = True
                        merged = True

                new_clusters.append(current)

            clusters = new_clusters

        # Sort by combined score descending
        clusters.sort(key=lambda c: c.combined_score, reverse=True)
        return clusters

    def _cluster_similarity(
        self, cluster_a: TopicCluster, cluster_b: TopicCluster
    ) -> float:
        """Compute similarity between two clusters.

        Uses the Jaccard similarity of their aggregated keyword sets.

        Args:
            cluster_a: First cluster.
            cluster_b: Second cluster.

        Returns:
            Similarity score between 0.0 and 1.0.
        """
        set_a = cluster_a.get_keyword_set()
        set_b = cluster_b.get_keyword_set()
        return jaccard_similarity(set_a, set_b)

    def merge_similar_clusters(
        self, clusters: List[TopicCluster]
    ) -> List[TopicCluster]:
        """Post-process: merge clusters whose representatives are similar.

        This is a second pass that can combine clusters that were formed
        independently but actually cover the same topic.

        Args:
            clusters: List of clusters to merge.

        Returns:
            Merged list of clusters.
        """
        if len(clusters) <= 1:
            return clusters

        merged = True
        while merged:
            merged = False
            new_clusters: List[TopicCluster] = []
            used: List[bool] = [False] * len(clusters)

            for i in range(len(clusters)):
                if used[i]:
                    continue
                current = clusters[i]
                used[i] = True

                for j in range(i + 1, len(clusters)):
                    if used[j]:
                        continue
                    sim = self._cluster_similarity(current, clusters[j])
                    if sim >= self.threshold:
                        for item in clusters[j].items:
                            current.add_item(item)
                        used[j] = True
                        merged = True

                new_clusters.append(current)

            clusters = new_clusters

        clusters.sort(key=lambda c: c.combined_score, reverse=True)
        return clusters
