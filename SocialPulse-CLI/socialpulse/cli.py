"""
Main CLI entry point for SocialPulse-CLI.

Provides an argparse-based command-line interface with subcommands for
searching, trending detection, keyword tracking, report generation,
history viewing, and configuration management.

Usage:
    socialpulse init              # Initialize database and config
    socialpulse trending          # Get today's trending topics
    socialpulse search [query]    # Search across all sources
    socialpulse track <keyword>   # Add keyword to tracking
    socialpulse untrack <keyword> # Remove keyword from tracking
    socialpulse report            # Generate a report
    socialpulse history           # Show historical data
    socialpulse config            # Manage configuration
"""

import argparse
import os
import sys
import time
from typing import List, Optional

# Ensure the package can be imported when running as a script
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from socialpulse import __version__, ALL_SOURCES  # noqa: E402
from socialpulse.cluster import ClusterEngine  # noqa: E402
from socialpulse.config import ConfigManager  # noqa: E402
from socialpulse.database import DatabaseManager  # noqa: E402
from socialpulse.fetcher import Fetcher  # noqa: E402
from socialpulse.parser import parse_items  # noqa: E402
from socialpulse.reporter import ReportGenerator  # noqa: E402
from socialpulse.scorer import ScoreEngine  # noqa: E402
from socialpulse.tui import TUIDashboard  # noqa: E402


# ===================================================================
# Pipeline
# ===================================================================

def run_pipeline(
    config: ConfigManager,
    db: DatabaseManager,
    sources: Optional[List[str]] = None,
    query: Optional[str] = None,
    verbose: bool = False,
) -> dict:
    """Execute the full SocialPulse pipeline: fetch -> parse -> dedup
    -> cluster -> score.

    Args:
        config: Configuration manager.
        db: Database manager.
        sources: Optional list of sources to fetch.
        query: Optional query filter for item titles/content.
        verbose: Enable verbose output.

    Returns:
        Dictionary with 'items', 'clusters', 'keywords', 'trending'.
    """
    # 1. Fetch
    print("\n  Fetching data from sources...")
    fetcher = Fetcher(config)
    items = fetcher.fetch_all(sources=sources)

    if not items:
        print("  No items fetched. Nothing to process.")
        return {"items": [], "clusters": [], "keywords": [], "trending": []}

    # 2. Parse
    if verbose:
        print(f"  Parsing {len(items)} items...")
    items = parse_items(items)

    # 3. Dedup against database
    if verbose:
        print("  Deduplicating against database...")
    new_items = []
    for item in items:
        if not db.is_item_seen(item.get("hash", "")):
            new_items.append(item)

    if verbose:
        print(f"    {len(new_items)} new items, "
              f"{len(items) - len(new_items)} duplicates skipped")

    # 4. Save to database
    if verbose:
        print("  Saving to database...")
    db.save_items(new_items)
    db.update_keywords(new_items)

    # 5. Cluster
    if verbose:
        print("  Clustering items...")
    threshold = config.get("cluster_threshold", 0.3)
    engine = ClusterEngine(threshold=threshold)
    clusters = engine.cluster_items(items)
    clusters = engine.merge_similar_clusters(clusters)

    # 6. Score
    if verbose:
        print("  Scoring items and clusters...")
    scorer = ScoreEngine()
    items = scorer.score_items(items)
    cluster_dicts = [c.to_dict() for c in clusters]
    cluster_dicts = scorer.score_clusters(cluster_dicts)

    # 7. Query filter
    if query:
        query_lower = query.lower()
        items = [
            item for item in items
            if query_lower in item.get("title", "").lower()
            or query_lower in item.get("content", "").lower()
        ]
        cluster_dicts = [
            c for c in cluster_dicts
            if query_lower in c.get("representative_title", "").lower()
        ]

    # 8. Keyword stats
    keywords = db.get_keyword_stats(limit=30)

    # 9. Trending detection
    trending = []
    historical_items = db.get_items(limit=500, days=config.get("history_days", 7))
    if historical_items:
        from socialpulse.scorer import TrendingDetector
        detector = TrendingDetector()
        detector.update_historical(historical_items)
        trending = detector.detect_trending(items, top_n=15)

    return {
        "items": items,
        "clusters": cluster_dicts,
        "keywords": keywords,
        "trending": trending,
    }


# ===================================================================
# Subcommand handlers
# ===================================================================

def cmd_init(args: argparse.Namespace) -> int:
    """Initialize the database and configuration.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success).
    """
    config_dir = os.path.join(os.path.expanduser("~"), ".socialpulse")
    os.makedirs(config_dir, exist_ok=True)

    config = ConfigManager()
    config.save()

    db = DatabaseManager()

    print(f"  SocialPulse initialized successfully.")
    print(f"  Config: {config.config_path}")
    print(f"  Database: {db.db_path}")
    return 0


