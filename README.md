<p align="center"><img src="assets/banner.svg" alt="llamacpp-setup: A 35B model on a 12 GB GPU, and the tools built on it" width="100%"></p>

# Local LLM Setup

> **TL;DR**
>
> - **What:** my local LLM setup: llama.cpp on an RX 7700 XT (Vulkan) serving a 35B mixture-of-experts model at about 50 tokens/s to coding assistants and OpenAI- or Anthropic-compatible apps, with a launcher (`llm`), health checks and benchmarks.
> - **Home of five tools:** [llm-mcp](https://github.com/humorouswarrior/llm-mcp), [doc-chat](https://github.com/humorouswarrior/doc-chat), [codebase-guide](https://github.com/humorouswarrior/codebase-guide), [query-builder](https://github.com/humorouswarrior/query-builder) and [commit-writer](https://github.com/humorouswarrior/commit-writer), as submodules.
> - **Try it:** `git clone --recurse-submodules https://github.com/humorouswarrior/llamacpp-setup` · `llm start` · `llm doctor`.

**Private, offline AI on your own GPU.** llama.cpp runs open-weight models on an RX 7700 XT and serves them to Claude Code, Copilot Chat, a browser chat UI, and any OpenAI- or Anthropic-compatible app.

> 📘 **This file covers what to do.** For how it works inside (model internals, memory layout, GPU backend, request flow, speed maths), read **[HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md)**. For things to build with it, from weekend scripts to product ideas, see **[PROJECT-IDEAS.md](docs/PROJECT-IDEAS.md)**.
>
> 🧭 **Just want to use it?** **[docs/HOW-TO-USE.md](docs/HOW-TO-USE.md)** is a short, task-by-task guide (start, chat, code, switch models, fix problems).

---

## At a glance

| | |
|---|---|
| 🖥️ **Machine** | AMD RX 7700 XT 12 GB · Intel i5-12400F · 16 GB DDR5 · CachyOS + fish |
| ⚙️ **Engine** | llama.cpp `0.7.0-dev` (commit `2280f0f`), Vulkan backend, built from source |
| 🧠 **Models** | `coder` Qwen3.6-35B-A3B **MTP** · `fast` gpt-oss-20b · `chat` Gemma 4 12B |
| ⚡ **Tuned** | `coder` uses the "35B MoE on low VRAM" recipe: experts in RAM, preloaded (`--load-mode none`), plus MTP speculative decoding → **~50 tok/s writing, ~930 tok/s reading, 64k context** ([8.6](#86-the-low-vram-moe-experiment)) |
| 🏷️ **Claude equivalent** | `coder` ≈ **Claude Haiku 4.5 / Sonnet 4 class on paper** (SWE-bench Verified 73.4 vs 73.3 / 72.7); somewhat below that in practice ([8.4](#84-which-claude-model-is-it-equivalent-to)) |
| 🔌 **Works with** | Claude Code (terminal + VS Code panel) · Copilot Chat · web UI · OpenAI/Anthropic APIs |
| ✅ **Status** | Built · model files checksum-verified · all automated tests pass · Claude Code and Copilot connected |

```mermaid
flowchart LR
    subgraph Clients
        CC["Claude Code<br/>terminal + VS Code"]
        CP["Copilot Chat"]
        WEB["Web UI / scripts"]
    end
    subgraph Server["llama-server on 127.0.0.1:8080"]
        R["Router<br/>picks model by name"]
        M["Loaded model<br/>coder / fast / chat"]
    end
    CC -- "Anthropic API" --> R
    CP -- "OpenAI API" --> R
    WEB -- "OpenAI API" --> R
    R --> M
    M --> GPU["RX 7700 XT<br/>most layers"]
    M --> CPU["CPU + RAM<br/>overflow experts"]
```

---

## Contents

| Part | Sections |
|---|---|
| **1 · Get started** | [1. What it can do](#1-what-it-can-do) · [2. Quick start](#2-quick-start) |
| **2 · Use it** | [3. Models](#3-models) · [4. Everyday commands, server and web UI](#4-everyday-commands) ([server](#44-the-server-start-stop-status-logs) · [web UI](#45-the-web-ui)) · [5. Claude Code](#5-claude-code) · [6. Copilot Chat](#6-copilot-chat) · [7. Other ways in](#7-other-ways-in) |
| **3 · Judge it** | [8. How good is it?](#8-how-good-is-it) |
| **4 · Test it** | [9. Tests](#9-tests) |
| **5 · Understand it** | [10. Why it's built this way](#10-why-its-built-this-way) · [11. How it was set up](#11-how-it-was-set-up) |
| **6 · Keep it running** | [12. Optimisation](#12-optimisation) · [13. Maintenance](#13-maintenance) ([git and the project repositories](#135-git-this-repository-and-the-five-project-repositories)) · [14. Troubleshooting](#14-troubleshooting) · [15. Reference](#15-reference) |

---

# Part 1 · Get started

## 1. What it can do

| Capability | How | Status |
|---|---|---|
| Agentic coding (read, edit, run commands) | Claude Code on local models | ✅ tested |
| Chat, writing, translation | Web UI, Copilot Chat | ✅ tested |
| Understand images and screenshots | `coder` and `chat` models | ✅ tested |
| Tool / function calling | OpenAI and Anthropic formats | ✅ tested on all 3 models |
| API for other apps (Aider, Open WebUI, scripts) | `http://127.0.0.1:8080/v1` | ✅ tested |
| Switch models from inside Claude Code / Copilot | Router mode loads models on demand | ✅ tested |
| Fully offline and private | Server listens on `127.0.0.1` only | ✅ by design |
| Image generation | Needs stable-diffusion.cpp or ComfyUI | ⏳ recommended, not installed |
| Speech-to-text, embeddings | whisper.cpp, `--embedding` | ⏳ recommended, not installed |
| Tab autocomplete in VS Code | `llama-vscode` extension | ⏳ not installed |

> ⚠️ **Limits to know**
> - **Weaker than Claude.** Local 12–35B models trail Claude Sonnet and Opus on big multi-file work ([section 8](#8-how-good-is-it)).
> - **One model at a time.** Each fills most of the 12 GB VRAM. The router swaps them in 5–13 s.
> - **Check its edits.** It sometimes says "Fixed" without editing. Check `git diff`.

---

## 2. Quick start

```fish
llm start          # start the server in the background (all models; coder loads first, ~10 s)
claude-local       # Claude Code on local models, run inside your project
llm doctor         # something wrong? full health check; `llm doctor --fix` restarts a broken server
```

**Which command do I need?**

```mermaid
flowchart TD
    A(["What do you want to do?"]) --> B{"Use Claude Code?"}
    B -- "in the terminal" --> C["llm serve<br/>then: claude-local"]
    B -- "in the VS Code panel" --> D["llm serve<br/>llm claude on ~/project<br/>new conversation, then /model"]
    A --> E{"Just chat?"}
    E -- "browser" --> F["llm serve<br/>open http://127.0.0.1:8080"]
    E -- "VS Code" --> G["llm serve<br/>Copilot picker: a '(local · …)' model"]
    A --> H{"Check it works?"}
    H --> I["llm test"]
    A --> J{"Back to real Claude?"}
    J --> K["llm claude off ~/project<br/>or just use plain: claude"]
```

| I want to… | Command |
|---|---|
| Start the server (background, all models) | `llm start` |
| Stop / restart it | `llm stop` / `llm restart` |
| Is it running? Which model is loaded? | `llm status` |
| Something's broken | `llm doctor` → `llm doctor --fix` ([14.1](#141-first-step-llm-doctor)) |
| Run it in the foreground (see the log live) | `llm serve` (Ctrl-C to stop) |
| Open the web UI | http://127.0.0.1:8080 ([4.5](#45-the-web-ui)) |
| Run exactly one model | `llm serve coder` / `fast` / `chat` |
| Use the Claude Code VS Code panel locally | `llm claude on ~/project`, then a new conversation |
| Switch a project back to real Claude | `llm claude off ~/project` |
| Test the loaded model | `llm test` (or `LLM_MODEL=chat llm test`) |
| See installed models | `llm list` |
| Update llama.cpp | `llm update` |

> 💡 Plain `claude` is never changed. It uses Anthropic's models everywhere except in projects you've switched with `llm claude on`.

---

# Part 2 · Use it

## 3. Models

### 3.1 Installed

| Preset | Model | Size | Speed* | Vision | Best for |
|---|---|---|---|---|---|
| **`coder`** (default) | Qwen3.6-35B-A3B · UD-IQ3_XXS **MTP build** | 14.1 GB + 0.9 GB vision | 50 tok/s | ✅ | Claude Code, debugging, multi-step coding, screenshots |
| **`fast`** | gpt-oss-20b · MXFP4 | 12.1 GB | 44 tok/s | ❌ | Quick answers, scripts, maths, agents |
| **`chat`** | Gemma 4 12B · Q4_K_M | 7.1 GB + 0.2 GB vision | 40 tok/s | ✅ | Chat, writing, translation, photos and documents |

<sub>*Generation speed, measured warm, at 64k context. All three are Apache 2.0 licensed.</sub>

**Which one should I pick?**

```mermaid
flowchart TD
    Q(["Your task"]) --> A{"Editing code in a repo?"}
    A -- yes --> CODER["coder"]
    A -- no --> B{"Includes an image?"}
    B -- yes --> C{"Code or UI screenshot?"}
    C -- yes --> CODER
    C -- no --> CHAT["chat"]
    B -- no --> D{"Need the answer fast,<br/>or maths / logic?"}
    D -- yes --> FAST["fast"]
    D -- no --> E{"Writing, translating,<br/>explaining?"}
    E -- yes --> CHAT
    E -- no --> CODER
```

### 3.2 Other recommended models (not installed)

<details>
<summary><b>Coding alternatives</b></summary>

| Model | Quant / size | Why |
|---|---|---|
| Qwen3-Coder-30B-A3B-Instruct | UD-Q3_K_XL · 13.8 GB | Older coding specialist; answers instantly (no thinking step) |
| Qwen3.5-9B | Q6_K · 7.5 GB | Dense, fully on GPU, very fast, for simple tasks |
| Qwen2.5-Coder-1.5B / 3B (base) | Q8_0 · 1.6–3.3 GB | Tab autocomplete (fill-in-the-middle) with `llama-vscode` |

**Too big for 16 GB RAM:** Qwen3.8-27B (16.5 GB dense), Qwen3-Coder-Next, GLM-5.3-Flash, Qwen3.8-Flash-Next.
</details>

<details>
<summary><b>Image generation</b> (needs stable-diffusion.cpp or ComfyUI)</summary>

| Rank | Model | Size | License | Notes |
|---|---|---|---|---|
| ⭐ 1 | **Z-Image Turbo** (6B) | 5.9–7.2 GB | Apache 2.0 | Best quality per GB; photoreal; good text rendering; ~8 steps |
| 2 | **SDXL finetunes** (Juggernaut XL, Illustrious) | ~6.5 GB | OpenRAIL++ | Biggest ecosystem: LoRAs, ControlNet, inpainting |
| 3 | **FLUX.1 schnell / dev** (GGUF Q4–Q5) | 6.8–8.4 GB | Apache 2.0 / non-commercial | Strong prompt following; dev is slow |
| 4 | Qwen-Image-Edit-2511 | ~4–5 GB + encoder | Apache 2.0 | Edit images with instructions |

**Skip for now:** FLUX 3 klein (~25 GB, needs a prompt upsampler), Qwen-Image 2.1 (research-only license). **Video:** LTX-2.5 GGUF (short, low-resolution clips).

Build stable-diffusion.cpp with the same Vulkan toolchain (*untested here*):

```bash
git clone --recursive https://github.com/leejet/stable-diffusion.cpp ~/stable-diffusion.cpp
cd ~/stable-diffusion.cpp
cmake -B build -DSD_VULKAN=ON -DCMAKE_BUILD_TYPE=Release \
  -DVulkan_INCLUDE_DIR=$HOME/.local/opt/Vulkan-Headers/include \
  -DCMAKE_CXX_FLAGS="-I$HOME/.local/opt/spirv/include"
cmake --build build -j12
```

Stop `llm serve` before generating images; both need the VRAM.
</details>

<details>
<summary><b>Other tasks</b></summary>

| Task | Model | Size | How |
|---|---|---|---|
| Embeddings / RAG | EmbeddingGemma-2 or bge-m3 | < 1 GB | `llama-server --embedding -m <file> --port 8081` |
| Speech-to-text | Whisper large-v3-turbo | ~1.6 GB | whisper.cpp, Vulkan build |
| Tiny and fast | Qwen3.5-4B, Gemma 4 E4B | ~3 GB | Add as a preset |
</details>

---

## 4. Everyday commands

### 4.1 The `llm` command

| Command | What it does |
|---|---|
| `llm start [preset]` | Start the server in the background; waits until ready, then prints status ([4.4](#44-the-server-start-stop-status-logs)) |
| `llm stop` / `llm restart` | Stop / restart the background server |
| `llm service install [--at-login]` / `uninstall` / `status` | Make the server a persistent systemd user service: restarted after a crash, optionally started at login; `llm start` / `llm stop` then use it ([4.4](#44-the-server-start-stop-status-logs)) |
| `llm status` | Running? Router or single mode, which model is loaded, VRAM/RAM, URLs |
| `llm doctor [--fix] [--quick] [--project DIR]` | Full health check with fix hints ([14.1](#141-first-step-llm-doctor)) |
| `llm list` | Presets, file names, download status |
| `llm get <preset>` | Download into `~/models/<preset>/` (resumable) |
| `llm serve` | **Router mode:** all models; loads whichever a request names |
| `llm serve <preset> [flags]` | **Single mode:** exactly one model; extra flags go to llama-server |
| `llm test [image]` | Automated test of the loaded model ([9.2](#92-llm-test-the-automated-model-check)) |
| `llm bench <label> <gguf> [flags]` | Benchmark a server config on port 8090 ([9.1](#91-test-inventory-what-exists-and-where)) |
| `llm claude on\|off [dir]` | Point Claude Code in a project at the local server ([5.2](#52-vs-code-panel-llm-claude-on)) |
| `llm update` | `git pull` + rebuild llama.cpp |

### 4.2 Router mode vs single mode

```mermaid
flowchart LR
    subgraph RM["llm serve — router mode (default)"]
        direction TB
        r1["request: model = fast"] --> r2{"fast loaded?"}
        r2 -- no --> r3["unload current model<br/>load fast, 5–13 s"]
        r2 -- yes --> r4["answer"]
        r3 --> r4
    end
    subgraph SM["llm serve coder — single mode"]
        direction TB
        s1["any request"] --> s2["always answered by coder<br/>model name ignored"]
    end
```

| | Router mode (`llm serve`) | Single mode (`llm serve coder`) |
|---|---|---|
| Models available | all three, picked per request | one |
| Switching | automatic, 5–13 s per swap | restart the server |
| Model name in requests | must be `coder`, `fast` or `chat` | ignored |
| Use when | normal use with pickers | benchmarking, or forcing one model |

### 4.3 Useful variations

```fish
llm serve coder -c 131072                                            # 128k context (slower)
llm serve fast --chat-template-kwargs '{"reasoning_effort":"high"}'  # think harder
llm serve coder --chat-template-kwargs '{"enable_thinking":false}'   # instant replies
LLM_PORT=8081 llm serve chat                                         # another port
```

> 💡 **Adding a preset:** add a line to `PRESETS` in [`bin/llm`](bin/llm) in the form `"hf_repo|model_file|mmproj_or_-|llama-server flags"`, then run `llm get <name>`. See [13.2](#132-adding-a-model).

### 4.4 The server: start, stop, status, logs

```mermaid
stateDiagram-v2
    [*] --> Stopped
    Stopped --> Starting: llm start
    Starting --> Ready: coder loaded (~10 s)
    Starting --> Stopped: failed → llm doctor
    Ready --> Swapping: request for another model
    Swapping --> Ready: model loaded (5–12 s)
    Ready --> Stopped: llm stop
    Ready --> Starting: llm restart
    Ready --> Stopped: logout / reboot
```

```fish
llm start      # background start; prints "ready" and the status when coder has loaded
llm status     # quick look
llm restart    # after changing a preset in bin/llm, or if something's stuck
llm stop       # free the GPU and ~6.5 GB of RAM
```

`llm status` looks like this:

```text
server:  running, router mode (all models)
  chat   unloaded
  coder  loaded
  fast   unloaded
VRAM:    11318 MiB used of 12272 · RAM: 5084 MiB available · swap used: 1683 MiB
web UI:  http://127.0.0.1:8080   ·   OpenAI API: http://127.0.0.1:8080/v1   ·   Anthropic API: http://127.0.0.1:8080/v1/messages
```

| Fact | Detail |
|---|---|
| Address | `127.0.0.1:8080`, this machine only, no API key ([why](#10-why-its-built-this-way)) |
| Processes | One **router** (~12 MB) + one **child** per loaded model, on a random local port ([HOW-IT-WORKS 9](docs/HOW-IT-WORKS.md#9-router-mode)) |
| Log | `~/.cache/llm/serve.log`. Watch with `tail -f ~/.cache/llm/serve.log` (loads, swaps, speeds, MTP acceptance). |
| Router config | `~/.cache/llm/presets.ini`, regenerated from `bin/llm` on every start |
| Lifetime | Survives closing the terminal, **not** a logout or reboot, and isn't restarted after a crash. Run `llm start` again after logging in, or install it as a service (below). |
| Runs as | systemd user unit **`llm-server`** (`systemctl --user status llm-server`), in its own memory group: an 11 GB limit (`LLM_MEMORY_MAX`), so an out-of-memory kill can only hit the server, never VS Code |
| Prompt cache | Capped at **1 GB** of RAM (`LLM_CACHE_RAM`; llama-server's default is 8 GB, which caused an out-of-memory kill on this 16 GB machine during a long test run) |
| Free the GPU without stopping | `curl -X POST 127.0.0.1:8080/models/unload -d '{"model":"coder"}'` (the next request reloads it) |
| Manual control | `POST /models/load` / `POST /models/unload` with `{"model":"<name>"}` |

> 💡 **As a persistent service (optional):** `llm service install` writes the systemd user unit `~/.config/systemd/user/llm-server.service`. It has the same command line, 11 GB memory cap and log file as `llm start`, plus `Restart=on-failure` (at most 3 tries in 5 minutes, so a model that keeps crashing on load doesn't loop).
> - **`llm start`, `llm stop`, `llm restart` and `llm status` keep working;** they now use the service. `llm start chat` (with a preset) still starts a one-off server, under the name `llm-server-oneoff`.
> - **`llm service install --at-login`** also starts it at every login. It's not the default, because `coder` then holds ~6.5 GB of RAM and the GPU all the time. Add `loginctl enable-linger $USER` to keep it running when you're logged out.
> - **`llm service uninstall`** goes back to one-off servers; `llm service status` shows the state.
> - The always-on MCP server ([projects/mcp-server/DEPLOY.md](https://github.com/humorouswarrior/llm-mcp/blob/main/DEPLOY.md)) is the usual reason to want this: its model tools need llama-server up.

### 4.5 The web UI

Open **http://127.0.0.1:8080** in any browser while the server is running. It's llama.cpp's built-in chat app, served by the router itself. Nothing else needs installing.

```mermaid
flowchart LR
    B["Browser<br/>127.0.0.1:8080"] --> UI["llama.cpp web UI<br/>(built into llama-server)"]
    UI -- "model picker" --> L["POST /models/load"]
    UI -- "chat" --> C["POST /v1/chat/completions"]
    L & C --> R["router → loaded model"]
    UI -. "conversations saved in<br/>the browser (IndexedDB)" .-> S[("this browser only")]
```

| Feature | How |
|---|---|
| **Pick a model** | Model selector at the top: `coder` / `fast` / `chat`. In router mode, choosing one loads it (5–12 s). |
| **Attach images / files** | Paperclip or drag-and-drop; images work with `coder` and `chat`. PDFs and text files are supported too. |
| **See the thinking** | Reasoning shows in its own collapsible block above the answer |
| **Edit, regenerate, branch** | Edit a past message or regenerate an answer; earlier versions are kept as branches |
| **System message and sampling** | Settings (gear icon): system message, temperature and other samplers, theme |
| **Speed stats** | Per-message tokens/s and timings |
| **Export / import** | Save conversations as JSON and load them back |
| **MCP tools** | Supported by the UI. The server's MCP proxy is **off** (llama-server default), so tools that need it won't connect. |

> ℹ️ Conversations live in **your browser's storage**, not on the server. Clearing site data deletes them; export first if they matter. A different browser starts empty.

---

## 5. Claude Code

### 5.1 Terminal: `claude-local`

```fish
llm serve                                       # terminal 1
cd ~/code/my-project && claude-local            # terminal 2
claude-local -p "explain what main.py does"     # one-shot; all claude flags work
```

What `claude-local` does:

1. Checks that a server is running.
2. Starts the session on **whichever model is already loaded**, so starting it never triggers a swap.
3. Sets the `/model` picker to the three local models (same as [5.2](#52-vs-code-panel-llm-claude-on)).
4. Reads the server's real context size, so auto-compaction happens before overflow.

### 5.2 VS Code panel: `llm claude on`

```mermaid
flowchart TD
    A["llm serve"] --> B["llm claude on ~/code/my-project"]
    B --> C["writes env block into<br/>~/code/my-project/.claude/settings.local.json"]
    C --> D["open the folder in VS Code"]
    D --> E["start a NEW Claude conversation"]
    E --> F["/model → pick a local row"]
    F --> G["router loads that model"]
    G --> H(["chat / edit as usual"])
    H -. "done with local?" .-> I["llm claude off ~/code/my-project"]
```

**The `/model` picker in a switched project:**

| Picker row | Runs | Use for |
|---|---|---|
| **Qwen3.6 35B (local · coder)**, the default | `coder` | Real coding work |
| **gpt-oss-20b (local · fast)** | `fast` | Quick questions, scripts |
| **Gemma 4 12B (local · chat)** | `chat` | Writing, explanations, images |
| Qwen3.6 35B (local · background tasks) | `coder` | Not for picking. Claude Code sends its background jobs here. |

> 💡 **Good to know**
> - The first reply after switching models waits **5–15 s** while it loads.
> - Real Claude models aren't available in a switched project. `llm claude off` restores them.
> - Add `.claude/settings.local.json` to the project's `.gitignore`.
> - If the panel asks you to sign in: *Settings → Extensions → Claude Code → Disable Login Prompt*.

<details>
<summary><b>Exact settings written by <code>llm claude on</code></b></summary>

```json
{
  "env": {
    "ANTHROPIC_BASE_URL": "http://127.0.0.1:8080",
    "ANTHROPIC_AUTH_TOKEN": "local",
    "ANTHROPIC_MODEL": "coder",
    "ANTHROPIC_DEFAULT_OPUS_MODEL": "coder",
    "ANTHROPIC_DEFAULT_OPUS_MODEL_NAME": "Qwen3.6 35B (local · coder)",
    "ANTHROPIC_DEFAULT_OPUS_MODEL_DESCRIPTION": "Best local coder · vision · ~50 tok/s (MTP)",
    "ANTHROPIC_DEFAULT_SONNET_MODEL": "fast",
    "ANTHROPIC_DEFAULT_SONNET_MODEL_NAME": "gpt-oss-20b (local · fast)",
    "ANTHROPIC_DEFAULT_SONNET_MODEL_DESCRIPTION": "Quickest replies · text only · ~44 tok/s",
    "ANTHROPIC_CUSTOM_MODEL_OPTION": "chat",
    "ANTHROPIC_CUSTOM_MODEL_OPTION_NAME": "Gemma 4 12B (local · chat)",
    "ANTHROPIC_CUSTOM_MODEL_OPTION_DESCRIPTION": "Chat, writing, images · ~40 tok/s",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL": "coder",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL_NAME": "Qwen3.6 35B (local · background tasks)",
    "CLAUDE_CODE_SUBAGENT_MODEL": "coder",
    "CLAUDE_CODE_MAX_CONTEXT_TOKENS": "65536",
    "API_TIMEOUT_MS": "3000000",
    "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1"
  }
}
```

`llm claude off` removes exactly these keys and leaves the rest of the file alone.
</details>

### 5.3 Messages you'll see (all normal)

| Message | Meaning |
|---|---|
| ~12 s wait on the first message (`coder`) | Claude Code sends ~10k tokens of instructions; read once per session at ~830 tok/s, then cached |
| `claude.ai connectors are disabled …` | Your claude.ai login isn't used against the local server |
| `[claude-code:unrecognized_model] {"model":"coder"…}` | Claude Code doesn't know the local model's name; harmless |

> ⚠️ **Always check the result.** In testing, the edit was applied in **8 of 10** runs in a normal folder (10 of 15 overall; 3 of 3 with the current MTP `coder`). Sometimes the model writes "Fixed" and stops before making the edit. If no diff appears, reply **"apply it"**. Keep projects at normal paths like `~/code/project`; very long, odd paths confused it.

---

## 6. Copilot Chat

**Status: configured.** Code - OSS ships Copilot Chat 0.66 with a **Custom Endpoint** provider. No GitHub sign-in or Copilot plan is needed for local models.

**To use it:** run `llm serve`, then pick a model in Copilot's model picker:

| Copilot picker | Model | Vision |
|---|---|---|
| Qwen3.6 35B (local · coder) | `coder` | ✅ |
| gpt-oss-20b (local · fast) | `fast` | ❌ |
| Gemma 4 12B (local · chat) | `chat` | ✅ |

```mermaid
sequenceDiagram
    participant You
    participant Copilot as Copilot Chat
    participant Router as llama-server :8080
    participant Model as loaded model
    You->>Copilot: message, picker = local · fast
    Copilot->>Router: POST /v1/chat/completions, model fast, tools
    Router->>Router: load fast if needed, 5–13 s
    Router->>Model: forward request
    Model-->>Copilot: streamed tokens / tool calls
    Copilot-->>You: answer, or Agent-mode edits
```

<details>
<summary><b>Setting it up again from scratch</b></summary>

1. Chat view → model picker → **Manage Language Models**, or run *Chat: Manage Language Models* from the Command Palette.
2. **Add Models → Custom Endpoint**. Group name `Local llama.cpp`, API key `local`, API type **Chat Completions**.
3. In the `~/.config/Code - OSS/User/chatLanguageModels.json` that opens, set `models` to:

   ```json
   "models": [
     { "id": "coder", "name": "Qwen3.6 35B (local · coder)", "url": "http://127.0.0.1:8080/v1/chat/completions",
       "toolCalling": true, "vision": true,  "maxInputTokens": 57344, "maxOutputTokens": 8192 },
     { "id": "fast",  "name": "gpt-oss-20b (local · fast)",  "url": "http://127.0.0.1:8080/v1/chat/completions",
       "toolCalling": true, "vision": false, "maxInputTokens": 57344, "maxOutputTokens": 8192 },
     { "id": "chat",  "name": "Gemma 4 12B (local · chat)",  "url": "http://127.0.0.1:8080/v1/chat/completions",
       "toolCalling": true, "vision": true,  "maxInputTokens": 57344, "maxOutputTokens": 8192 }
   ]
   ```

4. Pick a "(local · …)" model. Reload the window if they don't appear.

> 🔑 The API key can't be written into the file. VS Code keeps it in secret storage, which only the dialog in step 2 can write to.
</details>

> 💡 **Notes**
> - `toolCalling: true` is required for Agent mode.
> - Copilot can't use local models for **tab completions**, only for chat. Use the `llama-vscode` extension for local completions.
> - If a model is missing from Agent sessions, enable `chat.agentHost.byokModels.enabled`.

---

## 7. Other ways in

| Way | How |
|---|---|
| **Browser** | `llm start` → http://127.0.0.1:8080. Full guide in [4.5](#45-the-web-ui). |
| **OpenAI API** | Base URL `http://127.0.0.1:8080/v1`, any key, `model` = `coder` / `fast` / `chat` |
| **Anthropic API** | Base URL `http://127.0.0.1:8080` (client adds `/v1/messages`), any key |
| **Terminal chat, no server** | `llama-cli -m ~/models/chat/gemma-4-12b-it-Q4_K_M.gguf -c 8192 -fa on` |

```bash
curl http://127.0.0.1:8080/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"chat","messages":[{"role":"user","content":"Hello"}]}'
```

---

# Part 3 · Judge it

## 8. How good is it?

### 8.1 Speed (measured)

| | `coder` (MTP) | `fast` | `chat` |
|---|---|---|---|
| **Writing speed** (generation) | **~50 tok/s** (44–50) | **44 tok/s** | **38–40 tok/s** |
| **Reading speed** (prompt, 7–10k tokens) | **830–930 tok/s** | **819 tok/s** | **988 tok/s** |
| Load time (model swap) | ~10 s | 10–12 s | 5–6 s |
| VRAM (incl. ~1.8 GB desktop) | 11.3 GB | 11.1 GB | 9.9 GB, all on GPU |
| System RAM held by the model | ~6.5 GB (preloaded experts) | page cache (mmap) | none |
| `llm test` coding question | 22 s | 9 s | 30 s |

**In practice:**
- **~50 tok/s** is faster than you can read.
- **Claude Code on `coder`:** ~12 s to read the first message of a session, then **~30 s** per small read-and-edit task (measured 29–30 s on three runs, including the first).
- **Copilot's first message** (8.5k tokens) should now take ~10 s to read on `coder`, down from 22 s.

### 8.2 Reliability

| Check | Result |
|---|---|
| Automated `llm test` | **8 / 8** checks pass across the 3 models |
| GPU math vs CPU reference (`test-backend-ops`) | **9,539 / 9,539** cases pass |
| Tool calling | Correct on every model, every run |
| Claude Code one-line bug fix, normal folder | **8 / 10** applied the edit (3 / 3 on the MTP `coder`) |
| Claude Code, all runs | **10 / 15** applied the edit |

### 8.3 Local vs Claude

| | Local (`coder`) | Claude via `claude` |
|---|---|---|
| Privacy | Never leaves your machine | Sent to Anthropic |
| Cost | Free after setup | Subscription / API |
| Offline | ✅ | ❌ |
| Small, clear tasks | **Good** | Excellent |
| Large refactors, long sessions | **Weak to fair** | Excellent |
| Follows through on edits | ~80% in a normal folder | Very reliable |
| Context | 64k | 200k–1M |

> 💡 **Rule of thumb:** local for private, offline, simple or high-volume work; `claude` when the task is big or correctness matters.

### 8.4 Which Claude model is it equivalent to?

**Short answer:** on published benchmarks, `coder` (Qwen3.6-35B-A3B) sits with **Claude Haiku 4.5 and Claude Sonnet 4** (2025). Our compressed local copy lands **somewhat below** that in practice.

| Model | SWE-bench Verified | Source |
|---|---|---|
| Qwen3.6-35B-A3B (full precision) | **73.4%** | [Qwen model card](https://huggingface.co/Qwen/Qwen3.6-35B-A3B) (vendor-reported) |
| Claude Haiku 4.5 | **73.3%** | [Anthropic](https://www.anthropic.com/claude/haiku) |
| Claude Sonnet 4 | **72.7%** | [Impress Watch](https://www.watch.impress.co.jp/docs/news/2055401.html) (secondary source) |

```mermaid
flowchart LR
    P["Qwen3.6 full precision<br/>≈ Haiku 4.5 / Sonnet 4<br/>on paper"] --> Q["minus 2–3-bit compression<br/>(IQ3_XXS experts)"]
    Q --> C["minus 64k context<br/>(Claude: 200k–1M)"]
    C --> R["minus tool reliability<br/>~8/10 edits applied"]
    R --> O(["our coder:<br/>Haiku-class on small tasks,<br/>older-Sonnet-class on long work"])
```

**Why ours falls short of the paper number:**

| Factor | Effect |
|---|---|
| **Compression** | Most expert weights are stored at 2–3 bits. Published scores use the full model; nobody has benchmarked this exact file, but the loss at 3-bit is real. |
| **Context** | 64k here (128k possible) vs 200k+ for Claude, so it loses track sooner in long sessions. |
| **Tool reliability** | In our Claude Code runs it applied the edit 8 of 10 times in a normal folder. It sometimes says "Fixed" without editing, and it garbled one unusual path. Haiku 4.5 is very dependable here. |
| **Benchmark caveats** | Each vendor reports its own score with its own setup, so the numbers aren't strictly comparable. |

**In practice:** close to Haiku 4.5 for small, well-defined coding tasks. Below it on long multi-file work, where it behaves more like an older Sonnet and needs checking. Current Claude models (Sonnet 5.5, Opus 5.5) are well ahead. What it gives you is **Haiku-class coding that's free, private and offline on your own GPU**, not a replacement for current Claude on serious work.

### 8.5 Ratings by task

| Task | Rating | Best model |
|---|---|---|
| Explain code, write functions and scripts | ⭐⭐⭐⭐ | `coder` / `fast` |
| Agentic coding in Claude Code | ⭐⭐⭐ (check its work) | `coder` |
| Chat, writing, translation | ⭐⭐⭐⭐ | `chat` |
| Read screenshots and images | ⭐⭐⭐⭐ | `chat` / `coder` |
| Maths and reasoning | ⭐⭐⭐⭐ | `fast` (high effort) / `coder` |
| Big refactors | ⭐⭐ | use `claude` |

<details>
<summary><b>Published benchmarks</b> (vendor-reported, full precision; our compressed files score somewhat lower)</summary>

| Benchmark | Measures | `coder` Qwen3.6 | `fast` gpt-oss | `chat` Gemma 4 12B |
|---|---|---|---|---|
| SWE-bench Verified | Fixing real GitHub issues | **73.4** | not on card | not reported |
| Terminal-Bench 2.0 | Shell work | **51.5** | — | — |
| LiveCodeBench v6 | Competitive coding | **80.4** | — | 72.0 |
| GPQA Diamond | Graduate science | — | 66 (medium) | 78.8 |
| MMLU-Pro | Knowledge | — | 73.6 | 77.2 |
| MMMU Pro | Image understanding | — | text only | 69.1 |
| Size (total / active) | | 35B / 3B | 21B / 3.6B | 12B dense |

For comparison, Qwen's card lists Gemma 4 26B-A4B at only **17.4** on SWE-bench Verified, against Qwen3.6's 73.4. That gap is why Qwen3.6 is the coding model.
</details>

### 8.6 The low-VRAM MoE experiment

**Source:** Codacus, ["Running a 35B AI Model on 6GB VRAM, FAST (llama.cpp Guide)"](https://www.youtube.com/watch?v=8F_5pdcD3HY). The video runs **Qwen3.6-35B-A3B** (the same model as `coder`) on a 6 GB GTX 1060 with 24 GB RAM. It keeps the always-used layers on the GPU, deliberately puts the MoE expert weights in system RAM, and then tunes:

| Video's step | Claimed effect there | Equivalent on this build | Result here |
|---|---|---|---|
| 1. `--n-cpu-moe` (experts to CPU) | 3 → 10 tok/s | Already done automatically by `--fit` | ✅ already in place |
| 2. `--no-mmap` (preload into RAM) | 10 → 13.5 tok/s | `--load-mode none` (there's no `--no-mmap` flag here) | ✅ **reading 2.1× faster** (537 → 1,127 tok/s); writing unchanged |
| 3. Tune `-ngl` | 13.5 → 17 tok/s | `--fit` sizes it to free VRAM | ✅ already in place |
| 4. TurboQuant KV (`turbo4`/`turbo3`) → 256K context | more context at the same speed | Only in a fork; mainline offers `q8_0`/`q4_0`/`iq4_nl` | ❌ not available. Qwen3.6's KV cache is tiny anyway (10 of 40 layers), so 128k works with `q8_0`. |
| 5. `--mlock` | stability | Your locked-memory limit is 8 MB (`ulimit -l`); raising it needs root | ⏭️ skipped |
| (related) **MTP speculative decoding** | — | `--spec-type draft-mtp` + the MTP build of the model | ✅ **writing +19–51%**, 73–85% of drafts accepted |

**How the configuration was chosen:**

```mermaid
flowchart TD
    V["Video's idea:<br/>experts in RAM + no-mmap + bigger quant"] --> Q{"Bigger quant fits<br/>16 GB RAM?"}
    Q -- "Q4 · 22 GB" --> X1["no: ~13 GB would need to sit in RAM"]
    Q -- "Q3_K_XL · 17.2 GB" --> T1["tested"]
    T1 --> R1["no-mmap: writing fell to 30 tok/s, +2.3 GB swap<br/>+ MTP: GPU driver ran out of RAM (ErrorDeviceLost)"]
    R1 --> X2["rejected for 16 GB RAM"]
    Q -- "IQ3_XXS · 14.1 GB, MTP build" --> T2["tested"]
    T2 --> R2["no-mmap + MTP:<br/>928 tok/s reading · 49.8 tok/s writing<br/>no swap, no driver errors"]
    R2 --> W(["✅ new coder preset"])
```

**All measurements** (same test each time: a 7.4k-token prompt to read, then 700 tokens of Python code to write; thinking off; 64k context):

| Config | File | Load mode | MTP | Reading | Writing | Drafts accepted | RAM held | Swap growth |
|---|---|---|---|---|---|---|---|---|
| A · old preset | IQ3_XXS 13.2 GB | mmap | — | 537 | 42.5 | — | page cache | +1.9 GB |
| A + video step 2 | IQ3_XXS 13.2 GB | none | — | 1,127 | 41.8 | — | 5.7 GB | none |
| C · bigger quant | Q3_K_XL 17.2 GB | none | — | 911 | 30.2 | — | 6.6 GB | +2.3 GB |
| D · bigger + MTP | Q3_K_XL 17.2 GB | none | ✅ | ❌ GPU driver ran out of RAM | | | | |
| D · bigger + MTP | Q3_K_XL 17.2 GB | mmap | ✅ | 292 | 45.7 | 80% | page cache | +0.7 GB |
| **B · chosen** | **IQ3_XXS-MTP 14.1 GB** | **none** | ✅ | **928** | **49.8** | **85%** | 6.5 GB | +0.1 GB |
| B at 128k context | IQ3_XXS-MTP 14.1 GB | none | ✅ | 889 | 45.2 | 81% | 7.3 GB | +0.6 GB |

<sub>Reading and writing in tokens per second. The benchmark harness started a separate llama-server per config and measured `/v1/chat/completions` timings, VRAM, and RAM/swap from `/proc/meminfo`.</sub>

**Why the chosen config is fast:**
- **No-mmap:** the CPU-side experts sit in RAM the model owns, rather than being read through the page cache. Prompt reading roughly doubled. The most likely reason is that preloaded host memory lets llama.cpp stream those experts to the GPU efficiently for big prompt batches.
- **MTP:** the model's built-in prediction heads draft ~3 tokens ahead, and the main model checks them all in one pass. `coder` was held back by per-step overhead (16 CPU↔GPU handoffs per token), so checking ~3.4 tokens per pass hides most of it.
- **Same quality as before.** The weights are identical to the old IQ3_XXS file plus the MTP heads (+0.9 GB). A better quant (Q3_K_XL) needs more than 16 GB of RAM to run well.

> ⚠️ **The cost:** with `coder` loaded, the model holds ~6.5 GB of system RAM. Measured free RAM fell to **~2.4 GB** with the desktop and VS Code open. If the machine starts swapping, close heavy apps, or switch `coder` back to mmap (remove `--load-mode none` from the preset), which is slower to read prompts but lighter on RAM.

> 💡 **Want 128k context?** `llm serve coder -c 131072` measured 889 / 45.2 tok/s with a little more swapping. Fine for long sessions if RAM allows.

---

# Part 4 · Test it

## 9. Tests

### 9.1 Test inventory: what exists and where

| # | Test | Path | Run with | Last result |
|---|---|---|---|---|
| 0 | **Health check / troubleshooter** (install, GPU, models, memory, server, inference, clients) | [`bin/llm-doctor`](bin/llm-doctor) | `llm doctor [--fix]` | ✅ all checks pass; failure + `--fix` restart path tested |
| 1 | **Model check** (coding, tool calling, vision) | [`tests/llm-test.py`](tests/llm-test.py) | `llm test` | ✅ 8/8 checks across 3 models |
| 2 | Vision test image | `/usr/share/backgrounds/cosmic/COSMIC-logo-Dark.png` | used by #1 | — |
| 2b | **Config benchmark** (reading/writing speed, MTP acceptance, VRAM, RAM, swap) | [`tests/llm-bench.py`](tests/llm-bench.py) · logs in `~/.cache/llm/bench-<label>.log` | `llm bench <label> <model.gguf> [flags]` (unload the router's model first) | ✅ `coder` preset: 954 tok/s reading, 52.5 tok/s writing, 83% drafts accepted |
| 2c | **Commit writer tests** (project 1.1) | [`projects/commit-writer/tests/test_git_ai_commit.py`](https://github.com/humorouswarrior/commit-writer/blob/main/tests/test_git_ai_commit.py) | `python3 projects/commit-writer/tests/test_git_ai_commit.py` | ✅ 24/24 in 38 s |
| 2c+ | **Commit writer quality evaluation** (26 scenarios × 2 styles, known right answers) | [`projects/commit-writer/tests/eval_commit.py`](https://github.com/humorouswarrior/commit-writer/blob/main/tests/eval_commit.py) | `python3 projects/commit-writer/tests/eval_commit.py --model coder` | ✅ 52/52 on all three models (baseline 45/52) |
| 2d | **Regex/SQL builder tests** (project 1.10) | [`projects/query-builder/tests/test_qbuild.py`](https://github.com/humorouswarrior/query-builder/blob/main/tests/test_qbuild.py) | `python3 projects/query-builder/tests/test_qbuild.py` | ✅ 28/28 in 91 s |
| 2e | **Regex/SQL accuracy evaluation** (hidden answers: standard 20 regex + 15 SQL; `--set hard` 8 + 10) | [`projects/query-builder/tests/eval_qbuild.py`](https://github.com/humorouswarrior/query-builder/blob/main/tests/eval_qbuild.py) | `python3 projects/query-builder/tests/eval_qbuild.py --model chat` | ✅ SQL 74/75 across all models with 0 confidently wrong · standard regex 80–85% |
| 2f | **Doc chat tests** (project 2.2) | [`projects/doc-chat/tests/test_docchat.py`](https://github.com/humorouswarrior/doc-chat/blob/main/tests/test_docchat.py) | `python3 projects/doc-chat/tests/test_docchat.py` | ✅ 35/35 in 73 s |
| 2g | **Doc chat accuracy evaluation** (standard: 38 questions over a generated handbook PDF, the Speex manual and a 570k-character document with planted facts; `--set hard`: 42 more: rephrased questions, false premises, the 477-page Ghostscript manual, a scanned PDF, 3 documents at once, conversations) | [`projects/doc-chat/tests/eval_docchat.py`](https://github.com/humorouswarrior/doc-chat/blob/main/tests/eval_docchat.py) | `python3 projects/doc-chat/tests/eval_docchat.py --model coder [--set hard]` | ✅ standard 29/29 on all models · hard 33/37 `coder` (first version 25/37) · `coder` 0 made-up answers · every quote verified |
| 2h | **Doc chat web interface tests** (API, with the model, and a real headless browser driven over the DevTools protocol) | [`projects/doc-chat/tests/test_ui.py`](https://github.com/humorouswarrior/doc-chat/blob/main/tests/test_ui.py) | `python3 projects/doc-chat/tests/test_ui.py` | ✅ 26/26 in 70 s, no JavaScript errors |
| 2i | **Codebase guide tests** (project 4.8) | [`projects/codebase-guide/tests/test_codeguide.py`](https://github.com/humorouswarrior/codebase-guide/blob/main/tests/test_codeguide.py) | `python3 projects/codebase-guide/tests/test_codeguide.py` | ✅ 34/34 (28 offline in < 1 s, incl. `codeguide diff`) |
| 2j | **Codebase guide evaluation** (35 questions with known answers over an invented repository, gguf-py and this setup; checks on the generated docs) | [`projects/codebase-guide/tests/eval_codeguide.py`](https://github.com/humorouswarrior/codebase-guide/blob/main/tests/eval_codeguide.py) | `python3 projects/codebase-guide/tests/eval_codeguide.py --model coder` | ✅ `coder` 27/29 · 6/6 "not found" · 0 made-up answers · docs: 0 invented names |
| 2k | **Codebase guide web interface tests** (API, with the model, and a real headless browser driven over the DevTools protocol) | [`projects/codebase-guide/tests/test_ui.py`](https://github.com/humorouswarrior/codebase-guide/blob/main/tests/test_ui.py) | `python3 projects/codebase-guide/tests/test_ui.py` | ✅ 26/26, no JavaScript errors |
| 2l | **MCP server tests** (project 7.1: protocol, tools, concurrency, HTTP, robustness against a misbehaving LLM server and hostile input, the official MCP SDK as client, every model tool) | [`projects/mcp-server/tests/test_mcp.py`](https://github.com/humorouswarrior/llm-mcp/blob/main/tests/test_mcp.py) | `python3 projects/mcp-server/tests/test_mcp.py` | ✅ 72/72 (incl. stage 1: per-user keys, fairness, rate limits, audit, metrics, HTTPS, durable jobs) |
| 2m | **MCP server scale benchmark** (repositories up to llama.cpp's 3,215 files, pipelined stdio, concurrent HTTP clients, memory) | [`projects/mcp-server/tests/bench_mcp.py`](https://github.com/humorouswarrior/llm-mcp/blob/main/tests/bench_mcp.py) | `python3 projects/mcp-server/tests/bench_mcp.py` | ✅ 439 calls/s stdio · 124 calls/s with 8 HTTP clients · warm search 5 ms on llama.cpp |
| 2n | **MCP server installer tests** (deploy/install.sh in a sandbox: stand-in systemctl, real `systemd-analyze verify`) | [`projects/mcp-server/tests/test_install.py`](https://github.com/humorouswarrior/llm-mcp/blob/main/tests/test_install.py) | `python3 projects/mcp-server/tests/test_install.py` | ✅ 6/6 |
| 2o | **`llm service` and the deploy preflight** (in a sandbox: stand-in systemctl / systemd-run / pgrep / curl, real `systemd-analyze verify`; a planted syntax error must fail the preflight) | [`tests/test_llm_service.py`](tests/test_llm_service.py) | `python3 tests/test_llm_service.py` | ✅ 8/8 |
| 3 | **GPU correctness** (Vulkan vs CPU) | `~/llama.cpp/build/bin/test-backend-ops` | `test-backend-ops test -b Vulkan0 -o <OP>` | ✅ 9,539/9,539 (7 ops) |
| 4 | **llama.cpp unit tests** (64 tests) | binaries: `~/llama.cpp/build/bin/test-*` · sources: `~/llama.cpp/tests/` | `ctest --test-dir ~/llama.cpp/build -j6` | ⚠️ 62/64 (2 failures unrelated, see below) |
| 5 | llama.cpp server test suite (pytest) | `~/llama.cpp/tools/server/tests/` (28 files in `unit/`) | needs `pytest`; see its `README.md` | ⏳ not run (pytest not installed) |
| 6 | Server log (loads, swaps, timings) | `~/.cache/llm/serve.log` | `tail -f ~/.cache/llm/serve.log` | — |

> ℹ️ **Not saved as scripts:** the checksum checks, endpoint checks and Claude Code end-to-end runs in [9.5](#95-one-off-verification-log) were run by hand during setup. Their results are recorded below so they can be repeated.

### 9.2 `llm test`: the automated model check

```mermaid
flowchart TD
    S(["llm test"]) --> A["GET /models<br/>pick $LLM_MODEL or the loaded model"]
    A --> B["1-token warm-up<br/>loads the model in router mode"]
    B --> C["CODING: ask for is_prime(n)"]
    C --> C2["run the code in an isolated python3 -I<br/>10 s timeout"]
    C2 --> C3{"primes below 30 correct?"}
    B --> D["TOOLS: offer get_weather<br/>ask about Mumbai"]
    D --> D2{"tool call with city = Mumbai?"}
    B --> E{"model has vision?"}
    E -- yes --> E2["send COSMIC logo image"]
    E2 --> E3{"answer contains COSMIC?"}
    E -- no --> E4["SKIP"]
    C3 & D2 & E3 --> R(["PASS / FAIL + speed per check"])
```

```fish
llm test                     # test the loaded model
LLM_MODEL=chat llm test      # test a specific model (router mode loads it)
llm test ~/Pictures/x.png    # your own image for the vision check
```

**Latest results (warm):**

```text
coder  [PASS] coding  1078 tok @ 49.1 t/s  22.4s   [PASS] tools  4.3s   [PASS] vision  7.8s   (MTP build)
fast   [PASS] coding   249 tok @ 43.8 t/s   6.0s   [PASS] tools  1.6s   [SKIP] vision
chat   [PASS] coding  1181 tok @ 40.1 t/s  29.7s   [PASS] tools  2.2s   [PASS] vision 10.4s
```

### 9.3 GPU correctness: `test-backend-ops`

This runs each GPU operation on random inputs and compares the Vulkan result with the CPU reference. These are the operations the three models depend on:

| Operation | Used for | Result |
|---|---|---|
| `MUL_MAT` | every weight multiply | ✅ 2,275 / 2,275 |
| `MUL_MAT_ID` | MoE expert selection (`coder`, `fast`) | ✅ 1,109 / 1,109 |
| `FLASH_ATTN_EXT` | attention (`-fa on`) | ✅ 5,368 / 5,368 |
| `SOFT_MAX` | attention / sampling | ✅ 214 / 214 |
| `ROPE` | position encoding | ✅ 470 / 470 |
| `GATED_DELTA_NET` | `coder`'s linear-attention layers | ✅ 43 / 43 |
| `SSM_CONV` | `coder`'s linear-attention layers | ✅ 60 / 60 |

```fish
curl -s -X POST http://127.0.0.1:8080/models/unload -d '{"model":"coder"}'   # free VRAM first
~/llama.cpp/build/bin/test-backend-ops test -b Vulkan0 -o MUL_MAT_ID         # ~45 s; repeat per op
```

### 9.4 llama.cpp unit tests: `ctest`

```fish
ctest --test-dir ~/llama.cpp/build -j6 --output-on-failure    # ~100 s
```

**62 of 64 pass.** The two failures don't affect this setup:

| Failing test | Why | Affects us? |
|---|---|---|
| `test-tokenizers-ggml-vocabs` | Needs vocabulary files stored in Git LFS; the shallow clone has only 133-byte LFS pointer files | No (test data missing) |
| `test-llama-context` | 134 of 136 architectures pass; only `deepseek4-moe` / `deepseek41-moe` fail a state-rollback check | No. `qwen35moe` (coder) and `gpt-oss` (fast) pass every applicable check; Gemma 4 isn't covered. |

### 9.5 One-off verification log

<details>
<summary><b>Setup checks</b> (run by hand, all passed)</summary>

| Check | How | Result |
|---|---|---|
| GPU visible | `llama-server --list-devices` | ✅ `Vulkan0: AMD Radeon RX 7700 XT (RADV NAVI32)` |
| Model integrity (5 files) | `sha256sum` vs Hugging Face hashes | ✅ all match |
| OpenAI endpoint | `POST /v1/chat/completions` | ✅ |
| Anthropic endpoint | `POST /v1/messages` | ✅ thinking + text blocks + usage |
| Web UI | `GET /` | ✅ HTTP 200 (gzip) |
| Prompt cache | same 7,378-token prompt twice | ✅ second run processed 4 tokens |
| Context handshake | `claude-local` reads `/props` | ✅ 200k warning gone |
| `llm claude on/off` | folder with existing settings | ✅ merged; restored exactly |
| Router config | `~/.cache/llm/presets.ini` | ✅ 3 sections; `coder` loads on startup |
| Router swapping | fast → chat → coder over `/v1/messages` | ✅ VRAM flat at 11.2 GB |
| Claude Code picker | `claude -p --model opus / sonnet / chat` | ✅ ran on coder / fast / chat |
| Copilot → server | real chat from VS Code | ✅ 8,527-token request in 22 s |
| Copilot models in router mode | `coder`, `fast`, `chat` | ✅ HTTP 200 each |
</details>

<details>
<summary><b>Claude Code end-to-end runs</b> (task: "calc.py has a bug. Fix it."; the file was checked afterwards, not the reply)</summary>

| # | Route | Folder | Edit applied? | Notes |
|---|---|---|---|---|
| 1 | `claude-local` | long scratch path | ❌ | said "Fixed", no edit |
| 2 | `claude-local` (traced) | long scratch path | ✅ | ToolSearch → find → Read → Edit, 24 s |
| 3 | `claude-local` + context fix | long scratch path | ✅ | 24 s |
| 4 | project settings | long scratch path | ❌ | described the fix only |
| 5 | same (traced) | long scratch path | ❌ | model mangled the path |
| 6–8 | project settings | `~/llm-gui-test` | ✅ ❌ ❌ | 1 applied, 1 described, 1 said "Fixed" with no edit |
| 9–11 | project settings (traced) | `~/llm-gui-test` | ✅ ✅ ✅ | #11 wrote "Fixed" before the edit |
| 12 | `llm claude on` | `~/llm-gui-test` | ✅ | confirmed it hit the local server (model name `local`, before the picker existed) |
| 13–15 | picker routing | `~/llm-picker-test` | — | opus → coder, sonnet → fast, chat → chat |
| 16–18 | `llm claude on`, **MTP coder** | `~/llm-mtp-test` | ✅ ✅ ✅ | 30 s, 29 s, 30 s total each; first prompt (9.7k tokens) read in 11.7 s |

**Totals:** 10/15 edits applied overall, 8/10 in a normal folder. The test folders were deleted afterwards.
</details>

### 9.6 Manual tests worth doing

| Model | Try this |
|---|---|
| `coder` | Ask `claude-local` to add a small feature in your repo, then check `git diff`. Paste a stack trace into the web UI. |
| `fast` | Ask one hard logic question at `reasoning_effort` low vs high, and compare answers and time. |
| `chat` | Rewrite an email formally; translate English → Hindi → English; read a photo of a receipt. |
| All | Give each the same real task from your own work. |

---

# Part 5 · Understand it

## 10. Why it's built this way

> 📘 The deep dive (memory maps, attention layouts, speed maths) is in **[HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md)**. This section is the short version.

| Decision | Why | Alternative rejected |
|---|---|---|
| **llama.cpp** | Full control of memory placement; built-in Anthropic API for Claude Code; newest models first | Ollama / LM Studio: built on llama.cpp, less control, lag behind |
| **Vulkan backend** | RADV driver already installed; no SDK; no gfx1101 workarounds | ROCm: multi-GB install, `HSA_OVERRIDE_GFX_VERSION` hacks |
| **Built from source, no root** | Current version, CPU-tuned; `sudo` needs a password | Distro package: may lack Vulkan, lags |
| **MoE models** (`coder`, `fast`) | Only ~3B weights active per token, so idle experts can live in RAM | Dense models: capped at ~12B on 12 GB |
| **`coder` at 3-bit, MTP build (14.1 GB)** | 4-bit (22 GB) would put ~13 GB in RAM; Q3_K_XL (17.2 GB) swapped and crashed the GPU driver under MTP ([8.6](#86-the-low-vram-moe-experiment)) | Q2: noticeably worse |
| **`--load-mode none` for `coder`** (the video's `--no-mmap`) | Preloads the CPU-side experts: prompt reading 2.1× faster | mmap: lighter on RAM, half the reading speed |
| **MTP speculative decoding** | Built-in draft heads; 73–85% accepted; writing +19% vs no MTP | ngram / draft-model speculation: no extra draft model needed with MTP |
| **64k context** | Claude Code's instructions alone are ~20k tokens; the KV cache is cheap for these models | 32k: too tight. 128k: slower. |
| **8-bit KV cache** | Half the memory, negligible quality loss | F16: wastes VRAM |
| **Auto-fit** | Places layers and experts by free VRAM; no hand-tuning | Manual `-ngl` / `--n-cpu-moe` |
| **Router mode** | Pick models from Claude Code / Copilot pickers | Restarting the server per model |
| **Background jobs pinned to `coder`** | No swaps while you work on `coder` | Separate background model: constant swapping |
| **Per-project `llm claude on`** | Other projects keep real Claude | Extension's own setting: machine-wide only |
| **Localhost only** | No API key on the server, so it must not be exposed | — |

**Measured and rejected:** `-ub 2048` made `coder` reading **slower** (138 vs 337 tok/s), because its bigger buffers pushed more experts off the GPU.

---

## 11. How it was set up

```mermaid
flowchart TD
    A["1 · Inspect system<br/>GPU, drivers, tools, sudo?"] --> B{"sudo without password?"}
    B -- no --> C["2 · Install build deps into ~/.local/opt<br/>CMake 4.4.4, Vulkan-Headers, SPIRV-Headers"]
    C --> D["3 · Clone llama.cpp, configure with Vulkan"]
    D --> E{"configure OK?"}
    E -- "SPIRV-Headers not found" --> E1["install SPIRV-Headers<br/>CMAKE_PREFIX_PATH"] --> D
    E -- yes --> F["4 · Build -j12"]
    F --> G{"build OK?"}
    G -- "spirv.hpp missing" --> G1["add -I…/spirv/include<br/>to C/CXX flags"] --> F
    G -- yes --> H["5 · Verify: --list-devices → Vulkan0"]
    H --> I["6 · Install Claude Code CLI<br/>official installer, reviewed first"]
    I --> J["7 · Download models<br/>check SHA-256 against Hugging Face"]
    J --> K["8 · Write bin/llm, claude-local, llm-test.py<br/>link into ~/.local/bin"]
    K --> L["9 · Tune and test<br/>context fix, image tokens, 64k for chat, router"]
    L --> M["10 · Connect Claude Code panel and Copilot"]
```

<details>
<summary><b>Exact build commands</b></summary>

```bash
# dependencies (no root)
#   CMake 4.4.4 binary → ~/.local/opt/cmake        (linked to ~/.local/bin/cmake, ctest)
#   Vulkan-Headers     → ~/.local/opt/Vulkan-Headers
#   SPIRV-Headers      → ~/.local/opt/spirv          (source in ~/.local/opt/SPIRV-Headers-src)

git clone --depth 1 https://github.com/ggml-org/llama.cpp ~/llama.cpp
cd ~/llama.cpp
cmake -B build \
  -DGGML_VULKAN=ON -DGGML_NATIVE=ON -DCMAKE_BUILD_TYPE=Release \
  -DVulkan_INCLUDE_DIR=$HOME/.local/opt/Vulkan-Headers/include \
  -DCMAKE_PREFIX_PATH=$HOME/.local/opt/spirv \
  -DCMAKE_C_FLAGS="-I$HOME/.local/opt/spirv/include" \
  -DCMAKE_CXX_FLAGS="-I$HOME/.local/opt/spirv/include"
cmake --build build --config Release -j12

curl -fsSL https://claude.ai/install.sh | bash      # Claude Code CLI → ~/.local/bin/claude
```

With root, the dependencies are one command: `sudo pacman -S --needed cmake vulkan-headers spirv-headers`. The extra `-D`/`-I` flags can then go.
</details>

| Build problem | Cause | Fix |
|---|---|---|
| `Could not find … "SPIRV-Headers"` | The Vulkan backend needs SPIRV-Headers | Installed locally + `CMAKE_PREFIX_PATH` |
| `spirv/unified1/spirv.hpp: No such file` | Package found, include path not added | `-I…/spirv/include` in C/CXX flags |

---

# Part 6 · Keep it running

## 12. Optimisation

### 12.1 Flags

Append to `llm serve <preset> …`, or edit the preset in [`bin/llm`](bin/llm) to make a change permanent.

| Flag | Effect | Advice |
|---|---|---|
| `-c N` | Context length | ≥64k for Claude Code; 16k is enough for chat and frees VRAM |
| `-ctk q8_0 -ctv q8_0` | 8-bit KV cache | On for `coder` and `chat`. For `fast` it frees ~0.8 GB (one more partial layer on the GPU). |
| `--fit-target MiB` | VRAM margin for auto-fit (default 1024) | Out-of-memory errors → `1536`. Spare VRAM → `512`. |
| `--n-cpu-moe N` | Manually keep N layers' experts on the CPU | Fine-tune `coder` / `fast` |
| `-t 6` | CPU threads | 6 physical cores; compare with the default |
| `-ub 1024` | Bigger batch | Lifts `chat`'s image budget from 512 to its full 1,120 tokens. **Slower for `coder`** (tested with 2048). |
| `--cache-ram N` | RAM for saved prompt states | **Set to 1024 by `llm`** (llama-server default: 8 GiB, too much here). Change with `LLM_CACHE_RAM=2048 llm restart`. |
| `--load-mode none` | Preload weights instead of mmap (the video's `--no-mmap`) | **On for `coder`.** 2.1× faster reading, but holds ~6.5 GB RAM. Remove it if RAM is tight. |
| `--spec-type draft-mtp` | MTP speculative decoding | **On for `coder`.** Needs a model with MTP heads (the `-MTP-GGUF` builds). |
| `--spec-draft-n-max N` | Tokens drafted per step (default 3) | Could be tuned; 3 gave a mean accepted length of ~3.4 |
| `--mlock` / `--load-mode mlock` | Keep weights out of swap | Blocked: locked-memory limit is 8 MB (`ulimit -l`); needs root to raise |
| `enable_thinking:false` / `reasoning_effort` | via `--chat-template-kwargs` | Instant replies, or think harder |

Benchmark changes:

```fish
llama-bench -m ~/models/coder/Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf -fa 1 -ngl 99 --n-cpu-moe 10,14,18
```

`pp512` is reading speed and `tg128` is writing speed.

### 12.2 System

- **Free VRAM.** Close GPU-heavy apps (browsers with hardware acceleration, games). Check with `cat /sys/class/drm/card*/device/mem_info_vram_used`.
- **Free RAM.** `coder` holds ~6.5 GB of preloaded experts in RAM, leaving ~2.4 GB free with the desktop open. Watch `free -h`.
- **Stay current.** `llm update` about weekly.

### 12.3 Upgrades, biggest win first

1. **32 GB RAM:** `coder` at 4-bit (better code); larger MoE models.
2. **16 GB+ GPU:** dense 27–32B models, and everything faster.
3. **ROCm build** alongside Vulkan: maybe faster reading. Benchmark both.

---

## 13. Maintenance

### 13.1 Updating

```fish
llm update       # llama.cpp: pull + rebuild (~2–5 min); then rerun llm test
claude update    # Claude Code CLI (the VS Code extension updates itself)
```

### 13.2 Adding a model

```mermaid
flowchart LR
    A["find a GGUF on Hugging Face"] --> B{"fits?<br/>dense ≤ 9 GB<br/>MoE ≤ 15 GB"}
    B -- no --> A
    B -- yes --> C["add a line to PRESETS<br/>in bin/llm"]
    C --> D["llm get name"]
    D --> E["llm serve<br/>router picks it up"]
    E --> F["LLM_MODEL=name llm test"]
    F --> G["optional: add to Copilot<br/>and the claude-env picker"]
```

### 13.3 Disk usage

| Path | Size |
|---|---|
| `~/models/coder` | 14 GB: the MTP model (14.1 GB) + mmproj (0.9 GB) |
| `~/models/fast` | 12 GB |
| `~/models/chat` | 6.8 GB |
| **All models** | **~33 GB** |

The files tested and rejected during the low-VRAM experiment (the old non-MTP `coder`, 13.2 GB, and the Q3_K_XL MTP model, 17.2 GB) were deleted on 2026-10-26. Re-download them from Hugging Face if you ever want to repeat [8.6](#86-the-low-vram-moe-experiment).
| `~/llama.cpp` | 672 MB |
| `~/.local/opt` | ~260 MB |

### 13.4 Uninstall

```fish
pkill llama-server
rm -rf ~/models ~/llama.cpp ~/.cache/llm ~/.cache/docchat ~/.cache/codeguide ~/.local/share/docchat-ui ~/.local/share/codeguide-ui ~/.local/share/llm-mcp ~/.local/share/applications/{docchat,codeguide}.desktop ~/.local/opt/{cmake,Vulkan-Headers,SPIRV-Headers-src,spirv}
rm ~/.local/bin/{cmake,ctest,llm,llm-doctor,git-ai-commit,qbuild,docchat,docchat-ui,codeguide,codeguide-ui,llm-mcp,claude-local,llama-server,llama-cli,llama-bench,llama-mtmd-cli}
# also: `llm claude off <dir>` in switched projects (before deleting bin/llm),
# and remove the "Local llama.cpp" group in Copilot's Manage Language Models
```

---

### 13.5 Git: this repository and the five project repositories

The setup (`bin/`, `docs/`, `tests/`, this guide) is one git repository. Each project in `projects/` is **its own repository**, linked in as a [git submodule](https://git-scm.com/book/en/v2/Git-Tools-Submodules). Each project can then be published and versioned on its own, while the folder layout stays as it is (the MCP server loads its sibling projects from `../`).

| Task | Command |
|---|---|
| Clone everything | `git clone --recurse-submodules <parent URL>` (a clone without it has empty `projects/*` folders: `git submodule update --init`) |
| Change a project | work and commit **inside** `projects/<name>/` as in any repository (`git ai-commit` works there) |
| Record that change in the parent | `git add projects/<name> && git commit -m "chore: update <name>"`: the parent stores which commit of each project it uses |
| A change across projects (e.g. codeguide + the MCP server) | commit in each project, then one parent commit that moves both pointers: that parent commit is the tested combination (`./ci.sh` first) |
| See which commits are in use | `git submodule status` (a `+` means a project has commits the parent doesn't point at yet) |
| Update after a pull | `git pull && git submodule update --init` |
| Run every test before pushing | `./ci.sh`, or once: `git config core.hooksPath .githooks` to run it on every `git push` |

**Publishing.** Nothing has been pushed. The submodule URLs in `.gitmodules` assume GitHub repositories named after the folders: `https://github.com/humorouswarrior/<folder>`. To publish:

```fish
# once per project (create the empty repository on GitHub first, e.g. with: gh repo create humorouswarrior/commit-writer --public)
cd projects/commit-writer; git remote add origin https://github.com/humorouswarrior/commit-writer.git; git push -u origin main; cd ../..
# … the same for query-builder, doc-chat, codebase-guide, mcp-server; then the parent:
git remote add origin https://github.com/humorouswarrior/llamacpp-setup.git; git push -u origin main
```

Other names? `git config -f .gitmodules submodule.projects/<folder>.url <new URL>`, then `git submodule sync` and commit `.gitmodules`.

**Commit identity.** The commits so far are by `humorouswarrior <khandelwalv971@gmail.com>`, set per repository (git had no global identity). To use another name for future commits: `git config --global user.name "Your Name"`, then `git config --unset user.name` in each repository (the parent and the five projects).

## 14. Troubleshooting

### 14.1 First step: `llm doctor`

```fish
llm doctor                      # read-only check of everything, with a fix hint for each problem
llm doctor --fix                # same, and restart the server if it's down, hung or unhealthy
llm doctor --quick              # skip the inference test (~2 s, never loads a model)
llm doctor --project ~/code/x   # also check that project's Claude Code switch
```

Script: [`bin/llm-doctor`](bin/llm-doctor), also on PATH as `llm-doctor`. Exit code: `0` all good · `1` warnings only · `2` failures.

```mermaid
flowchart LR
    S(["llm doctor"]) --> I["1 Install<br/>llama-server, llm,<br/>claude on PATH"]
    I --> G["2 GPU<br/>Vulkan device visible,<br/>no amdgpu errors in the<br/>kernel log (last hour)"]
    G --> M["3 Models<br/>all 5 GGUF files<br/>present"]
    M --> R["4 Memory<br/>RAM available,<br/>swap, VRAM"]
    R --> V["5 Server<br/>process, port owner,<br/>/health, /models,<br/>web UI, log errors"]
    V --> F["6 Inference<br/>1 short reply<br/>from the loaded model"]
    F --> C["7 Clients<br/>Copilot config,<br/>project switch"]
    C --> X{"server broken<br/>and --fix?"}
    X -- yes --> RS["llm restart"]
    X -- no --> P(["PASS / WARN / FAIL<br/>+ fix hints"])
```

What a healthy run ends with:

```text
5. Server (http://127.0.0.1:8080)
  PASS  2 llama-server process(es) (router + loaded model)
  PASS  /health answers
  PASS  models: chat=unloaded, coder=loaded, fast=unloaded
  PASS  web UI serves at http://127.0.0.1:8080
6. Inference
  PASS  coder answered "ok" in 0.4s
7. Clients
  PASS  Copilot Chat: Custom Endpoint lists coder / fast / chat
all checks passed
```

**Tested:** with the server stopped, `llm doctor` reported `FAIL llama-server is not running` with the fix, and `llm doctor --fix` restarted it (~10 s) and passed every check again.

### 14.2 Decision tree and symptom table

```mermaid
flowchart TD
    P(["Something's wrong"]) --> D["run: llm doctor"]
    D --> A{"'no llama-server'<br/>or connection refused?"}
    A -- yes --> A1["llm doctor --fix<br/>(or: llm start)"]
    A -- no --> B{"first reply very slow?"}
    B -- yes --> B1["normal: model loading 5–13 s<br/>or Claude Code's 20k-token first prompt"]
    B -- no --> C{"all replies slow,<br/>under 5 tok/s?"}
    C -- yes --> C1["swapping: free -h<br/>close apps, try -cram 2048"]
    C -- no --> D{"out of memory on load?"}
    D -- yes --> D1["close GPU apps<br/>--fit-target 1536 or smaller -c"]
    D -- no --> E{"Claude Code says 'Fixed'<br/>but nothing changed?"}
    E -- yes --> E1["known model quirk:<br/>reply 'apply it', check git diff"]
    E -- no --> F{"HTTP 400 / model not found?"}
    F -- yes --> F1["router needs model =<br/>coder, fast or chat"]
    F -- no --> G["check ~/.cache/llm/serve.log"]
```

| Symptom | Fix |
|---|---|
| `no llama-server at …` | `llm start` (or `llm doctor --fix`) |
| Server running but not answering / hung | `llm restart` |
| `llm start` says "server exited during start" | `tail -50 ~/.cache/llm/serve.log`, then `llm doctor` (usually a missing model file or no RAM) |
| Port 8080 already in use | `llm doctor` names the program holding it; stop it or use `LLM_PORT=8081 llm start` |
| Panel still uses Claude after `llm claude on` | Start a **new** conversation |
| Picker shows old labels | New conversation; settings load at session start |
| First reply after switching takes 10–30 s | The model is loading |
| `model not found` / HTTP 400 | Model must be `coder`, `fast` or `chat` |
| Claude Code can't find files | Use normal project paths |
| Short question uses the whole answer budget | Qwen is thinking: raise `max_tokens` or disable thinking |
| Small images misread | `coder` has `--image-min-tokens 1024`; for `chat`, try `-ub 1024` |
| `ErrorOutOfDeviceMemory` | Close GPU apps, lower `-c`, raise `--fit-target` |
| `vk::Queue::submit: ErrorDeviceLost` on load; kernel log says `Not enough memory for command submission` | System RAM exhausted (seen with a 17 GB model + `--load-mode none` + MTP). Close apps; use the 14 GB `coder`; or drop `--load-mode none`. The GPU recovers by itself. |
| Under 5 tok/s | System swapping: `free -h`, close apps |
| `curl …/` → `415 gzip` | Only plain curl; use `--compressed` |
| Garbage output or loops | `llm update`; check the preset's sampling settings |
| Build broke after a system update | `rm -rf ~/llama.cpp/build`, rerun the commands in [11](#11-how-it-was-set-up) |
| Background server gone after a logout / restart | It doesn't survive session end. `llm start` |
| Web UI blank or old | Hard-refresh (Ctrl-Shift-R). Conversations are in the browser, not the server. |
| Out-of-memory kills (the server or apps vanish; `journalctl -k` shows `Out of memory: Killed process`) | Since 2026-10-26, `llm start` caps the prompt cache at 1 GB (`LLM_CACHE_RAM`) and runs the server in its own systemd unit with an 11 GB limit (`LLM_MEMORY_MAX`), so only the server can be killed. If it still happens: `llm restart`, close heavy apps. |
| Other apps hit out-of-memory errors (e.g. Steam) | `coder` holds ~6.5 GB RAM. Close apps, unload it (`curl -X POST 127.0.0.1:8080/models/unload -d '{"model":"coder"}'`), or drop `--load-mode none` |

---

## 15. Reference

### 15.1 Directory hierarchy

The setup lives in **two places**: this repo (scripts and docs you edit) and a set of standard locations in your home folder (the engine, models, caches and client config the scripts manage).

```mermaid
flowchart LR
    subgraph REPO["~/Desktop/llamacpp-setup/ (this repo)"]
        R1["README.md"]
        R2["bin/ → commands"]
        R3["tests/ → checks"]
        R4["docs/ → deep dives"]
    end
    subgraph HOME["~ (home folder)"]
        H1["~/llama.cpp/<br/>engine source + build"]
        H2["~/models/<br/>GGUF weights"]
        H3["~/.cache/llm/<br/>router config + logs"]
        H4["~/.local/bin/<br/>command links"]
        H5["~/.local/opt/<br/>build tools"]
        H6["client config<br/>Copilot · Claude Code"]
    end
    R2 -- "linked into" --> H4
    R2 -- "runs" --> H1
    H1 -- "loads" --> H2
    R2 -- "writes" --> H3
    R2 -- "writes" --> H6
    R3 -- "talks to server" --> H1
```

#### This repo: `~/Desktop/llamacpp-setup/`

```text
llamacpp-setup/
├── README.md              the main guide (you are here)
├── ci.sh                  every test that needs no model, all projects (~2 min); --full adds the model and browser tests
├── .githooks/pre-push     runs ci.sh before a push (enable: git config core.hooksPath .githooks)
├── .gitignore             keeps __pycache__/, *.pyc and editor clutter out
├── .gitmodules            the five project repositories under projects/ (git submodules)
├── bin/                   COMMANDS YOU RUN, each linked into ~/.local/bin
│   ├── llm                the main command: presets, server, tests, Claude switch, updates
│   ├── llm-doctor         health check / troubleshooter (llm doctor [--fix])
│   └── claude-local       runs Claude Code against the local server
├── projects/              THINGS BUILT WITH THE LOCAL LLM (from docs/PROJECT-IDEAS.md); each one is its own git repository
│   ├── commit-writer/     project 1.1: `git ai-commit`, Conventional Commits messages from staged changes  [own git repository: submodule]
│   │   ├── README.md      what it does, how it works, test results
│   │   ├── HOW-TO-USE.md  step-by-step guide + cheat sheet
│   │   ├── git-ai-commit  the tool (Python stdlib) → ~/.local/bin/git-ai-commit
│   │   └── tests/         test_git_ai_commit.py (24 tests) · eval_commit.py (quality eval) · results/eval-results-*.json
│   ├── query-builder/     project 1.10: `qbuild`, plain English → verified regex or SQL  [own git repository: submodule]
│   │   ├── README.md      how verification works, accuracy evaluation, tests
│   │   ├── HOW-TO-USE.md  step-by-step guide (regex, SQL, reading results, scripting)
│   │   ├── qbuild         the tool (Python stdlib) → ~/.local/bin/qbuild
│   │   ├── examples/      shop.sql (schema) + shop.db (sample data) to try SQL on
│   │   └── tests/         test_qbuild.py (28 tests) · eval_qbuild.py (hidden-answer eval, standard + hard) · results/eval-results-*.json
│   ├── doc-chat/          project 2.2: `docchat` / `docchat-ui`, ask questions about PDFs (incl. scanned), docs, folders; every quote checked  [own git repository: submodule]
│   │   ├── README.md      how it works (page selection, citation check), accuracy evaluation, tests
│   │   ├── HOW-TO-USE.md  step-by-step guide (questions, chat, big documents, scripting)
│   │   ├── docchat        the tool (Python stdlib + pdftotext, tesseract for scans) → ~/.local/bin/docchat
│   │   ├── docchat-ui     web interface server → ~/.local/bin/docchat-ui (app menu: "docchat")
│   │   ├── ui/            index.html (the web page, no external libraries) · docchat.desktop · icon.svg · screenshot.png
│   │   └── tests/         test_ui.py (26 web tests) · test_docchat.py (35 tests) · eval_docchat.py (standard 38 + hard 42 questions) · fixtures.py (test documents) · results/eval-results-*.json
│   ├── codebase-guide/    project 4.8: `codeguide`, explain a codebase: map, onboarding docs, Q&A with checked file:line citations  [own git repository: submodule]
│   │   ├── README.md · HOW-TO-USE.md · HOW-IT-WORKS.md   results · step-by-step guide · internals
│   │   ├── codeguide      the tool (Python stdlib) → ~/.local/bin/codeguide
│   │   ├── codeguide-ui   web interface server → ~/.local/bin/codeguide-ui (app menu: "codeguide")
│   │   ├── ui/            index.html (the web page, no external libraries) · codeguide.desktop · icon.svg · screenshot.png
│   │   └── tests/         test_ui.py (26 web tests) · test_codeguide.py (34 tests) · eval_codeguide.py (35 questions, 3 repositories, docs checks) · fixtures.py (an invented repository) · results/eval-results-*.json
│   └── mcp-server/        project 7.1: `llm-mcp`, all the tools above as one MCP server (Claude Code and any MCP client)  [own git repository: submodule]
│       ├── README.md · HOW-TO-USE.md · HOW-IT-WORKS.md   results · step-by-step guide · internals
│       ├── llm-mcp        the server (Python stdlib; stdio + Streamable HTTP) → ~/.local/bin/llm-mcp
│       ├── DEPLOY.md · deploy/   deploying: systemd user service (install.sh), Docker (Dockerfile, compose.yaml), preflight.sh
│       └── tests/         test_mcp.py (72 tests) · test_install.py (6) · bench_mcp.py (scale / speed) · sdk_client.py (official SDK interop) · results/bench-results.json
├── tests/                 CHECKS (run through llm, never on PATH directly)
│   ├── llm-test.py        automated model test: coding, tool calling, vision (llm test)
│   ├── test_llm_service.py  tests of `llm service` and the MCP deploy preflight (sandboxed)
│   └── llm-bench.py       benchmark of one server config: speeds, MTP acceptance, RAM/VRAM (llm bench)
└── docs/                  DEEPER READING
    ├── HOW-TO-USE.md      task-by-task everyday guide (start, chat, code, switch models, fix)
    ├── HOW-IT-WORKS.md    internals: GGUF, MoE, memory placement, Vulkan, router, MTP, speed maths
    └── PROJECT-IDEAS.md   42 project ideas, sorted by whether they run on this machine
```

| Path | Type | What it is | How you use it |
|---|---|---|---|
| `README.md` | doc | Setup, usage, tests, tuning, troubleshooting, reference | Start here |
| `.gitignore` | config | Excludes Python bytecode and editor files if this folder becomes a git repo | Nothing to do |
| `bin/llm` | bash | **The main command.** Holds the `PRESETS` table (model files + flags per preset); generates the router config; starts, stops and checks the server; `llm claude on/off`; `llm update`. Finds the repo from its own location, so the links in `~/.local/bin` keep working. | `llm <subcommand>`; edit `PRESETS` to change models or flags |
| `bin/llm-doctor` | bash | 7-layer health check (install → GPU → models → memory → server → inference → clients) with fix hints; `--fix` restarts a broken server | `llm doctor` / `llm-doctor` |
| `bin/claude-local` | bash | Sets the Claude Code environment for the local server (picker rows, context size, timeouts) and runs `claude` | `claude-local` in any project |
| `tests/llm-test.py` | python | Asks the loaded model to write `is_prime` (and runs it), make a tool call, and read an image; prints PASS/FAIL + speeds | `llm test`, `LLM_MODEL=chat llm test` |
| `tests/llm-bench.py` | python | Starts a separate llama-server on port 8090 with given flags; measures load time, reading and writing speed, MTP acceptance, VRAM, RAM, swap | `llm bench <label> <gguf> [flags]` (unload the router's model first) |
| `projects/` | folder | Projects built on top of the local LLM, one folder each, with its own README and tests | `cd projects/<name>` |
| `projects/commit-writer/git-ai-commit` | python | **Project 1.1.** Reads `git diff --staged`, asks the loaded model for a Conventional Commits message, then lets you commit, edit, regenerate or cancel; can install a `prepare-commit-msg` hook | `git ai-commit` ([its README](https://github.com/humorouswarrior/commit-writer/blob/main/README.md)) |
| `projects/commit-writer/tests/test_git_ai_commit.py` | python | 24 tests (18 offline, 6 against the server) using temporary git repos; `eval_commit.py` next to it is the 26-scenario quality evaluation | `python3 projects/commit-writer/tests/test_git_ai_commit.py` |
| `projects/query-builder/qbuild` | python | **Project 1.10.** Plain English → regex or SQL, forced to JSON, then verified locally (Python `re` / SQLite) with up to 3 self-correcting retries. Databases are opened read-only; data-changing SQL is never run. | `qbuild regex "…"` / `qbuild sql "…" --db x.db` ([its README](https://github.com/humorouswarrior/query-builder/blob/main/README.md)) |
| `projects/query-builder/examples/` | data | `shop.sql` schema + `shop.db` sample database for trying SQL questions | `qbuild sql "…" --db projects/query-builder/examples/shop.db` |
| `projects/doc-chat/docchat` | python | **Project 2.2.** Extracts PDFs (OCR for scanned pages, cached in `~/.cache/docchat`), docx, HTML and text, from files or folders, page by page; reads everything (≤150k characters) or searches it (model-suggested words + BM25, second search if not found); answers in JSON with file- and page-cited quotes, then checks every quote against the document and retries if one is invented. Big summaries are done in parts. Follow-ups reuse the server's cache. | `docchat file.pdf "question"` or `docchat file.pdf` for a chat ([its README](https://github.com/humorouswarrior/doc-chat/blob/main/README.md)) |
| `projects/doc-chat/docchat-ui`, `projects/doc-chat/ui/` | python, html | **The web interface** for docchat: saved chats (`~/.local/share/docchat-ui`), drag-and-drop or path uploads, live progress, citations that open the page with the quote highlighted (text and real page image), summaries, Markdown export. Local only (127.0.0.1, per-run token). | `docchat-ui`, or **docchat** in the app menu |
| `projects/codebase-guide/codeguide` | python | **Project 4.8.** Scans a repository without the model (definitions, imports, modules, entry points, commands, a Mermaid dependency diagram); writes onboarding docs from cached per-file summaries; answers questions with `file:line` citations checked against the code; file paths and commands in the docs can only be real ones. | `codeguide map`, `codeguide docs`, `codeguide ask "…"` ([its README](https://github.com/humorouswarrior/codebase-guide/blob/main/README.md)) |
| `projects/codebase-guide/codeguide-ui`, `projects/codebase-guide/ui/` | python, html | **The web interface** for codeguide: the overview with a clickable dependency diagram drawn from the imports, a code browser with step-by-step Explain, questions whose verified citations open the code at the line, and the generated docs rendered in place. Local only (127.0.0.1, per-run token); history in `~/.local/share/codeguide-ui`. | `codeguide-ui`, or **codeguide** in the app menu |
| `projects/mcp-server/llm-mcp` | python | **Project 7.1.** The tools of this setup (codeguide, docchat, qbuild, git-ai-commit) as one Model Context Protocol server (16 tools, incl. `explain_changes` and background jobs), over stdio or Streamable HTTP. Several users: per-user keys, fair queueing, rate limits, audit log, `/metrics`, HTTPS. Model calls are queued one at a time; scans, indexes and documents are cached and refreshed when files change; every result carries its verification. | `claude mcp add --scope user llm-tools -- llm-mcp` ([its README](https://github.com/humorouswarrior/llm-mcp/blob/main/README.md)) |
| `projects/doc-chat/tests/` | python | `test_docchat.py` (unit + end-to-end), `eval_docchat.py` (standard 38 + hard 42 questions with known answers: generated handbook, the Speex/Ghostscript/WavPack/GLM manuals, a document with planted facts, a scanned PDF, 3 documents at once), `fixtures.py` (writes the test PDF/scan/docx/HTML) | `python3 projects/doc-chat/tests/test_docchat.py` |
| `projects/doc-chat/HOW-TO-USE.md`, `projects/query-builder/HOW-TO-USE.md`, `projects/commit-writer/HOW-TO-USE.md` | doc | Step-by-step guides for each project | Read before first use |
| `projects/query-builder/tests/eval_qbuild.py` | python | Accuracy evaluation with hidden answers (20 regex tasks, 15 SQL questions); writes `tests/results/eval-results-<model>.json` | `python3 projects/query-builder/tests/eval_qbuild.py --model coder` |
| `projects/query-builder/tests/test_qbuild.py` | python | 28 tests: verification logic, tests-first ranking, adaptive retries, SQL cross-check, input validation, read-only safety, end-to-end regex/SQL checked against independent answers | `python3 projects/query-builder/tests/test_qbuild.py` |
| `docs/HOW-TO-USE.md` | doc | Short everyday guide: one section per task, plus a cheat sheet | Your day-to-day reference |
| `docs/HOW-IT-WORKS.md` | doc | How every layer works, with measured numbers and diagrams | Read when curious or tuning |
| `docs/PROJECT-IDEAS.md` | doc | Things to build, from starter scripts to products, each marked ✅/🟢/🟡/🟠/❌ for this machine | Pick a project |

> ℹ️ **The folder was renamed** from `LlamaCpp setup` to `llamacpp-setup` on 2026-10-29: a space in the path had broken a systemd unit. The `~/.local/bin` links and app-menu entries point at the new name. If you open an old terminal or editor window, reopen it from `~/Desktop/llamacpp-setup`.

#### Outside the repo: home-folder locations

**Engine and build tools**

| Path | What it is | Created by | Safe to delete? |
|---|---|---|---|
| `~/llama.cpp/` | llama.cpp source checkout (commit `2280f0f`) | `git clone` during setup | Only to uninstall; `llm` needs it |
| `~/llama.cpp/build/bin/` | Compiled binaries: `llama-server`, `llama-cli`, `llama-bench`, `llama-fit-params`, `libggml-vulkan.so`, plus **51 `test-*` programs** | `cmake --build` | No (rebuild with `llm update`) |
| `~/llama.cpp/tests/` | llama.cpp's own test sources (run with `ctest --test-dir ~/llama.cpp/build`) | git clone | No |
| `~/llama.cpp/tools/server/tests/` | llama.cpp's server test suite (pytest; not run here) | git clone | No |
| `~/llama.cpp/gguf-py/` | Python GGUF reader, used to inspect model headers | git clone | No |
| `~/.local/opt/cmake/` | CMake 4.4.4 (provides `cmake`, `ctest`) | setup (no root) | Only if you install the system `cmake` |
| `~/.local/opt/Vulkan-Headers/` | Vulkan API headers, needed to (re)build llama.cpp | setup | Only if you install `vulkan-headers` via pacman |
| `~/.local/opt/spirv/`, `~/.local/opt/SPIRV-Headers-src/` | SPIRV headers (installed + source), needed to (re)build | setup | Same as above |

**Models** (~33 GB)

| Path | What it is |
|---|---|
| `~/models/coder/Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf` | `coder` weights, **MTP build** (14.1 GB) from `unsloth/Qwen3.6-35B-A3B-MTP-GGUF` |
| `~/models/coder/mmproj-F16.gguf` | `coder` vision projector (0.9 GB) |
| `~/models/fast/gpt-oss-20b-MXFP4.gguf` | `fast` weights (12.1 GB) |
| `~/models/chat/gemma-4-12b-it-Q4_K_M.gguf` | `chat` weights (7.1 GB) |
| `~/models/chat/mmproj-F16.gguf` | `chat` vision projector (0.2 GB) |

The folder name **must** match the preset name. `llm` looks for `~/models/<preset>/<file from PRESETS>`.

**Runtime state** (regenerated or appended automatically)

| Path | What it is | Notes |
|---|---|---|
| `~/.cache/llm/presets.ini` | Router config generated from `PRESETS` | Rewritten by every `llm serve` / `llm start`; don't edit by hand |
| `~/.cache/llm/serve.log` | Router + model log (loads, swaps, speeds, MTP acceptance, errors) | Overwritten on each `llm start`; `tail -f` it |
| `~/.cache/llm/bench-<label>.log` | Server log of each `llm bench` run | Safe to delete |
| `~/.cache/mesa_shader_cache/` | RADV's compiled GPU shaders (~25 MB) | Safe to delete; rebuilt on the next run (first run slightly slower) |

**Commands on PATH: `~/.local/bin/`**

| Link | Points to |
|---|---|
| `llm`, `llm-doctor`, `claude-local` | `~/Desktop/llamacpp-setup/bin/…` (this repo) |
| `git-ai-commit` | `~/Desktop/llamacpp-setup/projects/commit-writer/git-ai-commit`, which makes `git ai-commit` work |
| `qbuild` | `~/Desktop/llamacpp-setup/projects/query-builder/qbuild` |
| `docchat`, `docchat-ui` | `~/Desktop/llamacpp-setup/projects/doc-chat/…` (the app-menu entry is `~/.local/share/applications/docchat.desktop`) |
| `codeguide`, `codeguide-ui` | `~/Desktop/llamacpp-setup/projects/codebase-guide/…` (the app-menu entry is `~/.local/share/applications/codeguide.desktop`) |
| `llm-mcp` | `~/Desktop/llamacpp-setup/projects/mcp-server/llm-mcp` |
| `llama-server`, `llama-cli`, `llama-bench`, `llama-mtmd-cli` | `~/llama.cpp/build/bin/…` |
| `cmake`, `ctest` | `~/.local/opt/cmake/bin/…` |
| `claude` | Claude Code CLI (`~/.local/share/claude/versions/…`) |
| `python3.11`, `python3.12`, `python3.13` | *Not part of this setup* (pre-existing) |

**Client configuration**

| Path | What it is | Written by |
|---|---|---|
| `~/.config/Code - OSS/User/chatLanguageModels.json` | Copilot Chat's "Local llama.cpp" Custom Endpoint group (coder / fast / chat). The API key is in VS Code's secret storage, not here. | Copilot's Add Models dialog, then edited during setup |
| `~/.config/Code - OSS/User/chatLanguageModels.json.bak-*` | Backups taken before each edit (2 files) | setup; safe to delete |
| `<project>/.claude/settings.local.json` | Per-project Claude Code switch to the local models (`env` block) | `llm claude on <project>` / removed by `off` |
| `~/.claude/` | Claude Code's own settings and data, including its memory notes about this setup | Claude Code |

### 15.2 Endpoints

| What | URL |
|---|---|
| Web UI | http://127.0.0.1:8080 |
| OpenAI API | http://127.0.0.1:8080/v1 |
| Anthropic API | http://127.0.0.1:8080/v1/messages |
| Health | http://127.0.0.1:8080/health |
| Model list and status | http://127.0.0.1:8080/models |
| Load / unload | `POST /models/load`, `POST /models/unload` with `{"model":"coder"}` |
| Server info | http://127.0.0.1:8080/props?model=coder |

### 15.3 Environment variables

<details>
<summary><b>Show table</b></summary>

| Variable | Used by | Purpose |
|---|---|---|
| `LLM_HOST`, `LLM_PORT` | `llm`, `claude-local`, `llm test` | Server address (default `127.0.0.1:8080`) |
| `LLAMA_DIR`, `MODELS_DIR` | `llm` | Override `~/llama.cpp`, `~/models` |
| `LLM_MODEL` | `llm test` | Which model to test in router mode |
| `ANTHROPIC_BASE_URL`, `ANTHROPIC_AUTH_TOKEN` | Claude Code | Point at the local server |
| `ANTHROPIC_MODEL`, `ANTHROPIC_DEFAULT_{OPUS,SONNET,HAIKU}_MODEL` | Claude Code | Model per picker slot |
| `…_NAME`, `…_DESCRIPTION`, `ANTHROPIC_CUSTOM_MODEL_OPTION*` | Claude Code | Picker labels + the extra `chat` row |
| `CLAUDE_CODE_SUBAGENT_MODEL` | Claude Code | Subagents on `coder` |
| `CLAUDE_CODE_MAX_CONTEXT_TOKENS` | Claude Code | Real 64k window |
| `API_TIMEOUT_MS`, `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` | Claude Code | Long timeout; no telemetry |
</details>

### 15.4 Sources

- **llama.cpp:** [repo](https://github.com/ggml-org/llama.cpp) · [Anthropic API in llama.cpp](https://huggingface.co/blog/ggml-org/anthropic-messages-api-in-llamacpp)
- **Model cards:** [Qwen3.6-35B-A3B](https://huggingface.co/Qwen/Qwen3.6-35B-A3B) · [gpt-oss-20b](https://huggingface.co/openai/gpt-oss-20b) · [Gemma 4 12B](https://huggingface.co/google/gemma-4-12b-it) · [Gemma 4 26B-A4B](https://huggingface.co/google/gemma-4-26B-A4B-it) · [FLUX 3 klein](https://huggingface.co/black-forest-labs/flux-3-image-klein) · [Qwen-Image 2.1](https://huggingface.co/Qwen/Qwen-Image-2.1)
- **Claude Code:** [VS Code](https://code.claude.com/docs/en/vs-code) · [model config](https://code.claude.com/docs/en/model-config) · [gateway protocol](https://code.claude.com/docs/en/llm-gateway-protocol)
- **Low-VRAM MoE recipe:** [Codacus video](https://www.youtube.com/watch?v=8F_5pdcD3HY) · [written guide](https://jpmrblood.codeberg.page/2026/06/02-llama-cpp-35b-model-6gb-vram-guide/) · [GTX 1060 write-up](https://knightli.com/en/2026/06/24/gtx-1060-qwen-35b-llama-cpp-optimization-guide/) · [MTP builds](https://huggingface.co/unsloth/Qwen3.6-35B-A3B-MTP-GGUF) · llama.cpp `docs/speculative.md`
- **VS Code:** [Custom Endpoint models](https://code.visualstudio.com/docs/agent-customization/language-models) · [BYOK](https://code.visualstudio.com/blogs/2026/06/18/byok-vscode)
