"""
Content parsing engine for SocialPulse-CLI.

Provides utilities for extracting clean text from HTML, pulling out
metadata (dates, numbers, URLs, hashtags, mentions), performing simple
TF-based keyword extraction, and normalizing content.
"""

import hashlib
import html
import re
from collections import Counter
from html.parser import HTMLParser
from typing import Dict, List, Optional, Tuple


# ===================================================================
# HTML Text Extraction
# ===================================================================

class HTMLTextExtractor(HTMLParser):
    """Extract visible text content from HTML, stripping all tags.

    Usage::

        extractor = HTMLTextExtractor()
        extractor.feed(html_string)
        clean_text = extractor.get_text()
    """

    def __init__(self) -> None:
        super().__init__()
        self._result: List[str] = []
        self._skip = False  # True when inside <script> or <style>

    def handle_starttag(self, tag: str, attrs: list) -> None:
        """Track script/style elements to skip their content."""
        if tag.lower() in ("script", "style", "noscript"):
            self._skip = True
        # Add space for block-level elements
        if tag.lower() in ("p", "div", "br", "h1", "h2", "h3", "h4", "h5", "h6",
                           "li", "tr", "td", "th", "blockquote", "pre"):
            self._result.append(" ")

    def handle_endtag(self, tag: str) -> None:
        """Stop skipping after script/style close."""
        if tag.lower() in ("script", "style", "noscript"):
            self._skip = False

    def handle_data(self, data: str) -> None:
        """Append text data unless we are inside a skipped element."""
        if not self._skip:
            self._result.append(data)

    def handle_entityref(self, name: str) -> None:
        """Decode named HTML entities (e.g. &amp;)."""
        if not self._skip:
            self._result.append(html.unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        """Decode numeric HTML entities (e.g. &#1234;)."""
        if not self._skip:
            self._result.append(html.unescape(f"&#{name};"))

    def get_text(self) -> str:
        """Return the extracted text with normalized whitespace.

        Returns:
            Clean text string with collapsed whitespace.
        """
        raw = "".join(self._result)
        # Collapse multiple whitespace characters into a single space
        return re.sub(r"\s+", " ", raw).strip()


def extract_text_from_html(html_content: str) -> str:
    """Convenience function to extract clean text from HTML.

    Args:
        html_content: Raw HTML string.

    Returns:
        Cleaned text with tags removed and whitespace normalized.
    """
    extractor = HTMLTextExtractor()
    try:
        extractor.feed(html_content)
    except Exception:
        # If parsing fails, return the raw content stripped of obvious tags
        return re.sub(r"<[^>]+>", " ", html_content)
    return extractor.get_text()


# ===================================================================
# Metadata Extraction
# ===================================================================

class MetadataExtractor:
    """Extract structured metadata from text content.

    Identifies dates, numbers, URLs, hashtags, and @mentions.
    """

    # Regex patterns
    _URL_RE = re.compile(
        r"https?://(?:www\.)?[^\s<>\")']+",
        re.IGNORECASE,
    )
    _HASHTAG_RE = re.compile(r"#\w+")
    _MENTION_RE = re.compile(r"@\w+")
    _DATE_RE = re.compile(
        r"""
        (?:\d{4}[-/]\d{2}[-/]\d{2})       # 2024-01-15 or 2024/01/15
        | (?:\d{2}[-/]\d{2}[-/]\d{2,4})    # 01-15-2024
        | (?:(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?
           \s+\d{1,2},?\s+\d{2,4})        # Jan 15, 2024
        """,
        re.VERBOSE | re.IGNORECASE,
    )
    _NUMBER_RE = re.compile(r"\b\d[\d,]*\.?\d*\b")

    @classmethod
    def extract(cls, text: str) -> Dict[str, List[str]]:
        """Extract all metadata types from the given text.

        Args:
            text: Input text to analyze.

        Returns:
            Dictionary with keys: urls, hashtags, mentions, dates, numbers.
        """
        return {
            "urls": cls.extract_urls(text),
            "hashtags": cls.extract_hashtags(text),
            "mentions": cls.extract_mentions(text),
            "dates": cls.extract_dates(text),
            "numbers": cls.extract_numbers(text),
        }

    @classmethod
    def extract_urls(cls, text: str) -> List[str]:
        """Extract all URLs from text.

        Args:
            text: Input text.

        Returns:
            List of URL strings.
        """
        return cls._URL_RE.findall(text)

    @classmethod
    def extract_hashtags(cls, text: str) -> List[str]:
        """Extract all hashtags (#tag) from text.

        Args:
            text: Input text.

        Returns:
            List of hashtag strings (including the #).
        """
        return cls._HASHTAG_RE.findall(text)

    @classmethod
    def extract_mentions(cls, text: str) -> List[str]:
        """Extract all @mentions from text.

        Args:
            text: Input text.

        Returns:
            List of mention strings (including the @).
        """
        return cls._MENTION_RE.findall(text)

    @classmethod
    def extract_dates(cls, text: str) -> List[str]:
        """Extract date-like strings from text.

        Args:
            text: Input text.

        Returns:
            List of date strings.
        """
        return cls._DATE_RE.findall(text)

    @classmethod
    def extract_numbers(cls, text: str) -> List[str]:
        """Extract numeric values from text.

        Args:
            text: Input text.

        Returns:
            List of number strings.
        """
        return cls._NUMBER_RE.findall(text)


# ===================================================================
# Keyword Extraction (TF-based, no external dependencies)
# ===================================================================

# Common English stop words to filter out
_STOP_WORDS = frozenset(
    """
    a an and are as at be but by for if in into is it no not of on or
    such that the their then there these they this to was will with
    i me my we you he she it him her us them what which who whom
    been being have has had do does did would could should may might
    shall can need dare ought used going get got let make put seem
    take come go give know think see look want tell say said also
    just very much more most some any all each every both few many
    other new one two first last long great little own same big
    high small large next old young important still well back
    over after before between under again further once here
    about up out down off through during without within along
    against using while how too only even from your our its
    than them were been being have has had having does doing
    """.split()
)


class KeywordExtractor:
    """Extract top keywords from text using a simple TF-based approach.

    This is a lightweight keyword extractor that does not require NLTK
    or any external NLP library. It uses term frequency with stop-word
    filtering and minimum length requirements.

    Usage::

        ke = KeywordExtractor()
        keywords = ke.extract("Some long text about machine learning...")
        # Returns: ["machine", "learning", ...]
    """

    # Minimum word length to be considered a keyword candidate
    MIN_WORD_LENGTH = 3
    # Maximum number of keywords to return
    MAX_KEYWORDS = 10
    # Regex to split text into word tokens
    _TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9_-]*")

    def extract(self, text: str, top_n: Optional[int] = None) -> List[str]:
        """Extract top keywords from text based on term frequency.

        Args:
            text: Input text to analyze.
            top_n: Number of keywords to return. Defaults to MAX_KEYWORDS.

        Returns:
            List of keyword strings ordered by frequency (descending).
        """
        if not text:
            return []

        top_n = top_n or self.MAX_KEYWORDS

        # Tokenize
        tokens = self._TOKEN_RE.findall(text.lower())

        # Filter stop words and short words
        candidates = [
            t for t in tokens
            if len(t) >= self.MIN_WORD_LENGTH and t not in _STOP_WORDS
        ]

        if not candidates:
            return []

        # Count term frequencies
        freq = Counter(candidates)

        # Return top N keywords
        return [word for word, _count in freq.most_common(top_n)]


