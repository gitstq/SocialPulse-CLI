"""
SocialPulse-CLI: A lightweight terminal social signal aggregation
and intelligent insight engine.

This package provides multi-source social signal fetching, content parsing,
intelligent clustering, multi-dimensional scoring, and report generation
for tech trends across Reddit, Hacker News, GitHub, and Product Hunt.

Usage:
    socialpulse init          # Initialize database and config
    socialpulse trending     # Get today's trending topics
    socialpulse search [q]   # Search across all sources
    socialpulse report       # Generate a report
    socialpulse --help       # Show all commands
"""

__version__ = "1.0.0"
__author__ = "SocialPulse Team"
__description__ = "Terminal social signal aggregation and insight engine"

# Source identifier constants
SOURCE_REDDIT = "reddit"
SOURCE_HACKERNEWS = "hackernews"
SOURCE_GITHUB = "github"
SOURCE_PRODUCTHUNT = "producthunt"

ALL_SOURCES = [SOURCE_REDDIT, SOURCE_HACKERNEWS, SOURCE_GITHUB, SOURCE_PRODUCTHUNT]
