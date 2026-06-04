"""
SQLite database layer for SocialPulse-CLI.

Provides persistent storage for fetched items, clusters, keywords,
and tracked keywords. The database is stored at ``~/.socialpulse/data.db``.
"""

import json
import os
import sqlite3
import time
from typing import Any, Dict, List, Optional, Tuple


class DatabaseError(Exception):
    """Raised when a database operation fails."""

    pass


class DatabaseManager:
    """Manage the SocialPulse SQLite database.

    Creates tables automatically on initialization and provides CRUD
    methods for items, clusters, keywords, and tracked keywords.

    Args:
        db_path: Optional override for the database file path.
                 Defaults to ~/.socialpulse/data.db.
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        """Initialize the database manager and create tables.

        Args:
            db_path: Optional override for the database file path.
        """
        if db_path:
            self.db_path = db_path
        else:
            config_dir = os.path.join(os.path.expanduser("~"), ".socialpulse")
            os.makedirs(config_dir, exist_ok=True)
            self.db_path = os.path.join(config_dir, "data.db")

        self._conn: Optional[sqlite3.Connection] = None
        self._create_tables()

    # ------------------------------------------------------------------
    # Connection management
    # ------------------------------------------------------------------

    def _get_conn(self) -> sqlite3.Connection:
        """Get or create a database connection.

        Returns:
            An open sqlite3.Connection.

        Raises:
            DatabaseError: If the connection cannot be established.
        """
        if self._conn is None:
            try:
                self._conn = sqlite3.connect(self.db_path)
                self._conn.row_factory = sqlite3.Row
                # Enable WAL mode for better concurrent read performance
                self._conn.execute("PRAGMA journal_mode=WAL")
                self._conn.execute("PRAGMA foreign_keys=ON")
            except sqlite3.Error as exc:
                raise DatabaseError(
                    f"Cannot connect to database at {self.db_path}: {exc}"
                ) from exc
        return self._conn

    def close(self) -> None:
        """Close the database connection."""
        if self._conn:
            self._conn.close()
            self._conn = None

    # ------------------------------------------------------------------
    # Table creation
    # ------------------------------------------------------------------

    def _create_tables(self) -> None:
        """Create all required tables if they do not exist."""
        conn = self._get_conn()
        try:
            cursor = conn.cursor()

            # Items table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT,
                    score REAL DEFAULT 0,
                    comments INTEGER DEFAULT 0,
                    author TEXT,
                    created_at TEXT,
                    content TEXT,
                    tags TEXT,
                    fetched_at TEXT NOT NULL,
                    hash TEXT UNIQUE,
                    extra TEXT
                )
            """)

            # Indexes for common queries
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_items_source ON items(source)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_items_hash ON items(hash)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_items_fetched ON items(fetched_at)"
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_items_score ON items(score DESC)"
            )

            # Clusters table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS clusters (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    representative_title TEXT,
                    combined_score REAL DEFAULT 0,
                    top_keywords TEXT,
                    created_at TEXT NOT NULL
                )
            """)

            cursor.execute(
                "CREATE INDEX IF NOT EXISTS idx_clusters_score "
                "ON clusters(combined_score DESC)"
            )

            # Cluster-Item association table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cluster_items (
                    cluster_id INTEGER NOT NULL,
                    item_id INTEGER NOT NULL,
                    PRIMARY KEY (cluster_id, item_id),
                    FOREIGN KEY (cluster_id) REFERENCES clusters(id),
                    FOREIGN KEY (item_id) REFERENCES items(id)
                )
            """)

            # Keywords table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS keywords (
                    keyword TEXT PRIMARY KEY,
                    item_count INTEGER DEFAULT 0,
                    last_seen TEXT
                )
            """)

            # Tracked keywords table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS tracked_keywords (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    keyword TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    active INTEGER DEFAULT 1
                )
            """)

            conn.commit()
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to create tables: {exc}") from exc

    # ------------------------------------------------------------------
    # Item operations
    # ------------------------------------------------------------------

    def save_items(self, items: List[Dict[str, Any]]) -> int:
        """Save a batch of items to the database, skipping duplicates.

        Uses the item hash for deduplication. Items already present
        (by hash) are silently skipped.

        Args:
            items: List of normalized item dicts.

        Returns:
            Number of new items actually inserted.
        """
        conn = self._get_conn()
        inserted = 0
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        try:
            cursor = conn.cursor()
            for item in items:
                item_hash = item.get("hash", "")
                if not item_hash:
                    continue

                # Check for duplicate
                cursor.execute(
                    "SELECT id FROM items WHERE hash = ?", (item_hash,)
                )
                if cursor.fetchone():
                    continue

                tags_json = json.dumps(item.get("tags", []), ensure_ascii=False)
                extra_json = json.dumps(
                    item.get("extra", {}), ensure_ascii=False
                )

                try:
                    cursor.execute(
                        """
                        INSERT INTO items
                            (source, title, url, score, comments, author,
                             created_at, content, tags, fetched_at, hash, extra)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item.get("source", ""),
                            item.get("title", ""),
                            item.get("url", ""),
                            item.get("score", 0),
                            item.get("comments", 0),
                            item.get("author", ""),
                            item.get("created_at", ""),
                            item.get("content", ""),
                            tags_json,
                            now,
                            item_hash,
                            extra_json,
                        ),
                    )
                    inserted += 1
                except sqlite3.IntegrityError:
                    # Duplicate hash -- race condition, skip
                    continue

            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Failed to save items: {exc}") from exc

        return inserted

    def get_items(
        self,
        source: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
        min_score: float = 0,
        days: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve items from the database with optional filters.

        Args:
            source: Filter by source name (e.g. "reddit").
            limit: Maximum number of items to return.
            offset: Number of items to skip.
            min_score: Minimum score threshold.
            days: Only return items from the last N days.

        Returns:
            List of item dictionaries.
        """
        conn = self._get_conn()
        query = "SELECT * FROM items WHERE 1=1"
        params: List[Any] = []

        if source:
            query += " AND source = ?"
            params.append(source)

        if min_score > 0:
            query += " AND score >= ?"
            params.append(min_score)

        if days is not None:
            cutoff = time.time() - days * 86400
            cutoff_str = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(cutoff))
            query += " AND fetched_at >= ?"
            params.append(cutoff_str)

        query += " ORDER BY score DESC, fetched_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        try:
            cursor = conn.cursor()
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [self._row_to_item(row) for row in rows]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to get items: {exc}") from exc

    def is_item_seen(self, item_hash: str) -> bool:
        """Check if an item with the given hash already exists.

        Args:
            item_hash: The hash string to check.

        Returns:
            True if the item has been seen before.
        """
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM items WHERE hash = ?", (item_hash,))
            return cursor.fetchone() is not None
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to check item: {exc}") from exc

    # ------------------------------------------------------------------
    # Cluster operations
    # ------------------------------------------------------------------

    def save_clusters(self, clusters: List[Dict[str, Any]]) -> int:
        """Save clusters and their item associations.

        Args:
            clusters: List of cluster dicts with 'items' key containing
                      item hashes.

        Returns:
            Number of clusters saved.
        """
        conn = self._get_conn()
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        saved = 0

        try:
            cursor = conn.cursor()
            for cluster in clusters:
                keywords_json = json.dumps(
                    cluster.get("top_keywords", []), ensure_ascii=False
                )

                cursor.execute(
                    """
                    INSERT INTO clusters
                        (representative_title, combined_score,
                         top_keywords, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        cluster.get("representative_title", ""),
                        cluster.get("combined_score", 0),
                        keywords_json,
                        now,
                    ),
                )
                cluster_id = cursor.lastrowid

                # Associate items with the cluster
                for item in cluster.get("items", []):
                    item_hash = item.get("hash", "")
                    if not item_hash:
                        continue
                    cursor.execute(
                        "SELECT id FROM items WHERE hash = ?", (item_hash,)
                    )
                    row = cursor.fetchone()
                    if row:
                        try:
                            cursor.execute(
                                "INSERT OR IGNORE INTO cluster_items "
                                "(cluster_id, item_id) VALUES (?, ?)",
                                (cluster_id, row["id"]),
                            )
                        except sqlite3.Error:
                            pass

                saved += 1

            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Failed to save clusters: {exc}") from exc

        return saved

    def get_clusters(
        self, limit: int = 50, min_score: float = 0
    ) -> List[Dict[str, Any]]:
        """Retrieve clusters from the database.

        Args:
            limit: Maximum number of clusters.
            min_score: Minimum combined score threshold.

        Returns:
            List of cluster dictionaries.
        """
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM clusters
                WHERE combined_score >= ?
                ORDER BY combined_score DESC
                LIMIT ?
                """,
                (min_score, limit),
            )
            rows = cursor.fetchall()
            clusters = []
            for row in rows:
                cluster = dict(row)
                # Parse JSON fields
                try:
                    cluster["top_keywords"] = json.loads(
                        cluster.get("top_keywords", "[]")
                    )
                except (json.JSONDecodeError, TypeError):
                    cluster["top_keywords"] = []

                # Fetch associated items
                cursor.execute(
                    """
                    SELECT i.* FROM items i
                    JOIN cluster_items ci ON i.id = ci.item_id
                    WHERE ci.cluster_id = ?
                    ORDER BY i.score DESC
                    """,
                    (cluster["id"],),
                )
                cluster["items"] = [
                    self._row_to_item(r) for r in cursor.fetchall()
                ]
                clusters.append(cluster)
            return clusters
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to get clusters: {exc}") from exc

    # ------------------------------------------------------------------
    # Keyword operations
    # ------------------------------------------------------------------

    def get_keyword_stats(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get keyword frequency statistics.

        Args:
            limit: Maximum number of keywords to return.

        Returns:
            List of keyword dicts with keyword, item_count, last_seen.
        """
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT keyword, item_count, last_seen
                FROM keywords
                ORDER BY item_count DESC
                LIMIT ?
                """,
                (limit,),
            )
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to get keyword stats: {exc}") from exc

    def update_keywords(self, items: List[Dict[str, Any]]) -> None:
        """Update keyword statistics from a list of items.

        Args:
            items: List of items with 'keywords' field.
        """
        conn = self._get_conn()
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        try:
            cursor = conn.cursor()
            for item in items:
                for kw in item.get("keywords", []):
                    kw_lower = kw.lower()
                    cursor.execute(
                        "SELECT item_count FROM keywords WHERE keyword = ?",
                        (kw_lower,),
                    )
                    row = cursor.fetchone()
                    if row:
                        cursor.execute(
                            "UPDATE keywords SET item_count = item_count + 1, "
                            "last_seen = ? WHERE keyword = ?",
                            (now, kw_lower),
                        )
                    else:
                        cursor.execute(
                            "INSERT INTO keywords (keyword, item_count, last_seen) "
                            "VALUES (?, 1, ?)",
                            (kw_lower, now),
                        )
            conn.commit()
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(f"Failed to update keywords: {exc}") from exc

    # ------------------------------------------------------------------
    # Tracked keyword operations
    # ------------------------------------------------------------------

    def save_tracked_keyword(self, keyword: str) -> bool:
        """Add a keyword to the tracking list.

        Args:
            keyword: The keyword to track.

        Returns:
            True if the keyword was newly added, False if it already exists.
        """
        conn = self._get_conn()
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id FROM tracked_keywords WHERE keyword = ?", (keyword,)
            )
            if cursor.fetchone():
                return False

            cursor.execute(
                "INSERT INTO tracked_keywords (keyword, created_at, active) "
                "VALUES (?, ?, 1)",
                (keyword, now),
            )
            conn.commit()
            return True
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(
                f"Failed to save tracked keyword: {exc}"
            ) from exc

    def remove_tracked_keyword(self, keyword: str) -> bool:
        """Remove a keyword from the tracking list.

        Args:
            keyword: The keyword to untrack.

        Returns:
            True if the keyword was removed, False if it was not found.
        """
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM tracked_keywords WHERE keyword = ?", (keyword,)
            )
            conn.commit()
            return cursor.rowcount > 0
        except sqlite3.Error as exc:
            conn.rollback()
            raise DatabaseError(
                f"Failed to remove tracked keyword: {exc}"
            ) from exc

    def get_tracked_keywords(self, active_only: bool = True) -> List[Dict[str, Any]]:
        """Get the list of tracked keywords.

        Args:
            active_only: Only return active keywords.

        Returns:
            List of tracked keyword dicts.
        """
        conn = self._get_conn()
        try:
            cursor = conn.cursor()
            if active_only:
                cursor.execute(
                    "SELECT * FROM tracked_keywords WHERE active = 1 "
                    "ORDER BY created_at DESC"
                )
            else:
                cursor.execute(
                    "SELECT * FROM tracked_keywords ORDER BY created_at DESC"
                )
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as exc:
            raise DatabaseError(
                f"Failed to get tracked keywords: {exc}"
            ) from exc

    # ------------------------------------------------------------------
    # History / stats
    # ------------------------------------------------------------------

    def get_stats(self) -> Dict[str, Any]:
        """Get overall database statistics.

        Returns:
            Dict with total_items, total_clusters, sources breakdown, etc.
        """
        conn = self._get_conn()
        try:
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) as cnt FROM items")
            total_items = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM clusters")
            total_clusters = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM keywords")
            total_keywords = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) as cnt FROM tracked_keywords WHERE active=1")
            total_tracked = cursor.fetchone()["cnt"]

            # Per-source counts
            cursor.execute(
                "SELECT source, COUNT(*) as cnt FROM items GROUP BY source"
            )
            source_counts = {row["source"]: row["cnt"] for row in cursor.fetchall()}

            return {
                "total_items": total_items,
                "total_clusters": total_clusters,
                "total_keywords": total_keywords,
                "total_tracked": total_tracked,
                "source_counts": source_counts,
            }
        except sqlite3.Error as exc:
            raise DatabaseError(f"Failed to get stats: {exc}") from exc

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _row_to_item(row: sqlite3.Row) -> Dict[str, Any]:
        """Convert a database Row to an item dictionary.

        Args:
            row: sqlite3.Row object.

        Returns:
            Item dictionary with parsed JSON fields.
        """
        item = dict(row)
        # Parse JSON fields
        for field in ("tags", "extra"):
            try:
                item[field] = json.loads(item.get(field, "[]"))
            except (json.JSONDecodeError, TypeError):
                item[field] = [] if field == "tags" else {}
        return item