# ===================================================================
# Content Cleaner
# ===================================================================

class ContentCleaner:
    """Clean and normalize text content.

    Removes HTML tags, decodes entities, normalizes whitespace, and
    truncates overly long content.
    """

    # Maximum content length to keep (characters)
    MAX_LENGTH = 2000

    @classmethod
    def clean(cls, text: str, max_length: Optional[int] = None) -> str:
        """Clean text content by removing HTML, normalizing whitespace,
        and decoding entities.

        Args:
            text: Raw text (may contain HTML).
            max_length: Maximum length to keep. Defaults to MAX_LENGTH.

        Returns:
            Cleaned text string.
        """
        if not text:
            return ""

        max_length = max_length or cls.MAX_LENGTH

        # Strip HTML tags
        text = re.sub(r"<[^>]+>", " ", text)

        # Decode HTML entities
        text = html.unescape(text)

        # Normalize whitespace
        text = re.sub(r"\s+", " ", text).strip()

        # Truncate if needed
        if len(text) > max_length:
            text = text[:max_length].rsplit(" ", 1)[0] + "..."

        return text

    @classmethod
    def normalize_whitespace(cls, text: str) -> str:
        """Collapse all whitespace sequences into single spaces.

        Args:
            text: Input text.

        Returns:
            Text with normalized whitespace.
        """
        return re.sub(r"[\t\r\n]+", " ", re.sub(r"  +", " ", text)).strip()


# ===================================================================
# Item Hashing (for deduplication)
# ===================================================================

def compute_item_hash(item: Dict) -> str:
    """Compute a deterministic hash for an item to enable deduplication.

    The hash is based on source + title + url so that the same story
    appearing across multiple fetches can be identified.

    Args:
        item: Normalized item dictionary.

    Returns:
        SHA-256 hex digest string.
    """
    key = f"{item.get('source', '')}|{item.get('title', '')}|{item.get('url', '')}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()


# ===================================================================
# Convenience: parse all items
# ===================================================================

def parse_items(items: List[Dict]) -> List[Dict]:
    """Run the full parsing pipeline on a list of items.

    For each item this:
    1. Cleans the title and content.
    2. Extracts metadata from content.
    3. Extracts keywords from title + content.
    4. Computes a deduplication hash.

    Args:
        items: List of normalized item dicts (from fetchers).

    Returns:
        The same list of items, enriched with parsed fields.
    """
    cleaner = ContentCleaner()
    keyword_extractor = KeywordExtractor()
    metadata_extractor = MetadataExtractor()

    for item in items:
        # Clean fields
        item["title"] = cleaner.clean(item.get("title", ""), max_length=500)
        item["content"] = cleaner.clean(item.get("content", ""), max_length=2000)

        # Extract metadata from content
        meta = metadata_extractor.extract(item.get("content", ""))
        item["metadata"] = meta

        # Extract keywords from combined title + content
        combined = f"{item.get('title', '')} {item.get('content', '')}"
        item["keywords"] = keyword_extractor.extract(combined, top_n=10)

        # Compute hash for deduplication
        item["hash"] = compute_item_hash(item)

    return items