def cmd_search(args: argparse.Namespace) -> int:
    """Search across all sources with optional query filter.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    config = ConfigManager()
    db = DatabaseManager()

    sources = _parse_sources(args.sources, config)
    result = run_pipeline(
        config=config,
        db=db,
        sources=sources,
        query=args.query or None,
        verbose=args.verbose,
    )

    dashboard = TUIDashboard()
    dashboard.display_header("SocialPulse Search")
    if args.query:
        dashboard.display_info(f'Query: "{args.query}"')

    source_counts = _count_sources(result["items"])
    dashboard.display_summary(
        total_items=len(result["items"]),
        total_clusters=len(result["clusters"]),
        source_counts=source_counts,
    )
    dashboard.display_clusters(result["clusters"])
    dashboard.display_items_by_source(result["items"])
    dashboard.display_keyword_cloud(result["keywords"])
    dashboard.display_trending(result["trending"])
    dashboard.display_footer()

    return 0


def cmd_trending(args: argparse.Namespace) -> int:
    """Display today's trending topics across sources.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success).
    """
    config = ConfigManager()
    db = DatabaseManager()

    sources = _parse_sources(args.sources, config)
    result = run_pipeline(
        config=config,
        db=db,
        sources=sources,
        verbose=args.verbose,
    )

    dashboard = TUIDashboard()
    dashboard.display_header("SocialPulse Trending")

    source_counts = _count_sources(result["items"])
    dashboard.display_summary(
        total_items=len(result["items"]),
        total_clusters=len(result["clusters"]),
        source_counts=source_counts,
    )
    dashboard.display_clusters(result["clusters"])
    dashboard.display_trending(result["trending"])
    dashboard.display_keyword_cloud(result["keywords"])
    dashboard.display_footer()

    return 0


def cmd_track(args: argparse.Namespace) -> int:
    """Add a keyword to the tracking list.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    keyword = args.keyword.strip()
    if not keyword:
        print("  Error: Please provide a keyword to track.")
        return 1

    db = DatabaseManager()
    added = db.save_tracked_keyword(keyword)

    if added:
        print(f"  Tracking keyword: {keyword}")
    else:
        print(f"  Keyword already tracked: {keyword}")
    return 0


def cmd_untrack(args: argparse.Namespace) -> int:
    """Remove a keyword from the tracking list.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    keyword = args.keyword.strip()
    if not keyword:
        print("  Error: Please provide a keyword to untrack.")
        return 1

    db = DatabaseManager()
    removed = db.remove_tracked_keyword(keyword)

    if removed:
        print(f"  Stopped tracking: {keyword}")
    else:
        print(f"  Keyword not found in tracking list: {keyword}")
    return 0


def cmd_report(args: argparse.Namespace) -> int:
    """Generate a report in the specified format.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    config = ConfigManager()
    db = DatabaseManager()

    sources = _parse_sources(args.sources, config)
    result = run_pipeline(
        config=config,
        db=db,
        sources=sources,
        verbose=args.verbose,
    )

    stats = db.get_stats()
    generator = ReportGenerator(
        items=result["items"],
        clusters=result["clusters"],
        keywords=result["keywords"],
        trending=result["trending"],
        stats=stats,
    )

    fmt = args.format or config.get("output_format", "md")
    output_path = args.output or None

    content = generator.generate(format=fmt, output=output_path)

    if output_path:
        print(f"  Report saved to: {output_path}")
    else:
        print(content)

    return 0


def cmd_history(args: argparse.Namespace) -> int:
    """Show historical data from the database.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success).
    """
    db = DatabaseManager()
    days = args.days or 7

    stats = db.get_stats()
    items = db.get_items(limit=50, days=days)

    dashboard = TUIDashboard()
    dashboard.display_header(f"SocialPulse History ({days} days)")
    dashboard.display_summary(
        total_items=stats.get("total_items", 0),
        total_clusters=stats.get("total_clusters", 0),
        source_counts=stats.get("source_counts", {}),
        tracked_count=stats.get("total_tracked", 0),
    )

    # Show tracked keywords
    tracked = db.get_tracked_keywords()
    if tracked:
        dashboard.display_tracked_keywords(tracked)

    # Show keyword stats
    keywords = db.get_keyword_stats(limit=20)
    dashboard.display_keyword_cloud(keywords)

    dashboard.display_footer()
    return 0


def cmd_config(args: argparse.Namespace) -> int:
    """Manage configuration settings.

    Args:
        args: Parsed command-line arguments.

    Returns:
        Exit code (0 for success, 1 for error).
    """
    config = ConfigManager()

    if args.set:
        # Parse KEY=VALUE
        parts = args.set.split("=", 1)
        if len(parts) != 2:
            print("  Error: Use --set KEY=VALUE format.")
            return 1
        key, value = parts[0].strip(), parts[1].strip()

        # Try to parse as number or boolean
        if value.lower() in ("true", "false"):
            value = value.lower() == "true"
        else:
            try:
                value = int(value)
            except ValueError:
                try:
                    value = float(value)
                except ValueError:
                    pass  # Keep as string

        config.set(key, value)
        config.save()
        print(f"  Set {key} = {value}")
    else:
        # Show current config
        import json
        print(json.dumps(config.to_dict(), indent=2, ensure_ascii=False))

    return 0


