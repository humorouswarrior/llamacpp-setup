#!/usr/bin/env python3
"""Screenshot a page with headless Brave/Chromium (no Node, no Playwright): for checking sites and READMEs.

  python3 tools/shot.py URL OUT.png [WIDTH HEIGHT] [--full] [--dark]     (WAIT=seconds before the shot, default 1)
"""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "projects", "doc-chat", "tests"))
import test_ui as T  # noqa: E402  (its CDP client and browser discovery)

a = [x for x in sys.argv[1:] if not x.startswith("--")]
url, out = a[0], a[1]
W, H = (int(a[2]), int(a[3])) if len(a) > 3 else (1400, 880)
prof = tempfile.mkdtemp()
proc = subprocess.Popen([T.BROWSER, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                         f"--user-data-dir={prof}", "--remote-debugging-port=0", f"--window-size={W},{H}", "about:blank"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    pf = os.path.join(prof, "DevToolsActivePort")
    while not (os.path.exists(pf) and open(pf).read().strip()):
        time.sleep(0.1)
    port = open(pf).read().split()[0]
    time.sleep(0.5)
    targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
    b = T.CDP(next(x for x in targets if x["type"] == "page")["webSocketDebuggerUrl"])
    for d in ("Page", "Runtime"):
        b.send(f"{d}.enable")
    b.send("Emulation.setDeviceMetricsOverride", width=W, height=H, deviceScaleFactor=1, mobile=W < 700)
    if "--dark" in sys.argv:
        b.send("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark"}])
    b.send("Page.navigate", url=url)
    b.wait("document.readyState === 'complete'", 30)
    time.sleep(float(os.environ.get("WAIT", "1")))
    if "--full" in sys.argv:
        h = b.js("document.documentElement.scrollHeight")
        b.send("Emulation.setDeviceMetricsOverride", width=W, height=h, deviceScaleFactor=1, mobile=W < 700)
        time.sleep(2.5)
    with open(out, "wb") as f:
        f.write(base64.b64decode(b.send("Page.captureScreenshot", format="png")["data"]))
    print("ok", out, "errors:", b.errors()[:3])
finally:
    proc.terminate()
