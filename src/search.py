"""Search recent news with the GDELT Context 2.0 API.

Context 2.0 matches whole sentences rather than whole articles and returns the
matching sentence, which is exactly the part we want to show. It needs no API key.
It only covers the last 72 hours, so the results have to be archived by us.

https://blog.gdeltproject.org/announcing-the-gdelt-context-2-0-api/
"""

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

API_URL = "https://api.gdeltproject.org/api/v2/context/context"
USER_AGENT = "Mozilla/5.0 (compatible; news-fetch/1.0)"

# Deliberately a bit too broad. filters.py decides what is really a comparison.
QUERIES = [
    'near10:"like chess"',
    '("chess match" OR "chess game")',
    '"game of chess"',
    "chess (checkers OR draughts OR drafts OR tiddlywinks)",
    '("3d chess" OR "4d chess" OR "5d chess" OR "dimensional chess")',
]

SECONDS_BETWEEN_REQUESTS = 6  # GDELT asks for at most one request every 5 seconds.
TIMEOUT_SECONDS = 60
ATTEMPTS = 3


class SearchError(Exception):
    """A query failed and trying it again will not help."""


class TemporaryError(Exception):
    """A query failed but may work on another attempt."""


_lock = threading.Lock()
_next_request_at = 0.0


def _wait_for_turn():
    """Space out the start of requests, across threads."""
    global _next_request_at
    with _lock:
        time.sleep(max(0.0, _next_request_at - time.monotonic()))
        _next_request_at = time.monotonic() + SECONDS_BETWEEN_REQUESTS


def parse_response(body):
    """Return the list of articles in an API response.

    GDELT reports errors as plain text with status 200, so anything that is not
    JSON is an error message.
    """
    try:
        # strict=False because article text can contain raw control characters.
        return json.loads(body, strict=False).get("articles", [])
    except ValueError:
        message = " ".join(body.split())[:200]
        if "limit requests" in message.lower():
            raise TemporaryError(message) from None
        raise SearchError(message or "empty response") from None


def _request(query):
    params = {
        "query": query,
        "mode": "artlist",
        "format": "json",
        "maxrecords": "200",
        "timespan": "72h",
        "searchlang": "english",
    }
    request = urllib.request.Request(
        f"{API_URL}?{urllib.parse.urlencode(params)}",
        headers={"User-Agent": USER_AGENT},
    )
    _wait_for_turn()
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        if error.code == 429 or error.code >= 500:
            raise TemporaryError(f"HTTP {error.code}") from error
        raise SearchError(f"HTTP {error.code}") from error
    except OSError as error:  # Includes timeouts, DNS failures and dropped connections.
        raise TemporaryError(str(error)) from error
    return parse_response(body)


def search(query):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return _request(query)
        except TemporaryError as error:
            if attempt == ATTEMPTS:
                raise SearchError(f"gave up after {ATTEMPTS} attempts: {error}") from error
            time.sleep(10 * attempt)


def search_all(queries=QUERIES):
    """Run every query. Returns (articles, errors); one bad query does not stop the rest."""
    articles, errors = [], []
    with ThreadPoolExecutor(max_workers=len(queries)) as pool:
        for query, future in [(query, pool.submit(search, query)) for query in queries]:
            try:
                found = future.result()
            except SearchError as error:
                errors.append(f"{query}: {error}")
            else:
                print(f"{len(found):4} results for {query}")
                articles.extend(found)
    return articles, errors
