"""
Terminal UI dashboard for SocialPulse-CLI.

Displays results in the terminal using ANSI escape codes for colors
and formatting. No external dependencies required.
"""

import os
import sys
import textwrap
from typing import Any, Dict, List, Optional


# ===================================================================
# ANSI Color Codes
# ===================================================================

class Colors:
    """ANSI escape code constants for terminal colors."""

    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    UNDERLINE = "\033[4m"

    # Foreground colors
    BLACK = "\033[30m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    BLUE = "\033[34m"
    MAGENTA = "\033[35m"
    CYAN = "\033[36m"
    WHITE = "\033[37m"
    GRAY = "\033[90m"

    # Bright foreground
    BRIGHT_RED = "\033[91m"
    BRIGHT_GREEN = "\033[92m"
    BRIGHT_YELLOW = "\033[93m"
    BRIGHT_CYAN = "\033[96m"

    # Background colors
    BG_DARK = "\033[48;5;236m"  # Dark gray background


def colorize(text: str, color: str) -> str:
    """Wrap text in ANSI color codes.

    Args:
        text: The text to colorize.
        color: ANSI escape code string.

    Returns:
        Colorized text string.
    """
    return f"{color}{text}{Colors.RESET}"


def supports_color() -> bool:
    """Check if the terminal supports ANSI colors.

    Returns:
        True if colors are supported.
    """
    # Check for common no-color environment variables
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("TERM") in ("dumb", ""):
        return False
    # On Windows, check for ANSI support
    if sys.platform == "win32":
        return os.environ.get("ANSICON") is not None or \
               os.environ.get("WT_SESSION") is not None
    return True


# ===================================================================
# Progress Indicator
# ===================================================================

class ProgressIndicator:
    """Simple terminal progress indicator.

    Displays a spinning animation while work is in progress.
    """

    _SPINNER_FRAMES = ["|", "/", "-", "\\"]

    def __init__(self, message: str = "Working", enabled: bool = True) -> None:
        """Initialize the progress indicator.

        Args:
            message: Status message to display.
            enabled: Whether to show the indicator.
        """
        self.message = message
        self.enabled = enabled and supports_color() and sys.stderr.isatty()
        self._frame = 0
        self._active = False

    def start(self) -> None:
        """Start the progress indicator."""
        if not self.enabled:
            return
        self._active = True
        self._tick()

    def stop(self, final_message: str = "Done") -> None:
        """Stop the progress indicator.

        Args:
            final_message: Message to display after stopping.
        """
        self._active = False
        if self.enabled:
            sys.stderr.write(f"\r  {colorize(final_message, Colors.GREEN)}\n")
            sys.stderr.flush()

    def _tick(self) -> None:
        """Advance the spinner one frame."""
        if not self._active:
            return
        frame = self._SPINNER_FRAMES[self._frame % len(self._SPINNER_FRAMES)]
        sys.stderr.write(f"\r  {colorize(frame, Colors.CYAN)} {self.message}...")
        sys.stderr.flush()
        self._frame += 1


# ===================================================================
# Terminal Dashboard
# ===================================================================

class TUIDashboard:
    """Display SocialPulse results in a formatted terminal dashboard.

    Uses ANSI escape codes for colors and responsive layout based on
    terminal width detection.
    """

    def __init__(self, use_color: Optional[bool] = None) -> None:
        """Initialize the dashboard.

        Args:
            use_color: Force color on/off. None = auto-detect.
        """
        self.use_color = use_color if use_color is not None else supports_color()
        self._width = self._get_terminal_width()

    def _get_terminal_width(self) -> int:
        """Get the terminal width, with fallback.

        Returns:
            Terminal width in characters, defaulting to 80.
        """
        try:
            size = os.get_terminal_size()
            return max(size.columns, 40)
        except (OSError, ValueError):
            return 80

    def _c(self, text: str, color: str) -> str:
        """Colorize text if colors are enabled.

        Args:
            text: Text to colorize.
            color: ANSI color code.

        Returns:
            Colorized or plain text.
        """
        if self.use_color:
            return colorize(text, color)
        return text

    def _wrap(self, text: str, width: Optional[int] = None) -> str:
        """Wrap text to fit within the terminal width.

        Args:
            text: Text to wrap.
            width: Maximum width. Defaults to terminal width.

        Returns:
            Wrapped text string.
        """
        w = width or self._width
        return textwrap.fill(text, width=w)

    def _separator(self, char: str = "-", width: Optional[int] = None) -> str:
        """Create a separator line.

        Args:
            char: Character to use for the separator.
            width: Line width. Defaults to terminal width.

        Returns:
            Separator string.
        """
        w = width or self._width
        return char * w

    def _truncate(self, text: str, max_len: int) -> str:
        """Truncate text with ellipsis if too long.

        Args:
            text: Input text.
            max_len: Maximum length.

        Returns:
            Truncated text.
        """
        if len(text) <= max_len:
            return text
        return text[: max_len - 3] + "..."

    # ------------------------------------------------------------------
    # Display methods
    # ------------------------------------------------------------------

    def display_header(self, title: str = "SocialPulse") -> None:
        """Display the dashboard header.

        Args:
            title: Header title text.
        """
        w = self._width
        print()
        print(self._c(self._separator("="), Colors.DIM))
        padded = title.center(w)
        print(self._c(padded, Colors.CYAN + Colors.BOLD))
        print(self._c(self._separator("="), Colors.DIM))
        print()

    def display_summary(
        self,
        total_items: int,
        total_clusters: int,
        source_counts: Dict[str, int],
        tracked_count: int = 0,
    ) -> None:
        """Display the summary statistics panel.

        Args:
            total_items: Total number of items fetched.
            total_clusters: Total number of clusters.
            source_counts: Dict mapping source names to item counts.
            tracked_count: Number of tracked keywords.
        """
        print(self._c("  SUMMARY", Colors.CYAN + Colors.BOLD))
        print(self._c(self._separator("-", self._width - 4), Colors.DIM))
        print(f"  Items:    {self._c(str(total_items), Colors.GREEN + Colors.BOLD)}")
        print(f"  Clusters: {self._c(str(total_clusters), Colors.GREEN + Colors.BOLD)}")
        if tracked_count:
            print(f"  Tracked:  {self._c(str(tracked_count), Colors.YELLOW)}")
        print()
        print("  Sources:")
        for src, cnt in sorted(source_counts.items()):
            bar_len = min(cnt // 5, 30)
            bar = self._c("#" * bar_len, Colors.BLUE)
            print(f"    {src:<15} {bar} {cnt}")
        print()

    def display_clusters(
        self, clusters: List[Dict[str, Any]], max_display: int = 10
    ) -> None:
        """Display top clusters with scores and keywords.

        Args:
            clusters: List of cluster dicts.
            max_display: Maximum number of clusters to show.
        """
        print(self._c("  TOP CLUSTERS", Colors.CYAN + Colors.BOLD))
        print(self._c(self._separator("-", self._width - 4), Colors.DIM))

        if not clusters:
            print(self._c("  No clusters found.", Colors.DIM))
            print()
            return

        for i, cluster in enumerate(clusters[:max_display], 1):
            title = cluster.get("representative_title", "Untitled")
            score = cluster.get("composite_score", 0)
            sources = cluster.get("sources", [])
            n_items = len(cluster.get("items", []))
            keywords = cluster.get("top_keywords", [])

            # Title line
            title_str = self._truncate(title, self._width - 20)
            score_str = self._c(f"[{score:.0f}]", Colors.GREEN)
            print(f"  {i:2}. {title_str} {score_str}")

            # Metadata line
            meta_parts = []
            if sources:
                meta_parts.append(f"sources: {', '.join(sources)}")
            meta_parts.append(f"items: {n_items}")
            meta_line = " | ".join(meta_parts)
            print(f"      {self._c(meta_line, Colors.DIM)}")

            # Keywords line
            if keywords:
                kw_str = ", ".join(
                    self._c(kw, Colors.YELLOW) for kw in keywords[:5]
                )
                print(f"      keywords: {kw_str}")

            print()

    def display_items_by_source(
        self, items: List[Dict[str, Any]], max_per_source: int = 5
    ) -> None:
        """Display top items grouped by source.

        Args:
            items: List of scored item dicts.
            max_per_source: Maximum items to show per source.
        """
        print(self._c("  TOP ITEMS BY SOURCE", Colors.CYAN + Colors.BOLD))
        print(self._c(self._separator("-", self._width - 4), Colors.DIM))

        # Group by source
        sources: Dict[str, List[Dict[str, Any]]] = {}
        for item in items:
            src = item.get("source", "unknown")
            sources.setdefault(src, []).append(item)

        for source in sorted(sources.keys()):
            source_items = sorted(
                sources[source],
                key=lambda x: x.get("composite_score", 0),
                reverse=True,
            )
            print(
                f"  {self._c(source.upper(), Colors.MAGENTA + Colors.BOLD)}"
                f" ({len(source_items)} items)"
            )

            for i, item in enumerate(source_items[:max_per_source], 1):
                title = self._truncate(item.get("title", ""), self._width - 30)
                score = item.get("composite_score", 0)
                comments = item.get("comments", 0)
                score_str = self._c(f"{score:.0f}", Colors.GREEN)
                comment_str = self._c(f"({comments}c)", Colors.DIM)
                print(f"    {i}. {title} {score_str} {comment_str}")

            print()

    def display_keyword_cloud(
        self, keywords: List[Dict[str, Any]], max_display: int = 20
    ) -> None:
        """Display a simple keyword cloud in the terminal.

        Args:
            keywords: List of keyword dicts with 'keyword' and 'item_count'.
            max_display: Maximum keywords to show.
        """
        print(self._c("  KEYWORD CLOUD", Colors.CYAN + Colors.BOLD))
        print(self._c(self._separator("-", self._width - 4), Colors.DIM))

        if not keywords:
            print(self._c("  No keywords found.", Colors.DIM))
            print()
            return

        # Find max count for scaling
        max_count = max(
            (kw.get("item_count", 0) for kw in keywords), default=1
        ) or 1

        line_parts: List[str] = []
        line_len = 0
        for kw in keywords[:max_display]:
            word = kw.get("keyword", "")
            count = kw.get("item_count", 0)
            # Scale the display: more frequent = brighter
            ratio = count / max_count
            if ratio > 0.7:
                color = Colors.BRIGHT_YELLOW + Colors.BOLD
            elif ratio > 0.4:
                color = Colors.YELLOW
            else:
                color = Colors.DIM

            tag = f"{self._c(word, color)}({count})"
            tag_len = len(word) + len(str(count)) + 3  # +3 for parens/space

            if line_len + tag_len > self._width - 6:
                print(f"    {' '.join(line_parts)}")
                line_parts = []
                line_len = 0

            line_parts.append(tag)
            line_len += tag_len

        if line_parts:
            print(f"    {' '.join(line_parts)}")
        print()

    def display_trending(
        self, trending: List[Dict[str, Any]], max_display: int = 10
    ) -> None:
        """Display trending keywords.

        Args:
            trending: List of trending keyword dicts.
            max_display: Maximum items to show.
        """
        print(self._c("  TRENDING KEYWORDS", Colors.CYAN + Colors.BOLD))
        print(self._c(self._separator("-", self._width - 4), Colors.DIM))

        if not trending:
            print(self._c("  No trending keywords detected.", Colors.DIM))
            print()
            return

        for i, t in enumerate(trending[:max_display], 1):
            kw = t.get("keyword", "")
            ratio = t.get("trend_ratio", 0)
            status = t.get("status", "")
            cur = t.get("current_count", 0)

            if status == "new":
                status_str = self._c("NEW", Colors.YELLOW + Colors.BOLD)
            else:
                ratio_str = f"{ratio:.1f}x" if ratio != float("inf") else "INF"
                status_str = self._c(f"{ratio_str}", Colors.GREEN + Colors.BOLD)

            kw_str = self._c(kw, Colors.YELLOW)
            count_str = self._c(f"(count: {cur})", Colors.DIM)
            print(f"  {i:2}. {kw_str} {status_str} {count_str}")

        print()

    def display_tracked_keywords(
        self, keywords: List[Dict[str, Any]]
    ) -> None:
        """Display the list of tracked keywords.

        Args:
            keywords: List of tracked keyword dicts.
        """
        print(self._c("  TRACKED KEYWORDS", Colors.CYAN + Colors.BOLD))
        print(self._c(self._separator("-", self._width - 4), Colors.DIM))

        if not keywords:
            print(self._c("  No tracked keywords.", Colors.DIM))
            print()
            return

        for kw in keywords:
            word = kw.get("keyword", "")
            created = kw.get("created_at", "")
            print(f"    {self._c(word, Colors.YELLOW)} "
                  f"{self._c(f'(since {created})', Colors.DIM)}")
        print()

    def display_error(self, message: str) -> None:
        """Display an error message.

        Args:
            message: Error message text.
        """
        print(self._c(f"  ERROR: {message}", Colors.RED + Colors.BOLD))

    def display_warning(self, message: str) -> None:
        """Display a warning message.

        Args:
            message: Warning message text.
        """
        print(self._c(f"  WARNING: {message}", Colors.YELLOW))

    def display_success(self, message: str) -> None:
        """Display a success message.

        Args:
            message: Success message text.
        """
        print(self._c(f"  {message}", Colors.GREEN))

    def display_info(self, message: str) -> None:
        """Display an informational message.

        Args:
            message: Info message text.
        """
        print(self._c(f"  {message}", Colors.DIM))

    def display_footer(self) -> None:
        """Display the dashboard footer."""
        print(self._c(self._separator("=", self._width), Colors.DIM))
        print(
            self._c(
                "  Generated by SocialPulse-CLI v1.0.0",
                Colors.DIM,
            )
        )
        print()
