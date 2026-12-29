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


_CACHE: dict = {}
CACHE_SECONDS = 600


def _cached(key):
    hit = _CACHE.get(key)
    return hit[1] if hit and time.time() - hit[0] < CACHE_SECONDS else None


def _engine_rows(q: str, k: int, backend: str) -> list[dict]:
    from ddgs import DDGS
    try:
        rows = DDGS(timeout=4).text(q, max_results=k, backend=backend)
    except Exception:
        return []
    return [{"title": r.get("title", "")[:120], "url": r["href"], "snippet": r.get("body", "")[:400]}
            for r in rows or [] if r.get("href")]


def web_search(query: str, k: int = 5, budget: float = 8.0, extra_queries: tuple[str, ...] = ()) -> list[dict]:
    """Return up to k results: [{'title', 'url', 'snippet'}], best match first. Never raises.
    Asks several free engines at the same time and uses whoever answers first (a repeat question is instant)."""
    query = " ".join(query.split())[:250]
    if not query:
        return []
    key = ("web", query, k)
    if (hit := _cached(key)) is not None:
        return [dict(r) for r in hit]
    try:
        import ddgs  # noqa: F401
    except ImportError:
        return []
    from concurrent.futures import FIRST_COMPLETED, wait
    wordings = [query]
    for e in extra_queries:                                   # a second wording, unless it is the same question
        e = " ".join(e.split())[:250]
        if e and re.sub(r"\W+", " ", e.lower()).strip() != re.sub(r"\W+", " ", query.lower()).strip():
            wordings.append(e)
    ex = ThreadPoolExecutor(max_workers=len(BACKENDS) * len(wordings) * 2 + 1)
    wiki = ex.submit(_wikipedia, query, k)                      # fast and free: last resort
    pending: set = set()

    def launch(backends):
        pending.update(ex.submit(_engine_rows, q, k, b) for q in wordings for b in backends)
    launch(BACKENDS[:2])                                        # start gently: a burst of requests gets throttled
    start = time.time()
    deadline, out = start + budget, []
    stage, retried = 1, False
    try:
        while time.time() < deadline and not out:
            done, still = wait(pending, timeout=0.2, return_when=FIRST_COMPLETED) if pending else (set(), set())
            pending.difference_update(done)
            for f in done:
                out = f.result() or out
            if out:
                break
            if stage == 1 and (time.time() - start > 2.5 or not pending):
                launch(BACKENDS[2:]); stage = 2                 # first engines silent or empty: ask the others too
            elif stage == 2 and not pending and not retried:
                time.sleep(1.0); launch(BACKENDS); retried = True   # everybody said "nothing": one more try
            elif not pending:
                break
    finally:
        ex.shutdown(wait=False, cancel_futures=True)           # do not wait for the slower engines
    if not out:                                                # Wikipedia only if it really is about the question
        try:
            out = [r for r in wiki.result(timeout=5) if _relevant(r["title"] + " " + r["snippet"], query, 0.5)]
        except Exception:
            out = []
    out = _rank(out, query)[:k]
    if out:
        _CACHE[key] = (time.time(), [dict(r) for r in out])
    return out


def _relevant(text: str, query: str, need: float = 0.6) -> bool:
    q = _terms(query) - {"location", "located", "address", "where", "price", "fees", "contact", "website", "about"}
    return bool(q) and len(q & _terms(text)) / len(q) >= need


_NO_HOTLINK = ("fbcdn.net", "cdninstagram.com", "fbsbx.com", "licdn.com", "twimg.com")   # these refuse to show in other pages


_GENERIC_IMAGE = re.compile(r"logo|favicon|sprite|placeholder|default[-_.]|avatar|wordpress\.org|gravatar|blank|icon[-_.]|/emoji|badge", re.I)


def _hotlinkable(url: str) -> bool:
    """Not a host that blocks other pages, and not a site logo / default picture."""
    return not any(h in url for h in _NO_HOTLINK) and not _GENERIC_IMAGE.search(url)


def pictures(results: list[dict], query: str, n: int = 3, hits: list[dict] | None = None) -> list[dict]:
    """Pictures for an answer: first the main photo of the matching result pages, then image-search hits whose
    title or page really mention the thing searched (irrelevant pictures are worse than none)."""
    out, seen = [], set()
    for r in results:
        if r.get("image") and _hotlinkable(r["image"]) and _relevant(r["title"] + " " + r["snippet"] + " " + r["url"], query, 0.5) and r["image"] not in seen:
            seen.add(r["image"])
            out.append({"thumb": r["image"], "url": r["url"], "title": r["title"]})
    for im in (hits if hits is not None else image_search(query, n=6)):
        if len(out) >= n:
            break
        if im["thumb"] not in seen and _hotlinkable(im["thumb"]) and _relevant(im["title"] + " " + im["url"], query):
            seen.add(im["thumb"])
            out.append(im)
    return out[:n]


def image_search(query: str, n: int = 3, budget: float = 6.0) -> list[dict]:
    """Image-search hits: [{'thumb', 'url' (page), 'title'}]. Never raises."""
    key = ("img", " ".join(query.split())[:200], n)
    if (hit := _cached(key)) is not None:
        return [dict(r) for r in hit]
    out = _image_search(query, n, budget)
    if out:
        _CACHE[key] = (time.time(), [dict(r) for r in out])
    return out


def _image_search(query: str, n: int, budget: float) -> list[dict]:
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


def page_info(url: str, limit: int = 1800, timeout: float = 3.5) -> tuple[str, str]:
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


_UNREADABLE = ("facebook.com", "instagram.com", "twitter.com", "x.com", "tiktok.com", "youtube.com", "linkedin.com",
               "pinterest.com")                      # login walls / scripts: nothing useful to read


def enrich(results: list[dict], pages: int = 2, deadline: float = 3.0) -> list[dict]:
    """Add the text of the top readable pages (fetched in parallel, at most `deadline` seconds in total) as 'page'."""
    from concurrent.futures import wait
    top = [r for r in results if not any(h in domain(r["url"]) for h in _UNREADABLE)][:pages]
    if not top:
        return results
    ex = ThreadPoolExecutor(max_workers=len(top))
    futures = {ex.submit(page_info, r["url"]): r for r in top}
    done, _ = wait(futures, timeout=deadline)
    ex.shutdown(wait=False, cancel_futures=True)          # a slow site must not hold the answer back
    for f in done:
        text, img = f.result()
        r = futures[f]
        if text and len(text) > 200:
            r["page"] = text
        if img:
            r["image"] = img
    return results


def domain(url: str) -> str:
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host
