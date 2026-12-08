#!/usr/bin/env python3
"""Adds the model-backend switch (local llama.cpp server or a cloud OpenAI-compatible API) to the standalone tools.
Each tool is one self-contained file, so the same small block goes into each; this script inserts it once and
rewires the request sites. Run once from the repository root:  python3 tools/backend_block.py"""
import os, re

BLOCK = '''

# ── model backend: a local llama.cpp server (default) or a cloud OpenAI-compatible API ──────────────
# local: llama-server at LLM_HOST:LLM_PORT (URL above). cloud: LLM_CLOUD_URL (default: Groq's free API), key from
# LLM_CLOUD_KEY_FILE (or LLM_CLOUD_KEY), model LLM_CLOUD_MODEL. LLM_BACKEND sets the default ("local" or "cloud");
# use_backend() switches it for one request, so a web interface can offer both.
import contextlib as _ctxlib, contextvars as _ctxvars  # noqa: E402
CLOUD_URL = os.environ.get("LLM_CLOUD_URL", "https://api.groq.com/openai").rstrip("/")
CLOUD_MODEL = os.environ.get("LLM_CLOUD_MODEL", "openai/gpt-oss-120b")
_BACKEND = _ctxvars.ContextVar("llm_backend", default=os.environ.get("LLM_BACKEND", "local"))


def backend():
    return _BACKEND.get()


@_ctxlib.contextmanager
def use_backend(name):
    if name not in ("local", "cloud"):
        raise ValueError(f"unknown backend {name!r} (local or cloud)")
    token = _BACKEND.set(name)
    try:
        yield
    finally:
        _BACKEND.reset(token)


def cloud_key():
    path = os.environ.get("LLM_CLOUD_KEY_FILE")
    if path:
        with open(os.path.expanduser(path)) as f:
            return f.read().strip()
    return os.environ.get("LLM_CLOUD_KEY", "")


def llm_url():
    return CLOUD_URL if backend() == "cloud" else URL


def llm_headers():
    h = {"Content-Type": "application/json", "User-Agent": "llm-tools/1.0 (+https://github.com/humorouswarrior)"}
    if backend() == "cloud":
        h["Authorization"] = f"Bearer {cloud_key()}"
    return h


def llm_body(body):
    """The request for the current backend: the cloud gets its own model and none of llama.cpp's own fields."""
    if backend() != "cloud":
        return body
    body = {k: v for k, v in body.items() if k != "chat_template_kwargs"}
    body["model"] = CLOUD_MODEL
    body["max_tokens"] = max(body.get("max_tokens") or 0, 1024)  # reasoning tokens count against the limit
    if "gpt-oss" in CLOUD_MODEL:
        body["reasoning_effort"] = "low"
    return body
'''

URL_LINE = "URL = f\"http://{os.environ.get('LLM_HOST', '127.0.0.1')}:{os.environ.get('LLM_PORT', '8080')}\"\n"
CLOUD_PICK = '''    if backend() == "cloud":
        return CLOUD_MODEL
'''


def patch(path, extra):
    s = open(path).read()
    if "def use_backend" in s:
        print(path, "already patched")
        return
    assert s.count(URL_LINE) == 1, path
    s = s.replace(URL_LINE, URL_LINE + BLOCK, 1)
    # model choice: the cloud has one model
    s = s.replace("def pick_model(requested):\n", "def pick_model(requested):\n" + CLOUD_PICK, 1)
    for a, b in extra:
        assert s.count(a) == 1, (path, a[:70])
        s = s.replace(a, b)
    open(path, "w").write(s)
    print(path, "patched")


ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "projects")
patch(f"{ROOT}/codebase-guide/codeguide", [(
    'req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})',
    'req = urllib.request.Request(llm_url() + "/v1/chat/completions", json.dumps(llm_body(body)).encode(), llm_headers())')])
patch(f"{ROOT}/query-builder/qbuild", [(
    '''    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})''',
    '''    req = urllib.request.Request(llm_url() + "/v1/chat/completions", json.dumps(llm_body(body)).encode(), llm_headers())''')])
patch(f"{ROOT}/commit-writer/git-ai-commit", [(
    '''    r = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(req).encode(),
                               {"Content-Type": "application/json"})''',
    '''    r = urllib.request.Request(llm_url() + "/v1/chat/completions", json.dumps(llm_body(req)).encode(), llm_headers())''')])
patch(f"{ROOT}/doc-chat/docchat", [
    ('''    u = urllib.parse.urlparse(URL)
    conn = http.client.HTTPConnection(u.hostname, u.port or 80, timeout=900)
    body = {**body, "stream": bool(on_text)}
    try:
        conn.request("POST", "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})''',
     '''    u = urllib.parse.urlparse(llm_url())
    secure = u.scheme == "https"
    conn = (http.client.HTTPSConnection if secure else http.client.HTTPConnection)(u.hostname, u.port or (443 if secure else 80),
                                                                                 timeout=900)
    body = llm_body({**body, "stream": bool(on_text)})
    try:
        conn.request("POST", u.path.rstrip("/") + "/v1/chat/completions", json.dumps(body).encode(), llm_headers())'''),
    ('''        if self.big:
            return None
        t0 = time.time()''',
     '''        if self.big or backend() == "cloud":  # reading ahead fills a local server's cache; a cloud API has none to fill
            return None
        t0 = time.time()''')])
