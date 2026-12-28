"""Free web search (DuckDuckGo-family scraper, no API key). Best effort: returns [] if unavailable."""
import re
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urlparse

BACKENDS = ["yahoo", "google", "auto", "bing"]   # the default backend is flaky; these were the reliable ones


def web_search(query: str, k: int = 5, budget: float = 16.0) -> list[dict]:
    """Return up to k results: [{'title', 'url', 'snippet'}]. Never raises."""
    query = " ".join(query.split())[:250]
    if not query:
        return []
    try:
        from ddgs import DDGS
    except ImportError:
        return []
    deadline = time.time() + budget
    for backend in BACKENDS:
        if time.time() > deadline:
            break
        try:
            rows = DDGS(timeout=6).text(query, max_results=k, backend=backend)
        except Exception:
            continue
        out = [{"title": r.get("title", "")[:120], "url": r.get("href", ""), "snippet": r.get("body", "")[:400]}
               for r in rows or [] if r.get("href")]
        if out:
            return out[:k]
    return []


# ---------------------------------------------------------------- when to search (the "auto" mode)
_NO_SEARCH = re.compile(
    r"^\s*(?:hi|hello|hey|hii+|thanks?|thank you|ok(?:ay)?|good\s+(?:morning|afternoon|evening|night)|bye|who are you|"
    r"who made you|what can you do|how are you)\b[\s!.?]*$|"
    r"\b(?:write|fix|debug|refactor|translate|rewrite|proofread|summari[sz]e|explain this code)\b|```", re.I)
_NEEDS_SEARCH = re.compile(
    r"\b(?:where|who|when|which|whose|latest|newest|recent|current|currently|today|tonight|tomorrow|yesterday|now|news|"
    r"price|cost|fees?|salary|weather|score|result|results|stock|rate|exchange|release[sd]?|version|update[sd]?|"
    r"address|location|located|phone|contact|website|admission|deadline|schedule|timing|opening hours|"
    r"how (?:much|many|old|tall|far|long)|population|capital|ceo|founder|president|prime minister|champion|winner|"
    r"20(?:2[3-9]|3\d)|review|reviews|vs|versus|compare|best|top|near me|nearby|ranking|rank)\b|"
    r"\b(?:what|who)(?:'s| is| are| was| were)\s+(?:the\s+)?[A-Z]|\?\s*$", re.I)


def needs_search(question: str, has_documents: bool = False, has_pictures: bool = False) -> bool:
    """Heuristic used by 'Auto': search for factual / current questions, not for chit-chat, coding or document work."""
    q = question.strip()
    if not q or has_pictures or len(q) < 6 or _NO_SEARCH.search(q):
        return False
    if has_documents and not re.search(r"\b(?:web|online|internet|google|search)\b", q, re.I):
        return False
    if re.search(r"\b(?:search|google|look\s*up|find (?:out|online)|on the (?:web|internet)|online)\b", q, re.I):
        return True
    return bool(_NEEDS_SEARCH.search(q))


# ---------------------------------------------------------------- reading the top pages
class _Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "aside"}

    def __init__(self):
        super().__init__()
        self.depth, self.parts = 0, []

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.depth += 1

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if not self.depth and data.strip():
            self.parts.append(data.strip())


def page_text(url: str, limit: int = 1800, timeout: float = 5.0) -> str:
    """Plain text of a page (best effort, small download, '' on any problem)."""
    import urllib.request
    try:
        if urlparse(url).scheme not in ("http", "https"):
            return ""
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; SmartChat/1.0)",
                                                   "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if "html" not in (r.headers.get("Content-Type") or ""):
                return ""
            raw = r.read(400_000)
        p = _Text()
        p.feed(raw.decode("utf-8", errors="ignore"))
        text = re.sub(r"\s+", " ", " ".join(p.parts))
        return text[:limit]
    except Exception:
        return ""


def enrich(results: list[dict], pages: int = 2) -> list[dict]:
    """Add the text of the top pages (fetched in parallel) to the results as 'page'."""
    top = results[:pages]
    if not top:
        return results
    with ThreadPoolExecutor(max_workers=len(top)) as ex:
        for r, text in zip(top, ex.map(lambda r: page_text(r["url"]), top)):
            if text and len(text) > 200:
                r["page"] = text
    return results


def domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host
