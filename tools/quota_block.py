#!/usr/bin/env python3
"""Cloud rate limits that last longer than a minute (a free tier's tokens or requests per DAY) fail at once with a
plain message instead of being retried for minutes. Run once:  python3 tools/quota_block.py"""
import os

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "projects")
OLD = '''    m = re.search(r"try again in (?:(\\d+)m)?([\\d.]+)(ms|s)", detail or "")
    if m:
        wait = max(wait, int(m.group(1) or 0) * 60 + float(m.group(2)) / (1000 if m.group(3) == "ms" else 1))
    return min(max(wait, 1.0) + 0.5, 60.0)
'''
NEW = '''    m = re.search(r"try again in (?:(\\d+)h)?(?:(\\d+)m)?([\\d.]+)(ms|s)", detail or "")
    if m:
        wait = max(wait, int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60
                   + float(m.group(3)) / (1000 if m.group(4) == "ms" else 1))
    if wait > 60:  # a daily quota, not a per-minute one: retrying now would only hold the request for minutes
        return None
    return max(wait, 1.0) + 0.5


def quota_message(status, detail):
    """A cloud API's rate-limit reply, said plainly; other errors unchanged."""
    if status != 429 or backend() != "cloud":
        return detail
    m = re.search(r"try again in (?:(\\d+)h)?(?:(\\d+)m)?", detail or "")
    mins = (int(m.group(1) or 0) * 60 + int(m.group(2) or 0)) if m else 0
    when = f"in about {mins} minutes" if mins > 1 else "in a minute"
    return f"the cloud model's free quota is used up for now; try again {when}, or use the local model"
'''
OPEN_OLD = '''            if wait is None:
                e.detail = detail
                raise'''
OPEN_NEW = '''            if wait is None:
                e.detail = quota_message(e.code, detail)
                raise'''
for path, extra in [(f"{ROOT}/codebase-guide/codeguide", []), (f"{ROOT}/query-builder/qbuild", []),
                    (f"{ROOT}/commit-writer/git-ai-commit", []),
                    (f"{ROOT}/doc-chat/docchat", [('''            if r.status == 413 or ("context" in detail.lower()''',
                                                   '''            detail = quota_message(r.status, detail)
            if r.status == 413 or ("context" in detail.lower()''')])]:
    s = open(path).read()
    if "def quota_message" in s:
        print(path, "already patched"); continue
    for a, b in [(OLD, NEW), (OPEN_OLD, OPEN_NEW)] + extra:
        assert s.count(a) == 1, (path, a[:60])
        s = s.replace(a, b)
    open(path, "w").write(s)
    print(path, "patched")
