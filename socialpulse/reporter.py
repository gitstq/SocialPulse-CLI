"""
Multi-format report generator for SocialPulse-CLI.

Generates reports in Markdown, JSON, HTML (dark-mode), and CSV formats.
Each report includes summary statistics, top clusters, top items per source,
keyword trends, and a timestamp.
"""

import csv
import io
import json
import time
from typing import Any, Dict, List, Optional


class ReportError(Exception):
    """Raised when report generation fails."""

    pass


class ReportGenerator:
    """Generate reports in multiple formats.

    Args:
        items: List of scored item dicts.
        clusters: List of scored cluster dicts.
        keywords: List of keyword stats dicts.
        trending: List of trending keyword dicts.
        stats: Optional database stats dict.
    """

    def __init__(
        self,
        items: List[Dict[str, Any]],
        clusters: List[Dict[str, Any]],
        keywords: Optional[List[Dict[str, Any]]] = None,
        trending: Optional[List[Dict[str, Any]]] = None,
        stats: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Initialize the report generator.

        Args:
            items: List of scored item dicts.
            clusters: List of scored cluster dicts.
            keywords: Optional keyword stats.
            trending: Optional trending keywords.
            stats: Optional database statistics.
        """
        self.items = items
        self.clusters = clusters
        self.keywords = keywords or []
        self.trending = trending or []
        self.stats = stats or {}
        self.timestamp = time.strftime(
            "%Y-%m-%d %H:%M:%S UTC", time.gmtime()
        )

    def generate(
        self, format: str = "md", output: Optional[str] = None
    ) -> str:
        """Generate a report in the specified format.

        Args:
            format: Report format -- 'md', 'json', 'html', or 'csv'.
            output: Optional file path to write the report to.

        Returns:
            The report content as a string.

        Raises:
            ReportError: If the format is unsupported or writing fails.
        """
        generators = {
            "md": self._generate_markdown,
            "markdown": self._generate_markdown,
            "json": self._generate_json,
            "html": self._generate_html,
            "csv": self._generate_csv,
        }

        gen_func = generators.get(format.lower())
        if not gen_func:
            raise ReportError(
                f"Unsupported format '{format}'. "
                f"Supported: {', '.join(generators.keys())}"
            )

        content = gen_func()

        if output:
            try:
                with open(output, "w", encoding="utf-8") as fh:
                    fh.write(content)
            except (OSError, IOError) as exc:
                raise ReportError(f"Failed to write report to {output}: {exc}") from exc

        return content

    # ===================================================================
    # Markdown Report
    # ===================================================================

    def _generate_markdown(self) -> str:
        """Generate a Markdown report.

        Returns:
            Markdown formatted report string.
        """
        lines: List[str] = []

        # Header
        lines.append("# SocialPulse Report")
        lines.append(f"**Generated:** {self.timestamp}")
        lines.append("")

        # Summary
        lines.append("## Summary")
        lines.append("")
        source_counts: Dict[str, int] = {}
        for item in self.items:
            src = item.get("source", "unknown")
            source_counts[src] = source_counts.get(src, 0) + 1

        lines.append(f"- **Total Items:** {len(self.items)}")
        lines.append(f"- **Total Clusters:** {len(self.clusters)}")
        lines.append(f"- **Sources:** {', '.join(source_counts.keys())}")
        for src, cnt in sorted(source_counts.items()):
            lines.append(f"  - {src}: {cnt} items")
        lines.append("")

        # Top Clusters
        lines.append("## Top Clusters")
        lines.append("")
        if self.clusters:
            lines.append("| # | Topic | Score | Sources | Items | Keywords |")
            lines.append("|---|-------|-------|---------|-------|----------|")
            for i, cluster in enumerate(self.clusters[:15], 1):
                title = cluster.get("representative_title", "")[:60]
                score = cluster.get("composite_score", 0)
                sources = ", ".join(cluster.get("sources", []))
                n_items = len(cluster.get("items", []))
                kws = ", ".join(cluster.get("top_keywords", [])[:5])
                lines.append(
                    f"| {i} | {title} | {score} | {sources} | {n_items} | {kws} |"
                )
        else:
            lines.append("No clusters found.")
        lines.append("")

        # Top Items per Source
        lines.append("## Top Items by Source")
        lines.append("")
        for source in sorted(source_counts.keys()):
            source_items = [
                item for item in self.items
                if item.get("source") == source
            ]
            source_items.sort(
                key=lambda x: x.get("composite_score", 0), reverse=True
            )
            lines.append(f"### {source.title()} ({len(source_items)} items)")
            lines.append("")
            lines.append("| # | Title | Score | Comments | Author |")
            lines.append("|---|-------|-------|----------|--------|")
            for i, item in enumerate(source_items[:10], 1):
                title = item.get("title", "")[:50]
                score = item.get("composite_score", 0)
                comments = item.get("comments", 0)
                author = item.get("author", "")[:20]
                lines.append(
                    f"| {i} | {title} | {score} | {comments} | {author} |"
                )
            lines.append("")

        # Keyword Trends
        if self.trending:
            lines.append("## Trending Keywords")
            lines.append("")
            lines.append("| Keyword | Current | Historical Avg | Trend | Status |")
            lines.append("|---------|---------|----------------|-------|--------|")
            for t in self.trending[:15]:
                kw = t.get("keyword", "")
                cur = t.get("current_count", 0)
                hist = t.get("historical_avg", 0)
                ratio = t.get("trend_ratio", 0)
                status = t.get("status", "")
                ratio_str = f"{ratio:.1f}x" if ratio != float("inf") else "NEW"
                lines.append(
                    f"| {kw} | {cur} | {hist} | {ratio_str} | {status} |"
                )
            lines.append("")

        # Footer
        lines.append("---")
        lines.append("*Generated by [SocialPulse-CLI](https://github.com/socialpulse)*")

        return "\n".join(lines)

    # ===================================================================
    # JSON Report
    # ===================================================================

    def _generate_json(self) -> str:
        """Generate a structured JSON report.

        Returns:
            JSON formatted report string.
        """
        # Build source breakdown
        source_counts: Dict[str, int] = {}
        for item in self.items:
            src = item.get("source", "unknown")
            source_counts[src] = source_counts.get(src, 0) + 1

        report = {
            "generated_at": self.timestamp,
            "summary": {
                "total_items": len(self.items),
                "total_clusters": len(self.clusters),
                "source_counts": source_counts,
            },
            "clusters": [
                {
                    "id": c.get("id", ""),
                    "representative_title": c.get("representative_title", ""),
                    "composite_score": c.get("composite_score", 0),
                    "combined_score": c.get("combined_score", 0),
                    "sources": c.get("sources", []),
                    "item_count": len(c.get("items", [])),
                    "top_keywords": c.get("top_keywords", []),
                }
                for c in self.clusters[:20]
            ],
            "items": [
                {
                    "source": item.get("source", ""),
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "score": item.get("score", 0),
                    "comments": item.get("comments", 0),
                    "composite_score": item.get("composite_score", 0),
                    "author": item.get("author", ""),
                    "keywords": item.get("keywords", [])[:5],
                }
                for item in self.items[:50]
            ],
            "trending_keywords": self.trending[:20],
            "keyword_stats": self.keywords[:30],
        }

        return json.dumps(report, indent=2, ensure_ascii=False)

    # ===================================================================
    # HTML Report (dark-mode)
    # ===================================================================

    def _generate_html(self) -> str:
        """Generate a self-contained dark-mode HTML report.

        Returns:
            HTML report string with embedded CSS.
        """
        # Build source breakdown
        source_counts: Dict[str, int] = {}
        for item in self.items:
            src = item.get("source", "unknown")
            source_counts[src] = source_counts.get(src, 0) + 1

        html_parts: List[str] = []

        # CSS
        html_parts.append("""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SocialPulse Report</title>
<style>
  :root {
    --bg: #1a1a2e;
    --surface: #16213e;
    --border: #0f3460;
    --text: #e0e0e0;
    --text-dim: #888;
    --accent: #00d4ff;
    --green: #00e676;
    --yellow: #ffd740;
    --red: #ff5252;
  }
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, monospace;
    background: var(--bg);
    color: var(--text);
    padding: 2rem;
    line-height: 1.6;
  }
  h1 { color: var(--accent); margin-bottom: 0.5rem; font-size: 1.8rem; }
  h2 { color: var(--accent); margin: 2rem 0 1rem; font-size: 1.3rem;
       border-bottom: 1px solid var(--border); padding-bottom: 0.3rem; }
  h3 { color: var(--green); margin: 1.5rem 0 0.5rem; font-size: 1.1rem; }
  .timestamp { color: var(--text-dim); margin-bottom: 2rem; }
  .summary { display: flex; gap: 1.5rem; flex-wrap: wrap; margin-bottom: 1rem; }
  .stat-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 1rem 1.5rem;
    min-width: 120px;
  }
  .stat-card .label { color: var(--text-dim); font-size: 0.85rem; }
  .stat-card .value { color: var(--accent); font-size: 1.5rem; font-weight: bold; }
  table { width: 100%; border-collapse: collapse; margin: 1rem 0; }
  th { color: var(--accent); text-align: left; padding: 0.5rem;
       border-bottom: 1px solid var(--border); font-size: 0.85rem; }
  td { padding: 0.5rem; border-bottom: 1px solid var(--surface); font-size: 0.9rem; }
  tr:hover { background: var(--surface); }
  .score { color: var(--green); font-weight: bold; }
  .keyword { color: var(--yellow); }
  .source-tag {
    display: inline-block;
    background: var(--border);
    color: var(--text);
    padding: 0.1rem 0.5rem;
    border-radius: 4px;
    font-size: 0.8rem;
  }
  .trend-up { color: var(--green); }
  .trend-new { color: var(--yellow); }
  a { color: var(--accent); text-decoration: none; }
  a:hover { text-decoration: underline; }
  .footer { margin-top: 3rem; color: var(--text-dim); font-size: 0.8rem;
            border-top: 1px solid var(--border); padding-top: 1rem; }
