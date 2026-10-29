#!/usr/bin/env python3
"""Benchmark one llama-server configuration on a spare port (8090): load time, VRAM, RAM/swap,
long-prompt reading speed, code-writing speed and MTP draft acceptance.

Free the GPU first (e.g. `curl -X POST 127.0.0.1:8080/models/unload -d '{"model":"coder"}'`).

usage: llm bench <label> <model.gguf> [llama-server args...]
  e.g. llm bench mtp ~/models/coder/Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf -c 65536 -ctk q8_0 -ctv q8_0 \
           --load-mode none --spec-type draft-mtp
"""
import glob, json, os, subprocess, sys, time, urllib.request

if len(sys.argv) < 3:
    sys.exit(__doc__)
label, model, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
PORT = 8090
URL = f"http://127.0.0.1:{PORT}"
LOG = os.path.expanduser(f"~/.cache/llm/bench-{label}.log")
LLAMA = os.path.expanduser("~/llama.cpp")


def vram_mb():
    return int(open(glob.glob("/sys/class/drm/card*/device/mem_info_vram_used")[0]).read()) // 2**20


def meminfo():
    m = {l.split(":")[0]: int(l.split()[1]) // 1024 for l in open("/proc/meminfo")}
    return m["MemAvailable"], m["SwapTotal"] - m["SwapFree"]


def chat(content, max_tokens):
    body = {"messages": [{"role": "user", "content": content}], "max_tokens": max_tokens,
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(URL + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=1800) as r:
        return json.load(r)["timings"]


if vram_mb() > 4000:
    print(f"warning: {vram_mb()} MiB VRAM already in use — unload the router's model first", file=sys.stderr)

os.makedirs(os.path.dirname(LOG), exist_ok=True)
avail0, swap0 = meminfo()
t0 = time.time()
proc = subprocess.Popen([f"{LLAMA}/build/bin/llama-server", "-m", model, "--port", str(PORT), "--host", "127.0.0.1",
                         "--jinja", "-fa", "on", "-np", "1", *extra], stdout=open(LOG, "w"), stderr=subprocess.STDOUT)
try:
    while True:
        try:
            urllib.request.urlopen(URL + "/health", timeout=2)
            break
        except Exception:
            if proc.poll() is not None:
                sys.exit(f"{label}: server exited — see {LOG}")
            time.sleep(0.5)
    load_s = time.time() - t0

    chat("hi", 4)  # warm-up
    source = open(f"{LLAMA}/tools/server/server.cpp").read()[:60000]  # ~7k-token reading test
    pp = chat("Summarise this file in one sentence:\n" + source, 32)
    chat("reset", 4)  # replace the cached prompt so the writing test starts clean
    task = "Write a Python LRU cache class with type hints, docstrings, and 5 pytest unit tests."
    tg = [chat(task, 700) for _ in range(2)][-1]

    avail1, swap1 = meminfo()
    print(json.dumps({
        "label": label, "load_s": round(load_s, 1), "vram_mb": vram_mb(),
        "ram_held_mb": avail0 - avail1, "swap_delta_mb": swap1 - swap0,
        "read_tokens": pp["prompt_n"], "read_tps": round(pp["prompt_per_second"], 1),
        "write_tokens": tg["predicted_n"], "write_tps": round(tg["predicted_per_second"], 1),
        "draft_n": tg.get("draft_n"), "draft_accepted": tg.get("draft_n_accepted"),
    }))
finally:
    proc.terminate()
    proc.wait(timeout=60)
