"""Verified, server-side Deep Research context built on Veyro's search provider."""

from __future__ import annotations

from urllib.parse import urlsplit, urlunsplit

from services.internet import internet_search

RESEARCH_MAX_SOURCES = 5


class DeepResearchUnavailableError(RuntimeError):
    """A safe failure when no external research source can be retrieved."""

    user_message = (
        "Deep Research needs the configured web search provider. "
        "Please try again after web search is available."
    )


def normalise_search_sources(search, source_type="web_search"):
    """Return bounded display-safe sources from a provider result."""
    sources = []
    seen_urls = set()
    for item in (search or {}).get("results", []):
        if not isinstance(item, dict):
            continue
        try:
            parsed = urlsplit(str(item.get("url") or "").strip())
        except ValueError:
            continue
        if (
            parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            continue
        try:
            port = parsed.port
        except ValueError:
            continue
        host = parsed.hostname.lower()
        if ":" in host:
            host = f"[{host}]"
        if port is not None and port != {"http": 80, "https": 443}[parsed.scheme.lower()]:
            host = f"{host}:{port}"
        url = urlunsplit((parsed.scheme.lower(), host, parsed.path or "/", parsed.query, ""))
        if url in seen_urls:
            continue
        seen_urls.add(url)
        sources.append({
            "title": str(item.get("title") or parsed.hostname).strip()[:240] or parsed.hostname,
            "url": url[:2048],
            "domain": parsed.hostname.lower()[:253],
            "snippet": str(item.get("content") or "").strip()[:600],
            "source_type": source_type,
        })
    return sources


def build_deep_research_context(prompt, query):
    """Force a multi-source search and return only retrievable source evidence."""
    search = internet_search(query, search_depth="advanced", max_results=RESEARCH_MAX_SOURCES)
    if not isinstance(search, dict) or "error" in search:
        raise DeepResearchUnavailableError()
    sources = normalise_search_sources(search, source_type="deep_research")
    if len(sources) < 2:
        raise DeepResearchUnavailableError()
    context = "\n\n".join(
        f"Verified source {index}: {source['title']}\n{source['snippet']}"
        for index, source in enumerate(sources, start=1)
    )
    return f"{prompt}\n\nVerified web research:\n{context}", sources


def append_verified_source_links(reply, sources):
    """Attach only actual retrieved links; model output never supplies citations."""
    links = "\n".join(
        f"- [{source['title']}]({source['url']})"
        for source in sources
    )
    return f"{str(reply or '').rstrip()}\n\n### Verified sources\n{links}".strip()