</style>
</head>
<body>
""")

        # Header
        html_parts.append(f"<h1>SocialPulse Report</h1>")
        html_parts.append(f"<p class='timestamp'>{self.timestamp}</p>")

        # Summary cards
        html_parts.append("<h2>Summary</h2>")
        html_parts.append('<div class="summary">')
        html_parts.append(
            f'<div class="stat-card"><div class="label">Total Items</div>'
            f'<div class="value">{len(self.items)}</div></div>'
        )
        html_parts.append(
            f'<div class="stat-card"><div class="label">Clusters</div>'
            f'<div class="value">{len(self.clusters)}</div></div>'
        )
        for src, cnt in sorted(source_counts.items()):
            html_parts.append(
                f'<div class="stat-card"><div class="label">{src.title()}</div>'
                f'<div class="value">{cnt}</div></div>'
            )
        html_parts.append("</div>")

        # Top Clusters
        html_parts.append("<h2>Top Clusters</h2>")
        html_parts.append("<table><tr><th>#</th><th>Topic</th><th>Score</th>"
                          "<th>Sources</th><th>Items</th><th>Keywords</th></tr>")
        for i, cluster in enumerate(self.clusters[:15], 1):
            title = _html_escape(cluster.get("representative_title", "")[:60])
            score = cluster.get("composite_score", 0)
            sources = " ".join(
                f'<span class="source-tag">{s}</span>'
                for s in cluster.get("sources", [])
            )
            n_items = len(cluster.get("items", []))
            kws = ", ".join(
                f'<span class="keyword">{_html_escape(k)}</span>'
                for k in cluster.get("top_keywords", [])[:5]
            )
            html_parts.append(
                f"<tr><td>{i}</td><td>{title}</td><td class='score'>{score}</td>"
                f"<td>{sources}</td><td>{n_items}</td><td>{kws}</td></tr>"
            )
        html_parts.append("</table>")

        # Top Items per Source
        html_parts.append("<h2>Top Items by Source</h2>")
        for source in sorted(source_counts.keys()):
            source_items = sorted(
                [item for item in self.items if item.get("source") == source],
                key=lambda x: x.get("composite_score", 0),
                reverse=True,
            )
            html_parts.append(f"<h3>{source.title()} ({len(source_items)} items)</h3>")
            html_parts.append(
                "<table><tr><th>#</th><th>Title</th><th>Score</th>"
                "<th>Comments</th><th>Author</th></tr>"
            )
            for i, item in enumerate(source_items[:10], 1):
                title = _html_escape(item.get("title", "")[:50])
                url = item.get("url", "")
                score = item.get("composite_score", 0)
                comments = item.get("comments", 0)
                author = _html_escape(item.get("author", "")[:20])
                if url:
                    title_html = f'<a href="{_html_escape(url)}">{title}</a>'
                else:
                    title_html = title
                html_parts.append(
                    f"<tr><td>{i}</td><td>{title_html}</td>"
                    f"<td class='score'>{score}</td><td>{comments}</td>"
                    f"<td>{author}</td></tr>"
                )
            html_parts.append("</table>")

        # Trending Keywords
        if self.trending:
            html_parts.append("<h2>Trending Keywords</h2>")
            html_parts.append(
                "<table><tr><th>Keyword</th><th>Current</th>"
                "<th>Historical Avg</th><th>Trend</th><th>Status</th></tr>"
            )
            for t in self.trending[:15]:
                kw = _html_escape(t.get("keyword", ""))
                cur = t.get("current_count", 0)
                hist = t.get("historical_avg", 0)
                ratio = t.get("trend_ratio", 0)
                status = t.get("status", "")
                ratio_str = f"{ratio:.1f}x" if ratio != float("inf") else "NEW"
                cls = "trend-up" if status == "rising" else "trend-new"
                html_parts.append(
                    f"<tr><td class='keyword'>{kw}</td><td>{cur}</td>"
                    f"<td>{hist}</td><td class='{cls}'>{ratio_str}</td>"
                    f"<td>{status}</td></tr>"
                )
            html_parts.append("</table>")

        # Footer
        html_parts.append(
            '<div class="footer">Generated by SocialPulse-CLI</div>'
        )
        html_parts.append("</body></html>")

        return "\n".join(html_parts)

    # ===================================================================
    # CSV Report
    # ===================================================================

    def _generate_csv(self) -> str:
        """Generate a CSV report with top items.

        Returns:
            CSV formatted report string.
        """
        output = io.StringIO()
        writer = csv.writer(output)

        # Header
        writer.writerow([
            "source", "title", "url", "score", "comments",
            "composite_score", "author", "keywords", "created_at",
        ])

        # Items
        for item in self.items:
            keywords = ", ".join(item.get("keywords", [])[:5])
            writer.writerow([
                item.get("source", ""),
                item.get("title", ""),
                item.get("url", ""),
                item.get("score", 0),
                item.get("comments", 0),
                item.get("composite_score", 0),
                item.get("author", ""),
                keywords,
                item.get("created_at", ""),
            ])

        return output.getvalue()


# ===================================================================
# Helper
# ===================================================================

def _html_escape(text: str) -> str:
    """Escape HTML special characters.

    Args:
        text: Raw text string.

    Returns:
        HTML-safe string.
    """
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
