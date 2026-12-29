"""Free web search (DuckDuckGo-family scraper, no API key). Best effort: returns [] if unavailable."""
import re
import time
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from urllib.parse import urlparse

BACKENDS = ["yahoo", "google", "auto", "bing"]   # the default backend is flaky; these were the reliable ones


def _terms(text: str) -> set[str]:
    return {w for w in re.findall(r"\w+", text.lower()) if len(w) > 3}


def _rank(results: list[dict], query: str) -> list[dict]:
    """Put results that really mention the searched name first (similar-named places/people are common)."""
    q = _terms(query)
    if not q:
        return results
    def score(r):
        hay = _terms(r["title"] + " " + r["snippet"] + " " + r["url"])
        return len(q & hay) / len(q)
    return sorted(results, key=score, reverse=True)           # stable: keeps the engine's order for ties


def _wikipedia(query: str, k: int) -> list[dict]:
    """Last resort: Wikipedia's own search (free, no key) in English and Bangla."""
    import json
    import urllib.parse
    import urllib.request
    out = []
    for lang in ("en", "bn"):
        try:
            url = (f"https://{lang}.wikipedia.org/w/api.php?action=query&list=search&format=json&srlimit={k}&srsearch="
                   + urllib.parse.quote(query))
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "SmartChat/1.0"}), timeout=6) as r:
                rows = json.load(r)["query"]["search"]
            for row in rows:
                text = re.sub(r"<[^>]+>", "", row.get("snippet", ""))
                out.append({"title": row["title"], "snippet": text[:400],
                            "url": f"https://{lang}.wikipedia.org/wiki/" + urllib.parse.quote(row["title"].replace(" ", "_"))})
        except Exception:
            continue
    return out[:k]


def web_search(query: str, k: int = 5, budget: float = 20.0, extra_queries: tuple[str, ...] = ()) -> list[dict]:
    """Return up to k results: [{'title', 'url', 'snippet'}], best match first. Never raises.
    Tries several free engines (and a second wording) before giving up."""
    query = " ".join(query.split())[:250]
    if not query:
        return []
    try:
        from ddgs import DDGS
    except ImportError:
        return []
    deadline = time.time() + budget
    seen, out = set(), []
    for q in (query, *[" ".join(e.split())[:250] for e in extra_queries if e.strip()]):
        for attempt in range(2):
            for backend in BACKENDS:
                if time.time() > deadline:
                    break
                try:
                    rows = DDGS(timeout=6).text(q, max_results=k, backend=backend)
                except Exception:
                    continue
                for r in rows or []:
                    url = r.get("href", "")
                    if url and url not in seen:
                        seen.add(url)
                        out.append({"title": r.get("title", "")[:120], "url": url, "snippet": r.get("body", "")[:400]})
                if out:
                    break
            if out or time.time() > deadline:
                break
            time.sleep(1.0)                                   # engines sometimes refuse a burst: wait and retry once
        if len(out) >= k:
            break
    if not out:
        out = _wikipedia(query, k)
    return _rank(out, query)[:k]


def _relevant(text: str, query: str, need: float = 0.6) -> bool:
    q = _terms(query) - {"location", "located", "address", "where", "price", "fees", "contact", "website", "about"}
    return bool(q) and len(q & _terms(text)) / len(q) >= need


_NO_HOTLINK = ("fbcdn.net", "cdninstagram.com", "fbsbx.com", "licdn.com", "twimg.com")   # these refuse to show in other pages


def _hotlinkable(url: str) -> bool:
    return not any(h in url for h in _NO_HOTLINK)


def pictures(results: list[dict], query: str, n: int = 3) -> list[dict]:
    """Pictures for an answer: first the main photo of the matching result pages, then image-search hits whose
    title or page really mention the thing searched (irrelevant pictures are worse than none)."""
    out, seen = [], set()
    for r in results:
        if r.get("image") and _hotlinkable(r["image"]) and _relevant(r["title"] + " " + r["snippet"] + " " + r["url"], query, 0.5) and r["image"] not in seen:
            seen.add(r["image"])
            out.append({"thumb": r["image"], "url": r["url"], "title": r["title"]})
    for im in image_search(query, n=6):
        if len(out) >= n:
            break
        if im["thumb"] not in seen and _hotlinkable(im["thumb"]) and _relevant(im["title"] + " " + im["url"], query):
            seen.add(im["thumb"])
            out.append(im)
    return out[:n]


def image_search(query: str, n: int = 3, budget: float = 10.0) -> list[dict]:
    """Image-search hits: [{'thumb', 'url' (page), 'title'}]. Never raises."""
    try:
        from ddgs import DDGS
    except ImportError:
        return []
    deadline = time.time() + budget
    for backend in ("bing", "yahoo", "google", "auto"):
        if time.time() > deadline:
            break
        try:
            rows = DDGS(timeout=6).images(" ".join(query.split())[:200], max_results=n * 2, backend=backend)
        except Exception:
            continue
        out = [{"thumb": r.get("thumbnail") or r.get("image"), "url": r.get("url") or r.get("image"),
                "title": (r.get("title") or "")[:100]} for r in rows or [] if (r.get("thumbnail") or r.get("image"))]
        if out:
            return out[:n]
    return []


# ---------------------------------------------------------------- when to search (the "auto" mode)
_NO_SEARCH = re.compile(
    r"^\s*(?:hi|hello|hey|hii+|thanks?|thank you|ok(?:ay)?|good\s+(?:morning|afternoon|evening|night)|bye|who are you|"
    r"who made you|what can you do|how are you)\b[\s!.?]*$|"
    r"\b(?:write|fix|debug|refactor|translate|translation|convert|rewrite|rephrase|paraphrase|proofread|correct|summari[sz]e|explain this code|in english|to english)\b|```", re.I)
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
    if not q or has_pictures or len(q) < 6 or len(q) > 300 or _NO_SEARCH.search(q):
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


_OG = re.compile(r'<meta[^>]+(?:property|name)=["\'](?:og:image|twitter:image)["\'][^>]*content=["\']([^"\']+)["\']'
                 r'|<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\'](?:og:image|twitter:image)["\']', re.I)


def page_info(url: str, limit: int = 1800, timeout: float = 5.0) -> tuple[str, str]:
    """(plain text, main picture URL) of a page; ('', '') on any problem. Small download, best effort."""
    import urllib.request
    from urllib.parse import urljoin
    try:
        if urlparse(url).scheme not in ("http", "https"):
            return "", ""
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; SmartChat/1.0)",
                                                   "Accept": "text/html"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            if "html" not in (r.headers.get("Content-Type") or ""):
                return "", ""
            raw = r.read(400_000)
        page = raw.decode("utf-8", errors="ignore")
        p = _Text()
        p.feed(page)
        text = re.sub(r"\s+", " ", " ".join(p.parts))
        m = _OG.search(page)
        img = urljoin(url, (m.group(1) or m.group(2)).strip()) if m else ""
        return text[:limit], img if img.startswith("http") else ""
    except Exception:
        return "", ""


def page_text(url: str, limit: int = 1800, timeout: float = 5.0) -> str:
    return page_info(url, limit, timeout)[0]


def enrich(results: list[dict], pages: int = 2) -> list[dict]:
    """Add the text of the top pages (fetched in parallel) to the results as 'page'."""
    top = results[:pages]
    if not top:
        return results
    with ThreadPoolExecutor(max_workers=len(top)) as ex:
        for r, (text, img) in zip(top, ex.map(lambda r: page_info(r["url"]), top)):
            if text and len(text) > 200:
                r["page"] = text
            if img:
                r["image"] = img
    return results


def domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host
