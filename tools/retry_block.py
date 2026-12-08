#!/usr/bin/env python3
"""Adds rate-limit handling to the cloud backend of each standalone tool: on HTTP 429 (a free tier's requests or
tokens per minute) the request waits as long as the API asks, then retries. Run once:  python3 tools/retry_block.py"""
import os

HELPER = '''

def rate_limit_wait(status, headers, detail, attempt):
    """Seconds to wait before retrying a cloud request that got HTTP 429, or None to give up. Uses Retry-After or
    the "try again in 1.5s" hint in the message; waits at most a minute, four times per request."""
    if status != 429 or backend() != "cloud" or attempt >= 4:
        return None
    try:
        wait = float(headers.get("retry-after") or 0)
    except ValueError:
        wait = 0
    m = re.search(r"try again in (?:(\\d+)m)?([\\d.]+)(ms|s)", detail or "")
    if m:
        wait = max(wait, int(m.group(1) or 0) * 60 + float(m.group(2)) / (1000 if m.group(3) == "ms" else 1))
    return min(max(wait, 1.0) + 0.5, 60.0)


def llm_open(req, timeout):
    """urlopen for a model request, retrying a cloud API's rate limit (HTTP 429) after the wait it asks for."""
    import time as _time
    for attempt in range(5):
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            detail = e.read().decode(errors="replace")
            wait = rate_limit_wait(e.code, e.headers, detail, attempt)
            if wait is None:
                e.detail = detail
                raise
            _time.sleep(wait)
'''

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "projects")
ANCHOR = '''        body["reasoning_effort"] = "low"
    return body
'''


def patch(path, edits, need=("re", "time", "urllib.request", "urllib.error")):
    s = open(path).read()
    if "def rate_limit_wait" in s:
        print(path, "already patched")
        return
    assert s.count(ANCHOR) == 1, path
    s = s.replace(ANCHOR, ANCHOR + HELPER, 1)
    for a, b in edits:
        assert s.count(a) == 1, (path, a[:80])
        s = s.replace(a, b)
    open(path, "w").write(s)
    print(path, "patched")


# the HTTPError handlers below read e.read(): after llm_open the body was already read into e.detail
patch(f"{ROOT}/codebase-guide/codeguide", [
    ("        with urllib.request.urlopen(req, timeout=1200) as r:\n            reply = json.load(r)\n    except urllib.error.HTTPError as e:\n        detail = e.read().decode(errors=\"replace\")",
     "        with llm_open(req, 1200) as r:\n            reply = json.load(r)\n    except urllib.error.HTTPError as e:\n        detail = getattr(e, \"detail\", \"\")")])
patch(f"{ROOT}/query-builder/qbuild", [("        with urllib.request.urlopen(req, timeout=300) as r:", "        with llm_open(req, 300) as r:"),
    ("server error {e.code}: {e.read().decode(errors='replace')[:200]}", "server error {e.code}: {getattr(e, 'detail', '')[:200]}")])
patch(f"{ROOT}/commit-writer/git-ai-commit", [("        with urllib.request.urlopen(r, timeout=300) as resp:", "        with llm_open(r, 300) as resp:"),
    ("server error {e.code}: {e.read().decode(errors='replace')[:200]}", "server error {e.code}: {getattr(e, 'detail', '')[:200]}")])
patch(f"{ROOT}/doc-chat/docchat", [
    ('''def _post(body, handle=None, on_text=None):
    """POST a chat completion; returns the reply text. Streams when on_text is given (called with the text so far)."""
    u = urllib.parse.urlparse(llm_url())''', '''def _post(body, handle=None, on_text=None, attempt=0):
    """POST a chat completion; returns the reply text. Streams when on_text is given (called with the text so far)."""
    u = urllib.parse.urlparse(llm_url())'''),
    ('''        if r.status != 200:
            detail = r.read().decode(errors="replace")
            if r.status == 413''', '''        if r.status != 200:
            detail = r.read().decode(errors="replace")
            wait = rate_limit_wait(r.status, {k.lower(): v for k, v in r.getheaders()}, detail, attempt)
            if wait is not None:  # a cloud API's rate limit: wait as asked, then try again
                conn.close()
                time.sleep(wait)
                return _post(body, handle, on_text, attempt + 1)
            if r.status == 413''')])
