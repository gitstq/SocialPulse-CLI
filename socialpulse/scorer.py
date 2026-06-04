"""
Multi-dimensional scoring system for SocialPulse-CLI.

Provides composite score calculation for individual items and clusters,
factoring in raw score, comment count, source weight, recency decay,
and engagement ratio. Also includes a simple trending detector.
"""

import time
from collections import Counter
from typing import Any, Dict, List, Optional

from socialpulse import (
    SOURCE_GITHUB,
    SOURCE_HACKERNEWS,
    SOURCE_PRODUCTHUNT,
    SOURCE_REDDIT,
)


# ---------------------------------------------------------------------------
# Source weights
# ---------------------------------------------------------------------------
SOURCE_WEIGHTS = {
    SOURCE_HACKERNEWS: 1.2,
    SOURCE_REDDIT: 1.0,
    SOURCE_PRODUCTHUNT: 0.9,
    SOURCE_GITHUB: 0.8,
}

# Default weight for unknown sources
DEFAULT_SOURCE_WEIGHT = 1.0

# Recency half-life in seconds (24 hours)
RECENCY_HALF_LIFE = 24 * 3600


class ScoringError(Exception):
    """Raised when scoring calculations fail."""

    pass


class ScoreEngine:
    """Calculate composite scores for items and clusters.

    The composite score is a weighted combination of:
    - raw_score: Normalized upvotes/points/stars.
    - comment_count: Number of comments (engagement indicator).
    - source_weight: Platform-specific multiplier.
    - recency_decay: Exponential decay based on item age.
    - engagement_ratio: comments / score (discussion quality).

    Scores are normalized to a 0-100 range.
    """

    def __init__(
        self,
        source_weights: Optional[Dict[str, float]] = None,
        half_life: float = RECENCY_HALF_LIFE,
    ) -> None:
        """Initialize the scoring engine.

        Args:
            source_weights: Optional custom source weight mapping.
            half_life: Recency decay half-life in seconds.
        """
        self.source_weights = source_weights or dict(SOURCE_WEIGHTS)
        self.half_life = half_life

    def score_item(self, item: Dict[str, Any]) -> float:
        """Calculate the composite score for a single item.

        Args:
            item: Normalized item dict with 'score', 'comments',
                  'source', and 'created_at' fields.

        Returns:
            Composite score in the range 0-100.
        """
        raw_score = float(item.get("score", 0))
        comments = float(item.get("comments", 0))
        source = item.get("source", "")
        created_at = item.get("created_at", "")

        # Source weight
        sw = self.source_weights.get(source, DEFAULT_SOURCE_WEIGHT)

        # Recency decay (1.0 for very recent, decaying toward 0)
        decay = self._recency_decay(created_at)

        # Engagement ratio: comments / score (capped to avoid division issues)
        engagement_ratio = 0.0
        if raw_score > 0:
            engagement_ratio = min(comments / raw_score, 5.0)  # Cap at 5x

        # Composite: weighted sum of components
        # Use log scale for raw_score to handle wide range
        import math
        log_score = math.log1p(raw_score)  # log(1 + score)

        composite = (
            log_score * 15.0          # Raw score component (log-scaled)
            + math.log1p(comments) * 8.0  # Comment component
            + engagement_ratio * 5.0  # Engagement quality bonus
        ) * sw * decay

        # Normalize to 0-100 range using a sigmoid-like transform
        normalized = min(100.0, composite * 2.0)

        return round(normalized, 2)

    def score_cluster(self, cluster: Dict[str, Any]) -> float:
        """Calculate the composite score for a cluster.

        The cluster score is based on the combined item scores,
        the number of distinct sources (cross-platform signals),
        and the cluster size.

        Args:
            cluster: Cluster dict with 'items', 'combined_score',
                     and 'sources' fields.

        Returns:
            Composite cluster score in the range 0-100.
        """
        items = cluster.get("items", [])
        if not items:
            return 0.0

        # Average item score
        item_scores = [self.score_item(item) for item in items]
        avg_score = sum(item_scores) / len(item_scores)

        # Cross-source bonus: more sources = higher confidence
        sources = set(item.get("source", "") for item in items)
        source_diversity_bonus = min(len(sources) * 10, 30)

        # Size bonus: larger clusters indicate trending topics
        size_bonus = min(len(items) * 3, 20)

        total = avg_score * 0.5 + source_diversity_bonus + size_bonus
        return round(min(100.0, total), 2)

    def score_items(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Score a list of items, adding a 'composite_score' field.

        Args:
            items: List of normalized item dicts.

        Returns:
            The same items with 'composite_score' added, sorted by
            composite_score descending.
        """
        for item in items:
            item["composite_score"] = self.score_item(item)
        items.sort(key=lambda x: x.get("composite_score", 0), reverse=True)
        return items

    def score_clusters(
        self, clusters: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Score a list of clusters, adding a 'composite_score' field.

        Args:
            clusters: List of cluster dicts.

        Returns:
            The same clusters with 'composite_score' added, sorted
            by composite_score descending.
        """
        for cluster in clusters:
            cluster["composite_score"] = self.score_cluster(cluster)
        clusters.sort(
            key=lambda x: x.get("composite_score", 0), reverse=True
        )
        return clusters

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _recency_decay(self, created_at: str) -> float:
        """Calculate recency decay factor based on item age.

        Uses exponential decay: decay = 0.5 ^ (age / half_life)

        Args:
            created_at: ISO-style timestamp string.

        Returns:
            Decay factor between 0.0 and 1.0. Returns 1.0 if the
            timestamp cannot be parsed.
        """
        if not created_at:
            return 1.0  # Unknown time -> assume recent

        try:
            # Parse ISO timestamp
            # Handle formats: "2024-01-15T10:30:00Z" or "2024-01-15 10:30:00"
            ts = created_at.replace("Z", "").replace("T", " ")
            # Try to parse with or without microseconds
            parts = ts.split(".")
            base = parts[0]
            try:
                created_epoch = time.mktime(time.strptime(base, "%Y-%m-%d %H:%M:%S"))
            except ValueError:
                return 1.0

            now_epoch = time.time()
            age_seconds = max(0, now_epoch - created_epoch)

            # Exponential decay
            decay = 0.5 ** (age_seconds / self.half_life)
            return max(0.01, min(1.0, decay))  # Clamp to [0.01, 1.0]

        except (ValueError, TypeError, OverflowError):
            return 1.0


# ===================================================================
# Trending Detector
# ===================================================================

class TrendingDetector:
    """Detect trending topics by comparing current data with historical data.

    A topic is considered trending if its current activity is significantly
    higher than its historical average.
    """

    # Minimum multiplier over historical average to be considered trending
    TREND_MULTIPLIER = 1.5
    # Minimum absolute score to be considered trending
    MIN_ABSOLUTE_SCORE = 10

    def __init__(self) -> None:
        """Initialize the trending detector."""
        self._historical_keywords: Counter = Counter()
        self._historical_count: int = 0

    def update_historical(self, items: List[Dict[str, Any]]) -> None:
        """Update historical keyword data with a batch of items.

        Args:
            items: List of normalized item dicts with 'keywords'.
        """
        for item in items:
            for kw in item.get("keywords", []):
                self._historical_keywords[kw.lower()] += 1
        self._historical_count += len(items)

    def detect_trending(
        self, current_items: List[Dict[str, Any]], top_n: int = 10
    ) -> List[Dict[str, Any]]:
        """Detect trending keywords from current items.

        A keyword is trending if its current frequency is significantly
        higher than its historical average frequency.

        Args:
            current_items: Current batch of items.
            top_n: Maximum number of trending keywords to return.

        Returns:
            List of trending keyword dicts with 'keyword', 'current_count',
            'historical_avg', 'trend_ratio'.
        """
        if not current_items or self._historical_count == 0:
            return []

        # Count current keyword frequencies
        current_keywords: Counter = Counter()
        for item in current_items:
            for kw in item.get("keywords", []):
                current_keywords[kw.lower()] += 1

        trending: List[Dict[str, Any]] = []
        for kw, current_count in current_keywords.most_common(50):
            hist_count = self._historical_keywords.get(kw, 0)
            if hist_count == 0:
                # New keyword -- potentially trending
                hist_avg = 0
                ratio = float("inf")
            else:
                hist_avg = hist_count / self._historical_count
                current_avg = current_count / len(current_items)
                ratio = current_avg / hist_avg if hist_avg > 0 else float("inf")

            if hist_avg == 0 and current_count >= 3:
                # New keyword appearing multiple times
                trending.append({
                    "keyword": kw,
                    "current_count": current_count,
                    "historical_avg": 0,
                    "trend_ratio": ratio,
                    "status": "new",
                })
            elif ratio >= self.TREND_MULTIPLIER and current_count >= self.MIN_ABSOLUTE_SCORE:
                trending.append({
                    "keyword": kw,
                    "current_count": current_count,
                    "historical_avg": round(hist_avg, 4),
                    "trend_ratio": round(ratio, 2),
                    "status": "rising",
                })

        trending.sort(key=lambda x: x.get("trend_ratio", 0), reverse=True)
        return trending[:top_n]
