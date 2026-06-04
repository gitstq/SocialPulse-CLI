"""
Multi-source data fetcher module for SocialPulse-CLI.

Provides fetcher classes for Reddit, Hacker News, GitHub Trending,
and Product Hunt. All HTTP requests use urllib.request from the Python
standard library. Each fetcher returns a list of normalized ``Item``
dictionaries with a consistent schema.
"""

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any, Dict, List, Optional

from socialpulse import SOURCE_GITHUB, SOURCE_HACKERNEWS, SOURCE_PRODUCTHUNT, SOURCE_REDDIT


# ---------------------------------------------------------------------------
# Custom exceptions
# ---------------------------------------------------------------------------

class FetchError(Exception):
    """Base exception for fetch-related errors."""

    pass


class SourceUnavailableError(FetchError):
    """Raised when a data source is completely unreachable."""

    pass


class ParseError(FetchError):
    """Raised when fetched data cannot be parsed."""

    pass


# ---------------------------------------------------------------------------
# Shared HTTP helper
# ---------------------------------------------------------------------------

def _http_get(url: str, timeout: int = 15, user_agent: str = "SocialPulse-CLI/1.0.0") -> str:
    """Perform an HTTP GET request and return the response body as text.

    Args:
        url: The URL to fetch.
        timeout: Request timeout in seconds.
        user_agent: User-Agent header value.

    Returns:
        Decoded response body (UTF-8).

    Raises:
        SourceUnavailableError: On network / HTTP errors.
    """
    headers = {"User-Agent": user_agent}
    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            # Try UTF-8 first, fall back to latin-1
            try:
                return raw.decode("utf-8")
            except UnicodeDecodeError:
                return raw.decode("latin-1")
    except urllib.error.HTTPError as exc:
        raise SourceUnavailableError(
            f"HTTP {exc.code} for {url}: {exc.reason}"
        ) from exc
    except urllib.error.URLError as exc:
        raise SourceUnavailableError(
            f"Network error fetching {url}: {exc.reason}"
        ) from exc
    except Exception as exc:
        raise SourceUnavailableError(
            f"Failed to fetch {url}: {exc}"
        ) from exc


def _json_get(url: str, timeout: int = 15, user_agent: str = "SocialPulse-CLI/1.0.0") -> Any:
    """HTTP GET and JSON decode the response.

    Args:
        url: JSON API endpoint URL.
        timeout: Request timeout in seconds.
        user_agent: User-Agent header value.

    Returns:
        Parsed JSON object.

    Raises:
        SourceUnavailableError: On network errors.
        ParseError: On JSON decode errors.
    """
    text = _http_get(url, timeout=timeout, user_agent=user_agent)
    try:
        return json.loads(text)
    except (json.JSONDecodeError, ValueError) as exc:
        raise ParseError(f"Invalid JSON from {url}: {exc}") from exc


# ---------------------------------------------------------------------------
# Normalized item schema
# ---------------------------------------------------------------------------