# ===================================================================
# Helpers
# ===================================================================

def _parse_sources(
    sources_arg: Optional[str], config: ConfigManager
) -> Optional[List[str]]:
    """Parse the --sources CLI argument.

    Args:
        sources_arg: Comma-separated source string or None.
        config: Configuration manager for defaults.

    Returns:
        List of source names, or None to use config defaults.
    """
    if not sources_arg:
        return None
    sources = [s.strip().lower() for s in sources_arg.split(",")]
    valid = [s for s in sources if s in ALL_SOURCES]
    if not valid:
        return None
    return valid


def _count_sources(items: list) -> dict:
    """Count items per source.

    Args:
        items: List of item dicts.

    Returns:
        Dict mapping source names to counts.
    """
    counts: dict = {}
    for item in items:
        src = item.get("source", "unknown")
        counts[src] = counts.get(src, 0) + 1
    return counts


# ===================================================================
# Argument parser
# ===================================================================

def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with all subcommands.

    Returns:
        Configured ArgumentParser.
    """
    parser = argparse.ArgumentParser(
        prog="socialpulse",
        description=(
            "SocialPulse-CLI: Terminal social signal aggregation "
            "and intelligent insight engine."
        ),
        epilog="Example: socialpulse trending --sources reddit,hackernews",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"SocialPulse-CLI v{__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Common parent parser for shared arguments
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=False,
        help="Enable verbose output.",
    )
    common.add_argument(
        "--quiet", "-q",
        action="store_true",
        default=False,
        help="Suppress non-essential output.",
    )
    common.add_argument(
        "--sources", "-s",
        type=str,
        default=None,
        help="Comma-separated list of sources (reddit,hackernews,github,producthunt).",
    )

    # init
    subparsers.add_parser(
        "init", help="Initialize database and configuration.",
        parents=[common],
    )

    # search
    search_parser = subparsers.add_parser(
        "search", help="Search across all sources.",
        parents=[common],
    )
    search_parser.add_argument(
        "query", nargs="?", default=None, help="Search query filter."
    )

    # trending
    subparsers.add_parser(
        "trending", help="Get today's trending topics.",
        parents=[common],
    )

    # track
    track_parser = subparsers.add_parser(
        "track", help="Add a keyword to tracking.",
        parents=[common],
    )
    track_parser.add_argument("keyword", help="Keyword to track.")

    # untrack
    untrack_parser = subparsers.add_parser(
        "untrack", help="Remove a keyword from tracking.",
        parents=[common],
    )
    untrack_parser.add_argument("keyword", help="Keyword to untrack.")

    # report
    report_parser = subparsers.add_parser(
        "report", help="Generate a report.",
        parents=[common],
    )
    report_parser.add_argument(
        "--format", "-f",
        choices=["md", "json", "html", "csv"],
        default=None,
        help="Report format (default: md).",
    )
    report_parser.add_argument(
        "--output", "-o",
        type=str,
        default=None,
        help="Output file path.",
    )

    # history
    history_parser = subparsers.add_parser(
        "history", help="Show historical data.",
        parents=[common],
    )
    history_parser.add_argument(
        "--days", "-d",
        type=int,
        default=7,
        help="Number of days to look back (default: 7).",
    )

    # config
    config_parser = subparsers.add_parser(
        "config", help="Manage configuration.",
        parents=[common],
    )
    config_parser.add_argument(
        "--set",
        type=str,
        default=None,
        help="Set a config value (KEY=VALUE).",
    )

    return parser


# ===================================================================
# Main entry point
# ===================================================================

def main(argv: Optional[List[str]] = None) -> int:
    """Main entry point for the SocialPulse CLI.

    Args:
        argv: Command-line arguments. Defaults to sys.argv[1:].

    Returns:
        Exit code (0 for success, non-zero for errors).
    """
    parser = build_parser()
    args = parser.parse_args(argv)

    if not args.command:
        parser.print_help()
        return 0

    # Dispatch to subcommand handler
    handlers = {
        "init": cmd_init,
        "search": cmd_search,
        "trending": cmd_trending,
        "track": cmd_track,
        "untrack": cmd_untrack,
        "report": cmd_report,
        "history": cmd_history,
        "config": cmd_config,
    }

    handler = handlers.get(args.command)
    if not handler:
        parser.print_help()
        return 1

    try:
        return handler(args)
    except KeyboardInterrupt:
        print("\n  Interrupted.")
        return 130
    except Exception as exc:
        print(f"  Error: {exc}")
        if getattr(args, "verbose", False):
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
