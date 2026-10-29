#!/usr/bin/env python3
"""Smoke-test whatever model `llm serve` is running: speed, coding, tool calling, vision.

Usage: llm test [image.png]        (script: tests/llm-test.py)
       LLM_MODEL=fast llm test     # pick the model when serving all presets (`llm serve`)
"""
import base64, json, os, subprocess, sys, time, urllib.request

URL = f"http://{os.environ.get('LLM_HOST', '127.0.0.1')}:{os.environ.get('LLM_PORT', '8080')}"
DEFAULT_IMAGE = "/usr/share/backgrounds/cosmic/COSMIC-logo-Dark.png"  # has the word "COSMIC" to read
IMAGE = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_IMAGE


def post(path, body):
    req = urllib.request.Request(URL + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        return json.load(r)


def chat(messages, **kw):
    t = time.time()
    d = post("/v1/chat/completions", {"model": MODEL, "messages": messages, "max_tokens": 4096, **kw})
    m, tm = d["choices"][0]["message"], d.get("timings", {})
    speed = (f"prompt {tm.get('prompt_n', 0)} tok @ {tm.get('prompt_per_second', 0):.0f} t/s, "
             f"gen {tm.get('predicted_n', 0)} tok @ {tm.get('predicted_per_second', 0):.1f} t/s, "
             f"{time.time() - t:.1f}s total")
    return m, speed


def show(title, ok, detail, speed=""):
    print(f"\n[{'PASS' if ok else 'FAIL'}] {title}" + (f"   ({speed})" if speed else ""))
    for line in detail.strip().splitlines()[:15]:
        print("   " + line)


try:
    models = json.load(urllib.request.urlopen(URL + "/models", timeout=5))["data"]
except OSError:
    sys.exit(f"llm test: no llama-server at {URL} — start one with: llm serve <preset>")
# Router mode (`llm serve`) lists every preset with a status: test LLM_MODEL, else whichever is loaded.
loaded = [m["id"] for m in models if m.get("status", {}).get("value", "loaded") == "loaded"]
MODEL = os.environ.get("LLM_MODEL") or (loaded[0] if loaded else "coder")
post("/v1/chat/completions", {"model": MODEL, "messages": [{"role": "user", "content": "hi"}], "max_tokens": 1})
props = json.load(urllib.request.urlopen(f"{URL}/props?model={MODEL}", timeout=30))

print(f"Model: {MODEL}  ({os.path.basename(props.get('model_path', ''))})")
print(f"Context: {props['default_generation_settings']['n_ctx']} tokens")

# 1. Coding: answer must contain a working function
m, speed = chat([{"role": "user", "content":
                  "Write a Python function is_prime(n) -> bool. Reply with only the code in one ```python block."}])
code = (m.get("content") or "").split("```python")[-1].split("```")[0]
check = code + "\nprint([n for n in range(30) if is_prime(n)])"
try:
    out = subprocess.run([sys.executable, "-I", "-c", check], capture_output=True, text=True, timeout=10)
    ok = out.stdout.strip() == "[2, 3, 5, 7, 11, 13, 17, 19, 23, 29]"
    if not ok:
        code += f"\n-> {(out.stdout + out.stderr).strip()[-300:]}"
except subprocess.TimeoutExpired:
    ok, code = False, code + "\n-> timed out"
show("coding: is_prime() runs and is correct", ok, code, speed)
if m.get("reasoning_content"):
    print(f"   (model thought for {len(m['reasoning_content'])} chars first)")

# 2. Tool calling: what Claude Code and agents rely on
tools = [{"type": "function", "function": {
    "name": "get_weather", "description": "Get current weather for a city",
    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}}]
m, speed = chat([{"role": "user", "content": "What's the weather in Mumbai right now?"}], tools=tools)
calls = m.get("tool_calls") or []
ok = bool(calls) and calls[0]["function"]["name"] == "get_weather" and \
    "mumbai" in calls[0]["function"]["arguments"].lower()
show("tool calling: emits get_weather(city=Mumbai)", ok,
     json.dumps([c["function"] for c in calls]) if calls else (m.get("content") or "no tool call"), speed)

# 3. Vision (only for presets with an mmproj)
if props.get("modalities", {}).get("vision"):
    img = base64.b64encode(open(IMAGE, "rb").read()).decode()
    m, speed = chat([{"role": "user", "content": [
        {"type": "text", "text": "What is shown in this image? One sentence."},
        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img}"}}]}])
    answer = m.get("content") or ""
    ok = "cosmic" in answer.lower() if IMAGE == DEFAULT_IMAGE else bool(answer.strip())
    show(f"vision: describes {os.path.basename(IMAGE)}", ok, answer, speed)
else:
    print("\n[SKIP] vision: this preset has no image support")