def _make_item(
    source: str,
    title: str,
    url: str,
    score: float,
    comments: int,
    author: str,
    created_at: Optional[str],
    content: str = "",
    tags: Optional[List[str]] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Create a normalized item dictionary.

    All fetchers return items with this consistent schema so that
    downstream modules (cluster, score, report) can treat them uniformly.

    Args:
        source: Source identifier (e.g. "reddit", "hackernews").
        title: Item title / headline.
        url: Permalink or external URL.
        score: Upvotes / points / stars.
        comments: Number of comments / descendants.
        author: Author / submitter username.
        created_at: ISO-style timestamp string or None.
        content: Body text or description.
        tags: List of tag strings (e.g. language, topic).
        extra: Source-specific metadata dictionary.

    Returns:
        Normalized item dict.
    """
    return {
        "source": source,
        "title": title or "",
        "url": url or "",
        "score": float(score) if score else 0.0,
        "comments": int(comments) if comments else 0,
        "author": author or "",
        "created_at": created_at or "",
        "content": content or "",
        "tags": tags or [],
        "extra": extra or {},
    }


# ===================================================================
# Reddit Fetcher
# ===================================================================

class RedditFetcher:
    """Fetch hot posts from configured subreddits via the Reddit JSON API.

    Reddit's public JSON API does not require authentication for listing
    hot posts. We fetch ``/r/{subreddit}/hot.json?limit=25`` for each
    configured subreddit.

    Args:
        subreddits: List of subreddit names (no 'r/' prefix).
        timeout: HTTP timeout in seconds.
        user_agent: User-Agent header value.
    """

    BASE_URL = "https://www.reddit.com/r/{subreddit}/hot.json?limit=25"

    def __init__(
        self,
        subreddits: Optional[List[str]] = None,
        timeout: int = 15,
        user_agent: str = "SocialPulse-CLI/1.0.0",
    ) -> None:
        self.subreddits = subreddits or ["programming", "technology"]
        self.timeout = timeout
        self.user_agent = user_agent

    def fetch(self) -> List[Dict[str, Any]]:
        """Fetch hot posts from all configured subreddits.

        Returns:
            List of normalized item dicts.
        """
        items: List[Dict[str, Any]] = []
        for sub in self.subreddits:
            try:
                sub_items = self._fetch_subreddit(sub)
                items.extend(sub_items)
            except (FetchError, Exception) as exc:
                # Log but don't abort -- other subreddits may succeed
                print(f"  [warn] Failed to fetch r/{sub}: {exc}")
        return items

    def _fetch_subreddit(self, subreddit: str) -> List[Dict[str, Any]]:
        """Fetch and parse posts from a single subreddit.

        Args:
            subreddit: Subreddit name.

        Returns:
            List of normalized item dicts.
        """
        url = self.BASE_URL.format(subreddit=subreddit)
        data = _json_get(url, timeout=self.timeout, user_agent=self.user_agent)

        items: List[Dict[str, Any]] = []
        children = data.get("data", {}).get("children", [])
        for child in children:
            d = child.get("data", {})
            if not d.get("title"):
                continue
            # Reddit returns epoch seconds
            created = d.get("created_utc", 0)
            created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(created)) if created else ""
            items.append(
                _make_item(
                    source=SOURCE_REDDIT,
                    title=d.get("title", ""),
                    url=d.get("url", ""),
                    score=d.get("score", 0),
                    comments=d.get("num_comments", 0),
                    author=d.get("author", ""),
                    created_at=created_at,
                    content=d.get("selftext", "") or "",
                    tags=[subreddit],
                    extra={
                        "subreddit": subreddit,
                        "permalink": f"https://www.reddit.com{d.get('permalink', '')}",
                        "is_self": d.get("is_self", False),
                    },
                )
            )
        return items


# ===================================================================
# Hacker News Fetcher
# ===================================================================

class HackerNewsFetcher:
    """Fetch top stories from the Hacker News Firebase API.

    The HN API provides a list of top-story IDs at ``/topstories.json``.
    We then fetch each item individually from ``/item/{id}.json``.

    Args:
        limit: Maximum number of top stories to fetch.
        timeout: HTTP timeout in seconds.
        user_agent: User-Agent header value.
    """

    TOP_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
    ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{item_id}.json"

    def __init__(
        self,
        limit: int = 30,
        timeout: int = 15,
        user_agent: str = "SocialPulse-CLI/1.0.0",
    ) -> None:
        self.limit = limit
        self.timeout = timeout
        self.user_agent = user_agent

    def fetch(self) -> List[Dict[str, Any]]:
        """Fetch top stories from Hacker News.

        Returns:
            List of normalized item dicts.
        """
        try:
            top_ids = _json_get(
                self.TOP_URL, timeout=self.timeout, user_agent=self.user_agent
            )
        except (FetchError, ParseError) as exc:
            print(f"  [warn] Failed to fetch HN top stories: {exc}")
            return []

        if not isinstance(top_ids, list):
            return []

        items: List[Dict[str, Any]] = []
        for item_id in top_ids[: self.limit]:
            try:
                item = self._fetch_item(item_id)
                if item:
                    items.append(item)
            except Exception as exc:
                print(f"  [warn] Failed to fetch HN item {item_id}: {exc}")
        return items

    def _fetch_item(self, item_id: int) -> Optional[Dict[str, Any]]:
        """Fetch and parse a single HN item.

        Args:
            item_id: The HN item ID.

        Returns:
            Normalized item dict, or None if the item is not a story/ask.
        """
        url = self.ITEM_URL.format(item_id=item_id)
        data = _json_get(url, timeout=self.timeout, user_agent=self.user_agent)

        # We only care about stories and "ask hn" posts
        item_type = data.get("type", "")
        if item_type not in ("story", "ask_hn", "show_hn", "job"):
            return None

        title = data.get("title", "")
        if not title:
            return None

        created = data.get("time", 0)
        created_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(created)) if created else ""

        return _make_item(
            source=SOURCE_HACKERNEWS,
            title=title,
            url=data.get("url", "") or f"https://news.ycombinator.com/item?id={item_id}",
            score=data.get("score", 0),
            comments=data.get("descendants", 0) or 0,
            author=data.get("by", ""),
            created_at=created_at,
            content="",
            tags=[item_type.replace("_", " ").title()],
            extra={
                "hn_id": item_id,
                "type": item_type,
            },
        )


# ===================================================================
# GitHub Trending Fetcher (HTML scraping)
# ===================================================================

class _GitHubTrendingParser(HTMLParser):
    """Parse the GitHub trending page to extract repository information.

    Uses the standard library HTMLParser to walk the DOM and extract
    repo names, descriptions, star counts, languages, and daily stars
    from the trending page structure.
    """

    def __init__(self) -> None:
        super().__init__()
        self.repos: List[Dict[str, Any]] = []
        self._current_repo: Dict[str, Any] = {}
        self._in_repo_name = False
        self._in_description = False
        self._in_stars = False
        self._in_language = False
        self._in_today_stars = False
        self._capture_text = False
        self._text_buffer = ""

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        attrs_dict = dict(attrs)
        cls = attrs_dict.get("class", "")

        # Repo name is inside an <h2> with class "h3 lh-condensed"
        if tag == "h2" and "h3" in cls:
            self._in_repo_name = True
            self._current_repo = {}

        # Description <p> follows the repo name
        if tag == "p" and "col-9" in cls and self._current_repo.get("name"):
            self._in_description = True
            self._text_buffer = ""

        # Star count link
        if tag == "a" and cls and ("Link--muted" in cls) and "href" in attrs_dict:
            href = attrs_dict["href"]
            if "/stargazers" in href:
                self._in_stars = True
                self._text_buffer = ""

        # Language span
        if tag == "span" and cls and ("float-right" in cls or "d-inline-block" in cls):
            # Language is often in the first itemprop span
            pass

        if tag == "span" and attrs_dict.get("itemprop") == "programmingLanguage":
            self._in_language = True
            self._text_buffer = ""

        # Today's stars
        if tag == "span" and cls and "d-inline-block" in cls:
            # Check if this might be the today-stars span
            self._capture_text = True
            self._text_buffer = ""

    def handle_endtag(self, tag: str) -> None:
        if self._in_repo_name and tag == "h2":
            self._in_repo_name = False

        if self._in_description and tag == "p":
            self._in_description = False
            self._current_repo["description"] = self._text_buffer.strip()

        if self._in_stars and tag == "a":
            self._in_stars = False
            text = self._text_buffer.strip().replace(",", "")
            try:
                self._current_repo["stars"] = int(text) if text else 0
            except ValueError:
                self._current_repo["stars"] = 0

        if self._in_language and tag == "span":
            self._in_language = False
            self._current_repo["language"] = self._text_buffer.strip()

        if self._capture_text and tag == "span":
            self._capture_text = False
            text = self._text_buffer.strip()
            # Detect "X stars today" pattern
            match = re.search(r"([\d,]+)\s*stars\s*today", text, re.IGNORECASE)
            if match:
                try:
                    self._current_repo["today_stars"] = int(match.group(1).replace(",", ""))
                except ValueError:
                    pass

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if not text:
            return

        if self._in_repo_name:
            # The repo name is inside nested <a> tags like /owner/repo
            if text not in ("/", ""):
                self._current_repo["name"] = text
                self._current_repo["url"] = f"https://github.com/{text}"

        if self._in_description:
            self._text_buffer += data

        if self._in_stars:
            self._text_buffer += data

        if self._in_language:
            self._text_buffer += data

        if self._capture_text:
            self._text_buffer += data

    def handle_enddocument(self) -> None:  # type: ignore[override]
        """Finalize: add completed repos to the list."""
        if self._current_repo.get("name"):
            self.repos.append(self._current_repo)


class GitHubTrendingFetcher:
    """Fetch trending repositories from GitHub.

    Scrapes the GitHub trending page at ``https://github.com/trending``
    using the standard library ``html.parser.HTMLParser``.

    Args:
        timeout: HTTP timeout in seconds.
        user_agent: User-Agent header value.
        language: Optional programming language filter (e.g. "python").
        since: Time range -- "daily", "weekly", or "monthly".
    """

    TRENDING_URL = "https://github.com/trending"

    def __init__(
        self,
        timeout: int = 15,
        user_agent: str = "SocialPulse-CLI/1.0.0",
        language: Optional[str] = None,
        since: str = "daily",
    ) -> None:
        self.timeout = timeout
        self.user_agent = user_agent
        self.language = language
        self.since = since

    def fetch(self) -> List[Dict[str, Any]]:
        """Fetch trending repositories from GitHub.

        Returns:
            List of normalized item dicts.
        """
        url = self.TRENDING_URL
        if self.language:
            url += f"/{self.language}"
        if self.since and self.since != "daily":
            url += f"?since={self.since}"

        try:
            html = _http_get(url, timeout=self.timeout, user_agent=self.user_agent)
        except SourceUnavailableError as exc:
            print(f"  [warn] Failed to fetch GitHub trending: {exc}")
            return []

        parser = _GitHubTrendingParser()
        try:
            parser.feed(html)
        except Exception as exc:
            print(f"  [warn] Failed to parse GitHub trending HTML: {exc}")
            return []

        items: List[Dict[str, Any]] = []
        for repo in parser.repos:
            name = repo.get("name", "")
            if not name:
                continue
            items.append(
                _make_item(
                    source=SOURCE_GITHUB,
                    title=name,
                    url=repo.get("url", f"https://github.com/{name}"),
                    score=repo.get("stars", 0),
                    comments=0,
                    author=name.split("/")[0] if "/" in name else "",
                    created_at="",
                    content=repo.get("description", ""),
                    tags=[repo.get("language", "Unknown")] if repo.get("language") else [],
                    extra={
                        "today_stars": repo.get("today_stars", 0),
                        "language": repo.get("language", ""),
                        "full_name": name,
                    },
                )
            )
        return items


# ===================================================================
# Product Hunt Fetcher (HTML scraping)
# ===================================================================

class _ProductHuntParser(HTMLParser):
    """Parse the Product Hunt posts page.

    Extracts product names, taglines, upvote counts, and topics
    from the Product Hunt HTML structure.
    """

    def __init__(self) -> None:
        super().__init__()
        self.products: List[Dict[str, Any]] = []
        self._current: Dict[str, Any] = {}
        self._in_title = False
        self._in_tagline = False
        self._in_votes = False
        self._in_topic = False
        self._text_buffer = ""

    def handle_starttag(self, tag: str, attrs: List[tuple]) -> None:
        attrs_dict = dict(attrs)
        cls = attrs_dict.get("class", "")

        # Product title link
        if tag == "a" and cls and ("styles_title" in cls or "title" in cls.lower()):
            self._in_title = True
            self._text_buffer = ""
            href = attrs_dict.get("href", "")
            if href:
                self._current["url"] = f"https://www.producthunt.com{href}"

        # Tagline
        if tag == "p" and cls and ("tagline" in cls or "styles_tagline" in cls):
            self._in_tagline = True
            self._text_buffer = ""

        # Vote count button
        if tag == "button" and cls and ("vote" in cls.lower() or "big-button" in cls):
            self._in_votes = True
            self._text_buffer = ""

        # Topic tag
        if tag == "a" and cls and ("topic" in cls.lower() or "tag" in cls.lower()):
            self._in_topic = True
            self._text_buffer = ""

    def handle_endtag(self, tag: str) -> None:
        if self._in_title and tag == "a":
            self._in_title = False
            self._current["name"] = self._text_buffer.strip()
            self._finalize_product()

        if self._in_tagline and tag == "p":
            self._in_tagline = False
            self._current["tagline"] = self._text_buffer.strip()

        if self._in_votes and tag == "button":
            self._in_votes = False
            text = self._text_buffer.strip().replace(",", "")
            try:
                self._current["upvotes"] = int(text) if text else 0
            except ValueError:
                self._current["upvotes"] = 0

        if self._in_topic and tag == "a":
            self._in_topic = False
            topic = self._text_buffer.strip()
            if topic and "topics" not in self._current:
                self._current["topics"] = []
            if topic:
                self._current.setdefault("topics", []).append(topic)

    def handle_data(self, data: str) -> None:
        if self._in_title or self._in_tagline or self._in_votes or self._in_topic:
            self._text_buffer += data

    def _finalize_product(self) -> None:
        """Add the current product to the list if it has a name."""
        if self._current.get("name"):
            self.products.append(self._current)
        self._current = {}


class ProductHuntFetcher:
    """Fetch today's featured products from Product Hunt.

    Scrapes ``https://www.producthunt.com/posts`` using HTMLParser.

    Args:
        timeout: HTTP timeout in seconds.
        user_agent: User-Agent header value.
    """

    POSTS_URL = "https://www.producthunt.com/posts"

    def __init__(
        self,
        timeout: int = 15,
        user_agent: str = "SocialPulse-CLI/1.0.0",
    ) -> None:
        self.timeout = timeout
        self.user_agent = user_agent

    def fetch(self) -> List[Dict[str, Any]]:
        """Fetch products from Product Hunt.

        Returns:
            List of normalized item dicts.
        """
        try:
            html = _http_get(
                self.POSTS_URL, timeout=self.timeout, user_agent=self.user_agent
            )
        except SourceUnavailableError as exc:
            print(f"  [warn] Failed to fetch Product Hunt: {exc}")
            return []

        parser = _ProductHuntParser()
        try:
            parser.feed(html)
        except Exception as exc:
            print(f"  [warn] Failed to parse Product Hunt HTML: {exc}")
            return []

        items: List[Dict[str, Any]] = []
        for product in parser.products:
            name = product.get("name", "")
            if not name:
                continue
            items.append(
                _make_item(
                    source=SOURCE_PRODUCTHUNT,
                    title=name,
                    url=product.get("url", ""),
                    score=product.get("upvotes", 0),
                    comments=0,
                    author="",
                    created_at="",
                    content=product.get("tagline", ""),
                    tags=product.get("topics", []),
                    extra={
                        "upvotes": product.get("upvotes", 0),
                        "topics": product.get("topics", []),
                    },
                )
            )
        return items


# ===================================================================
# Unified fetcher facade
# ===================================================================

class Fetcher:
    """Unified facade that dispatches to all enabled source fetchers.

    Args:
        config: A ConfigManager instance providing settings.
    """

    def __init__(self, config: Any) -> None:
        """Initialize with configuration.

        Args:
            config: ConfigManager instance.
        """
        self.config = config
        self.timeout = config.get_timeout()
        self.user_agent = config.get_user_agent()

    def fetch_all(self, sources: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Fetch items from all enabled (or specified) sources.

        Args:
            sources: Optional list of source names to fetch.
                     If None, uses config to determine enabled sources.

        Returns:
            Combined list of normalized item dicts from all sources.
        """
        if sources is None:
            sources = self.config.get_sources()

        all_items: List[Dict[str, Any]] = []

        if SOURCE_REDDIT in sources:
            print(f"  Fetching Reddit ({', '.join(self.config.get_subreddits())})...")
            reddit = RedditFetcher(
                subreddits=self.config.get_subreddits(),
                timeout=self.timeout,
                user_agent=self.user_agent,
            )
            items = reddit.fetch()
            print(f"    -> {len(items)} items")
            all_items.extend(items)

        if SOURCE_HACKERNEWS in sources:
            limit = self.config.get("hn_limit", 30)
            print(f"  Fetching Hacker News (top {limit})...")
            hn = HackerNewsFetcher(
                limit=limit,
                timeout=self.timeout,
                user_agent=self.user_agent,
            )
            items = hn.fetch()
            print(f"    -> {len(items)} items")
            all_items.extend(items)

        if SOURCE_GITHUB in sources:
            print("  Fetching GitHub Trending...")
            gh = GitHubTrendingFetcher(
                timeout=self.timeout,
                user_agent=self.user_agent,
            )
            items = gh.fetch()
            print(f"    -> {len(items)} items")
            all_items.extend(items)

        if SOURCE_PRODUCTHUNT in sources:
            print("  Fetching Product Hunt...")
            ph = ProductHuntFetcher(
                timeout=self.timeout,
                user_agent=self.user_agent,
            )
            items = ph.fetch()
            print(f"    -> {len(items)} items")
            all_items.extend(items)

        return all_items
