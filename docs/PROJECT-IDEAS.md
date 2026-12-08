# Project Ideas for Your Local LLM

**What you can build on this machine**, from focused tools to product-scale systems. Every idea is matched to what this setup actually does well.

**Every idea here is meant to be resume-worthy:** it has a real engineering problem in it (verification, retrieval, agents, services, evaluation), not only a prompt. One-prompt wrappers and personal toys were removed on 2026-10-29 (shell explainer, clipboard rewriter, flashcards, journal, tutors, home automation and the like). The numbers of the remaining ideas didn't change, because the built projects are known by them.

> 🧭 **Companion docs:** [README.md](../README.md) explains how to run things, [HOW-IT-WORKS.md](HOW-IT-WORKS.md) explains how it works inside, and [HOW-TO-USE.md](HOW-TO-USE.md) is the everyday guide. This file is about what to build with it.

---

## Contents

| Level | What it means | Ideas |
|---|---|---|
| [**Can I build it here?**](#can-i-build-it-on-this-machine) | **Which ideas run on this machine today, and which don't** | all 45 |
| [**0 · Toolkit**](#0-your-toolkit) | What you have to build with | — |
| [**1 · Starter**](#level-1--starter-an-afternoon) | Small tools made solid by verification and evaluation (both built) | 2 |
| [**2 · Intermediate**](#level-2--intermediate-a-weekend) | Code review, documents, test generation; a weekend | 3 |
| [**3 · Advanced**](#level-3--advanced-a-few-weeks) | Agents, retrieval, multi-step pipelines; a few weeks | 8 |
| [**4 · Product**](#level-4--product-a-real-product) | Things people could use daily or pay for | 5 |
| [**5 · Moonshot**](#level-5--moonshots) | Ambitious, research-flavoured | 4 |
| [**6 · Work track**](#level-6--work-track-network-test-engineering) | Network test engineering: gNMI, OpenConfig, gNSI, TACACS+, FastAPI + Redis/RQ, Docker, Go, test planning | 12 |
| [**7 · New stack**](#level-7--new-stack-adjacent-technologies) | Each project adds one technology next to what you know: MCP, gRPC, Kubernetes, observability, Postgres + pgvector, Rust, TypeScript, event streams, durable workflows | 11 |
| [**Picking one**](#picking-a-project) | A decision chart and a suggested path | — |

**Each idea lists:**
- **Here?** whether it runs on this machine today (legend below).
- **Model:** `coder`, `fast` or `chat` (see [README 3](../README.md#3-models)).
- **Uses:** what it relies on (tools, vision, long context, …).
- **Difficulty:** ★ to ★★★★★.

---

## Can I build it on this machine?

Checked against what's actually installed (2026-10-26; the work-track tools on 2026-10-29):

- **Present:** llama-server with 3 models, Python 3.14 with `venv`/`pip` (no root needed), numpy, requests, `pdftotext`, `ffmpeg`, `sqlite3`, `git`, `docker`, `qdbus6` (KDE clipboard), `llama-finetune`.
- **Missing:** whisper.cpp, Piper TTS, an embedding model, `wl-clipboard`, `ydotool`/`xdotool`, pandas, a vector database. llama.cpp's RPC backend is not compiled in.
- **For the work track:** Docker works without `sudo` and `protoc` is installed. **Not installed:** Go, Redis, `gnmic`, `pyang`, FastAPI, Gunicorn, RQ, containerlab. None of these needs root: pip in a virtualenv, `docker run`, or a Go tarball under `~/.local/opt` (as was done for CMake).
- **Hardware:** RX 7700 XT 12 GB, 16 GB RAM, one model loaded at a time, one request at a time.

### Legend

| Status | Meaning | Count |
|---|---|---|
| ✅ **Now** | Runs today: the server + Python standard library + tools already installed | **18** |
| 🟢 **Now + pip** | Runs today after a `pip install` in a virtualenv (no root, minutes) | **4** |
| 🟡 **Add-on** | Hardware is fine; needs one extra component built or downloaded (whisper.cpp, an embedding model, a container, Go, Rust, Node…) | **18** |
| 🟠 **Prototype only** | Works for **you**; can't serve many users on this hardware (one request at a time, 64k context) | **2** |
| ❌ **Not here** | Needs root, other machines, or a different software stack | **3** |

```mermaid
pie showData
    title 45 project ideas on this machine
    "Now" : 18
    "Now + pip" : 4
    "Add-on" : 18
    "Prototype only" : 2
    "Not here" : 3
```

### ✅ Works now (18): nothing to install

| Level | Ideas |
|---|---|
| 1 · Starter | 1.1 commit writer (**built**) · 1.10 regex/SQL builder (**built**) |
| 2 · Intermediate | 2.1 code reviewer · 2.2 chat with a PDF (**built**) · 2.9 test writer |
| 3 · Advanced | 3.2 codebase Q&A (built into `codeguide ask`, no embeddings needed) · 3.3 research agent (`urllib`) · 3.5 document intake (vision + JSON) · 3.6 CI helper (`git`, `docker`) · 3.7 evaluation harness |
| 4 · Product | 4.8 codebase onboarding: **built** as [`codeguide`](https://github.com/humorouswarrior/codebase-guide/blob/main/README.md) |
| 5 · Moonshot | 5.2 multi-agent dev team: works, but slow (all agents share one model, one request at a time) |
| 6 · Work track | 6.1 test log triage · 6.3 test plan writer · 6.5 gNSI policy explainer · 6.10 flaky test detective · 6.11 defect report drafter |
| 7 · New stack | 7.1 MCP server: **built** as [`llm-mcp`](https://github.com/humorouswarrior/llm-mcp/blob/main/README.md), standard library only (no `mcp` package needed) |

### 🟢 Works now after `pip install` (4)

| Idea | Install (no root) |
|---|---|
| 3.9 Data analyst agent | `.venv/bin/pip install pandas matplotlib`; run generated code inside `docker` as the sandbox |
| 6.2 gNMI path builder | `.venv/bin/pip install pyang` + `git clone https://github.com/openconfig/public` (the OpenConfig YANG models) |
| 6.4 YANG edge-case generator | as 6.2 (+ `pytest`) |
| 7.3 gRPC front for the tools | `.venv/bin/pip install grpcio grpcio-tools` (`protoc` is installed; Go is optional) |

### 🟡 Needs one add-on (18): hardware can do it

| Idea | Missing piece | How to add it | Fits in RAM? |
|---|---|---|---|
| 3.1 Private RAG | Embedding model + vector store | `llama-server --embedding -ngl 0 --port 8081` with EmbeddingGemma-2 / bge-m3 (< 1 GB); `pip install sqlite-vec` | ⚠️ tight with `coder` loaded; easy with `chat` |
| 3.8 Offline voice assistant | Speech in + speech out | whisper.cpp + **Piper** TTS (`pip install piper-tts`) | ⚠️ with `fast` (~0.5 GB more each) |
| 4.1 Second Brain app | Embeddings + desktop shell | as 3.1, plus Tauri/Electron (Node isn't installed) | ⚠️ as above |
| 4.4 Meeting copilot | Speech-to-text | Build **whisper.cpp** (same Vulkan toolchain as llama.cpp) + `ffmpeg` (installed) | ✅ ~1.6 GB model; run it, then the LLM |
| 6.6 TACACS+ intent checker | A TACACS+ server | a `tac_plus` / `tac_plus-ng` container + `pip install tacacs_plus` (a Python client) | ✅ a few MB |
| 6.7 LLM job service | Redis | `docker run -d -p 6379:6379 redis:7` + `pip install fastapi gunicorn uvicorn rq redis` | ✅ Redis ~10 MB idle |
| 6.8 Go test companion | Go toolchain | tarball in `~/.local/opt/go` (no root), or the `golang` Docker image | ✅ |
| 6.9 Lab copilot over gNMI | A router that speaks gNMI | Nokia SR Linux (`docker pull ghcr.io/nokia/srlinux`, free, OpenConfig + gNMI) + `gnmic` or `pip install pygnmi` | ⚠️ measure with `docker stats`; pair it with `chat`/`fast` rather than `coder` |
| 6.12 Spec-to-verdict test agent | All of 6.7–6.9 | as above | ⚠️ as 6.9 |
| 7.2 Observability stack | Prometheus + Grafana | two containers; start llama-server with `--metrics` | ✅ ~0.3 GB |
| 7.4 Kubernetes deployment | kind (or k3d) + kubectl + Helm | single binaries in `~/.local/bin`; kind runs Kubernetes inside Docker | ⚠️ ~1–2 GB for the node |
| 7.5 Event-driven test pipeline | NATS JetStream | `docker run -p 4222:4222 nats -js` + `pip install nats-py` | ✅ tens of MB |
| 7.6 Hybrid retrieval | PostgreSQL + pgvector, an embedding model | `docker run pgvector/pgvector:pg17` + a small embedding model on port 8081 (as 3.1) | ⚠️ as 3.1 |
| 7.7 Rust core for search | Rust | `rustup` installs in your home folder; `pip install maturin` | ✅ |
| 7.8 TypeScript front end | Node.js | `fnm`/`nvm` in your home folder; Playwright downloads its own browser | ✅ |
| 7.9 Durable agent workflows | Temporal | `temporal server start-dev` (one binary) + `pip install temporalio` | ✅ ~0.2 GB |
| 7.10 Network change validator | Batfish | `docker run batfish/allinone` (Java) | ⚠️ several GB: use `chat` or `fast` alongside |
| 7.11 Eval regression CI | a CI runner | a GitHub Actions self-hosted runner (user-space download) + `pip install duckdb`; needs the repository in git | ✅ |

### 🟠 Prototype only (2): works for you, not for many users

| Idea | What works today | What blocks it as a real product |
|---|---|---|
| 4.2 Offline copilot for teams | You already have it: Claude Code + Copilot on local models | One request at a time; a team needs a server GPU with more VRAM and parallel slots |
| 4.3 Document processor for businesses | The full pipeline (vision → JSON → SQLite) runs today ✅ | Throughput: one document at a time, ~5–15 s each; fine for one office, not many |

### ❌ Not on this setup (3)

| Idea | Why not | What it would take |
|---|---|---|
| 5.1 Fine-tune your own model | `llama-finetune` exists but is experimental; practical LoRA training needs PyTorch + ROCm, and 12 GB VRAM limits it to ≲ 7B models | Install ROCm + PyTorch (multi-GB, may need `HSA_OVERRIDE_GFX_VERSION`), or rent a cloud GPU for training and serve the result here |
| 5.4 Local "computer use" agent | Mouse/keyboard control on KDE Wayland needs `ydotool` + `/dev/uinput` access, which needs **root** | `sudo pacman -S ydotool` + uinput permission; expect it to be slow and error-prone with a local model |
| 5.5 Distributed home AI cluster | llama.cpp was built **without RPC** (`GGML_RPC=OFF`), and there's only one PC | Rebuild with `-DGGML_RPC=ON` on this and other LAN machines |

```mermaid
flowchart LR
    subgraph Today["Runs today (22)"]
        A1["✅ 18 ideas<br/>levels 1–3 + 4.8 + 5.2<br/>+ 6.1, 6.3, 6.5, 6.10, 6.11 + 7.1"]
        A2["🟢 4 ideas<br/>pip install"]
    end
    subgraph Soon["One add-on away (18)"]
        B1["whisper.cpp → 4.4<br/>whisper + Piper → 3.8"]
        B2["embeddings → 3.1, 4.1, 7.6"]
        B5["containers: tac_plus, Redis, SR Linux,<br/>Prometheus, NATS, Batfish…<br/>→ 6.6, 6.7, 6.9, 6.12, 7.2, 7.5, 7.10"]
        B6["toolchains: Go, Rust, Node,<br/>kind, Temporal, CI runner<br/>→ 6.8, 7.4, 7.7–7.9, 7.11"]
    end
    subgraph Limits["Hardware / setup limits (5)"]
        C1["🟠 4.2, 4.3:<br/>prototype only"]
        C2["❌ 5.1, 5.4, 5.5"]
    end
```

> 💡 **The single most valuable add-on is a small embedding model.** It unlocks **3 ideas** (3.1, 4.1 and 7.6). It's under 1 GB and runs on the CPU. (3.2 and 4.8 turned out not to need one: [`codeguide`](https://github.com/humorouswarrior/codebase-guide/blob/main/HOW-IT-WORKS.md#7-why-no-embedding-model) finds the right code with keyword search plus cached file summaries.)

---

## 0. Your toolkit

### What the machine gives you

| Capability | Detail | Good for |
|---|---|---|
| **3 models, one address** | `coder` (Qwen3.6-35B, best at code, sees images), `fast` (gpt-oss-20b, quick, good at maths), `chat` (Gemma 4 12B, writing, translation, sees images) | Pick per task by setting `"model"` |
| **Speed** | ~40–50 tok/s writing, ~800–1,000 tok/s reading | Interactive apps, batch jobs |
| **Context** | 64k tokens (~150 pages of text), 128k possible | Long documents, whole small codebases |
| **Vision** | Screenshots, photos, receipts, diagrams, handwriting | Document and UI understanding |
| **Tool calling** | Structured function calls (OpenAI and Anthropic formats) | Agents, automation, "AI that does things" |
| **Structured output** | Ask for JSON, or force it with a JSON schema / grammar | Reliable data extraction |
| **APIs** | OpenAI-compatible `/v1`, Anthropic `/v1/messages` | Works with almost every AI library and tool |
| **Private and free** | Nothing leaves the machine; no per-token cost | Personal data, unlimited batch jobs |
| **Works offline** | No internet needed once running | Travel, outages, sensitive work |

### Limits to design around

| Limit | Design tip |
|---|---|
| **One model loaded at a time** (swap = 5–12 s) | Stick to one model per workflow; batch tasks by model |
| **16 GB RAM** (`coder` holds ~6.5 GB) | Keep extra services light; run embedding models on the CPU or another port only if RAM allows |
| **One request at a time** (`-np 1`) | Queue jobs. For multi-user apps, add a job queue in front. |
| **Haiku-class quality** ([README 8.4](../README.md#84-which-claude-model-is-it-equivalent-to)) | Keep tasks well scoped; validate outputs (tests, schemas, human review) |
| **No image generation yet** | Add stable-diffusion.cpp if a project needs it ([README 3.2](../README.md#32-other-recommended-models-not-installed)) |

### Starter code

**Python, standard library only** (tested on this machine):

```python
import json, urllib.request

def ask(prompt, model="fast", system="You are a helpful assistant."):
    body = {"model": model, "messages": [{"role": "system", "content": system},
                                         {"role": "user", "content": prompt}]}
    req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions",
                                 json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["choices"][0]["message"]["content"]

print(ask("Give me a git commit message for: fixed off-by-one in pagination. One line."))
# → Fix off-by-one error in pagination.
```

**With the `openai` package** (`pip install openai` in a virtualenv). Every OpenAI-based tutorial then works by changing two lines:

```python
from openai import OpenAI
client = OpenAI(base_url="http://127.0.0.1:8080/v1", api_key="local")
reply = client.chat.completions.create(model="coder", messages=[{"role": "user", "content": "Hi"}])
```

**Shell:**

```fish
curl -s http://127.0.0.1:8080/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"fast","messages":[{"role":"user","content":"Hello"}]}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["choices"][0]["message"]["content"])'
```

> 💡 **Tips that apply to every project**
> - **Speed:** for quick tasks on `coder`, add `"chat_template_kwargs": {"enable_thinking": false}`, so it answers without thinking first.
> - **Reliable data:** add `"response_format": {"type": "json_object"}` when you need JSON back.

---

## Level 1 · Starter (an afternoon)

Small tools, made resume-worthy by what's around the prompt: every output is verified, and each has a quality evaluation with known answers. Both are built.

| # | Here? | Idea | What it does | Model | Uses | Difficulty |
|---|---|---|---|---|---|---|
| 1.1 | ✅ **built** | **Commit message writer** | `git diff --staged` → a conventional commit message. **Built:** [`projects/commit-writer/`](https://github.com/humorouswarrior/commit-writer/blob/main/README.md), run as `git ai-commit`. | `fast` | text | ★ |
| 1.10 | ✅ **built** | **Regex / SQL builder** | Plain English → a regex or SQL query, plus test cases. **Built:** [`projects/query-builder/`](https://github.com/humorouswarrior/query-builder/blob/main/README.md), run as `qbuild`, with every answer verified locally. | `coder` | text | ★ |

> 🎯 **Recommended first project: 1.1, the commit message writer.** It's ~20 lines on top of the starter code, and you'll use it every day.
> ✅ **Done:** it's built in [`projects/commit-writer/`](https://github.com/humorouswarrior/commit-writer/blob/main/README.md). Stage changes and run `git ai-commit`. It has 24 passing tests, scores 52/52 on a 26-scenario quality evaluation, and takes ~2 s per message.
> ✅ **Also built: 1.10, the regex/SQL builder,** in [`projects/query-builder/`](https://github.com/humorouswarrior/query-builder/blob/main/README.md). Run `qbuild regex "…"` or `qbuild sql "…" --db file.db`. It has 28 passing tests and a hidden-answer accuracy evaluation: SQL 74/75 across models with no confidently-wrong answers, standard regex 80–85%.
> ✅ **Also built: 2.2, chat with a PDF / document,** in [`projects/doc-chat/`](https://github.com/humorouswarrior/doc-chat/blob/main/README.md). Run `docchat file.pdf "question"` or `docchat file.pdf` for a chat, or **`docchat-ui` for a browser interface** (saved chats, drag and drop, click a citation to see the quote highlighted on the page). It handles several files or whole folders, scanned PDFs (automatic OCR) and documents of any size (searched, or summarised in parts). It has 35 passing tests and an 80-question evaluation: 29/29 on the standard set with every model, 33/37 on the hard set with `coder` (up from 25/37), no made-up answers with `coder`, and every quote verified against the document.

---

## Level 2 · Intermediate (a weekend)

Now add **long documents, a review loop, and generated code that must pass before it's kept**.

| # | Here? | Idea | What it does | Model | Uses | Difficulty |
|---|---|---|---|---|---|---|
| 2.1 | ✅ | **Pre-commit code reviewer** | A git hook reviews the staged diff for bugs, secrets and style; blocks on severe issues | `coder` | long context, JSON | ★★ |
| 2.2 | ✅ **built** | **Chat with a PDF / document** | `pdftotext` a manual or paper (fits in 64k) → ask questions with page citations. **Built:** [`projects/doc-chat/`](https://github.com/humorouswarrior/doc-chat/blob/main/README.md), run as `docchat`; every quote is checked against the document. | `chat` | long context | ★★ |
| 2.9 | ✅ | **Test writer** | Point it at a Python/JS module → generates unit tests, runs them, keeps the passing ones | `coder` | code, loop | ★★★ |

**Pattern: tool calling (3.8, 6.9).** The model never runs anything itself. It asks your code to, and your code decides what's allowed:

```mermaid
sequenceDiagram
    participant U as You
    participant A as Your script
    participant L as Local LLM (fast)
    participant S as System
    U->>A: "Is my disk filling up?"
    A->>L: question + tool list [disk_usage, memory, service_status]
    L-->>A: tool call: disk_usage()
    A->>S: df -h (allow-listed command)
    S-->>A: output
    A->>L: tool result
    L-->>A: "/home is 42% full, you're fine"
    A-->>U: answer
```

> 🔒 **Safety rule for every tool-using project:** allow-list commands, never let the model build shell strings, and ask for confirmation before anything that writes or deletes.

---

## Level 3 · Advanced (a few weeks)

**Agents, retrieval (RAG), multi-step pipelines, and evaluation.**

| # | Here? | Idea | What it does | Model | Uses | Difficulty |
|---|---|---|---|---|---|---|
| 3.1 | 🟡 | **Private knowledge base (RAG)** | Index your notes, docs and PDFs; ask questions across all of them with sources. *Needs an embedding model.* | `chat` + embeddings | retrieval | ★★★ |
| 3.2 | ✅ **built** | **Codebase Q&A** | "Where is auth handled? What calls `pay()`?" over a whole repo, with file:line answers. **Built** into [`codeguide ask` / `chat`](https://github.com/humorouswarrior/codebase-guide/blob/main/README.md), without an embedding model. | `coder` + embeddings | retrieval, long context | ★★★ |
| 3.3 | ✅ | **Personal research agent** | Topic → plans searches → reads pages (allow-listed fetch) → writes a cited report | `coder` | tools, multi-step | ★★★★ |
| 3.5 | ✅ | **Document intake pipeline** | Folder watcher: invoices, IDs and forms (scans/photos) → validated JSON → spreadsheet/database | `coder` | vision + JSON schema | ★★★ |
| 3.6 | ✅ | **Self-healing CI helper** | When tests fail, the agent reads the failure, proposes a patch on a branch, re-runs tests, opens a PR draft | `coder` | tools, loop | ★★★★ |
| 3.7 | ✅ | **Model evaluation harness** | Your own benchmark: 50 real tasks from your work, graded automatically. Compare models and settings. | all three | batch, scoring | ★★★ |
| 3.8 | 🟡 | **Voice assistant (offline)** | Wake word → whisper.cpp → LLM with tools → Piper TTS; controls your PC and answers questions. *Needs whisper.cpp + Piper.* | `fast` | tools + speech | ★★★★ |
| 3.9 | 🟢 | **Data analyst agent** | Load a CSV → the LLM writes pandas code → runs it in a sandbox → explains results with charts. *`pip install pandas`; Docker as the sandbox.* | `coder` | code exec, loop | ★★★★ |

**Pattern: private RAG (3.1; 3.2 is built without embeddings as `codeguide`):**

```mermaid
flowchart LR
    subgraph Index["Indexing (once, then on file change)"]
        D["your files<br/>notes · PDFs · code"] --> C["split into chunks"]
        C --> E["embedding model<br/>(small, CPU or port 8081)"]
        E --> V[("vector store<br/>SQLite + sqlite-vec / Chroma")]
    end
    subgraph Ask["Answering"]
        Q["question"] --> QE["embed question"]
        QE --> V
        V --> K["top-k relevant chunks"]
        K --> L["chat / coder<br/>answer using ONLY these chunks,<br/>cite sources"]
        L --> A["answer + citations"]
    end
```

> 💡 **RAM budget for RAG:** with `coder` holding ~6.5 GB, run a small embedding model (EmbeddingGemma-2 or bge-m3, < 1 GB) on the **CPU** (`llama-server --embedding -ngl 0 --port 8081`). It's slower to index but leaves the GPU alone. With `chat` (fully on the GPU, no RAM held), there's more headroom.

**Pattern: agent loop (3.3, 3.6, 3.9):**

```mermaid
flowchart TD
    G(["goal"]) --> P["plan next step"]
    P --> T{"tool needed?"}
    T -- yes --> X["run tool<br/>(sandboxed, allow-listed)"]
    X --> O["observe result"]
    O --> C{"goal met?<br/>tests pass?"}
    T -- no --> C
    C -- no, steps left --> P
    C -- yes --> R(["result + log"])
    C -- step limit hit --> H(["stop, ask a human"])
```

> ⚠️ **Local models need guard rails in agent loops.** Your tests showed occasional premature "done" claims ([README 8.2](../README.md#82-reliability)). Always verify with real checks (tests pass, file changed, schema valid), never the model's own word, and cap the number of steps.

---

## Level 4 · Product (a real product)

Things people could **use daily or pay for**. Their selling point is that the AI is **private, offline and free to run**.

### 4.1 "Second Brain" desktop app ★★★★
> 🟡 **Here?** Needs an embedding model + a desktop shell (Tauri/Electron; Node isn't installed).

**Pitch:** an Obsidian/Notion-style notes app where AI search, summaries, links between ideas and "what did I decide about X?" all run locally.
- **Model:** `chat` + embeddings · **Uses:** RAG, long context
- **Stack:** Tauri or Electron + SQLite + sqlite-vec + this server
- **Edge:** journals, health notes and work secrets never touch a cloud.

### 4.2 Offline coding copilot for regulated teams ★★★★
> 🟠 **Here?** Prototype only: you already use it yourself (Claude Code + Copilot locally); serving a team needs bigger, parallel hardware.

**Pitch:** autocomplete, chat, review and test generation for companies that can't send code to the cloud (finance, defence, healthcare).
- **Model:** `coder` (+ a small FIM model for tab completion) · **Uses:** tools, long context
- **Stack:** a VS Code extension, or Continue/Copilot Custom Endpoint pointed at a team server
- **Edge:** your setup already does this for one user; the product is packaging, an admin panel and a GPU server per team.

### 4.3 Private document processor for small businesses ★★★★
> 🟠 **Here?** Prototype only: the whole pipeline runs today ✅; one document at a time limits it to a single office.

**Pitch:** drop invoices, receipts, bank statements and contracts into a folder and get clean spreadsheets, due-date reminders and anomaly flags.
- **Model:** `coder` / `chat` · **Uses:** vision, JSON schema, batch
- **Edge:** accountants and clinics can't upload client documents to random SaaS.

```mermaid
flowchart LR
    I["📥 watched folder<br/>/ email inbox"] --> O["vision model<br/>reads document"]
    O --> S["JSON schema<br/>validation"]
    S -- invalid --> R["retry / human review queue"]
    S -- valid --> DB[("SQLite / Postgres")]
    DB --> X["Excel export"]
    DB --> N["reminders<br/>(due dates)"]
    DB --> F["anomaly flags<br/>(duplicates, odd amounts)"]
```

### 4.4 Local meeting copilot ★★★★
> 🟡 **Here?** Needs whisper.cpp for transcription; everything else runs today.

**Pitch:** records meetings and calls, then produces transcripts, summaries, action items and a searchable archive, all on-device.
- **Model:** `chat` + whisper.cpp · **Uses:** long context, RAG
- **Edge:** "your meetings never leave your laptop" is a strong promise; cloud notetakers are a privacy concern for many companies.

### 4.8 "Explain my codebase" onboarding tool ★★★★
> ✅ **Built:** [`projects/codebase-guide/`](https://github.com/humorouswarrior/codebase-guide/blob/main/README.md), run as `codeguide`. It turned out **not to need an embedding model**: keyword search over code, file paths and cached file summaries found the right file for all 29 evaluation questions and 8/8 paraphrased ones, with no extra memory. On the 35-question evaluation `coder` scored 27/29, with 6/6 "not found" for questions the code can't answer, 0 made-up answers, and 0 invented names in the generated docs.

**Pitch:** point it at a repo and get an architecture map, module guides and a Q&A bot for new developers.
- **Model:** `coder` · **Uses:** RAG over code, diagrams (Mermaid output), long context
- **Edge:** companies are reluctant to upload proprietary repos.

---

## Level 5 · Moonshots

Ambitious, research-flavoured projects that push this hardware.

| # | Here? | Idea | Why it's hard | Why it's interesting |
|---|---|---|---|---|
| 5.1 | ❌ | **Fine-tune your own specialist** | LoRA fine-tuning a small model (e.g. Qwen3.5-4B) on your own data needs careful dataset work; 12 GB VRAM allows small models only | A model that writes exactly in your style or knows your domain, served from the same setup |
| 5.2 | ✅ slow | **Multi-agent dev team** | Planner + coder + reviewer + tester agents coordinating on one GPU (one model, different roles) | Push local models past their single-shot limits through review loops |
| 5.4 | ❌ needs root | **Local "computer use" agent** | Screenshot → vision model → mouse/keyboard actions; needs fast vision and careful safety | Automate GUI apps that have no API |
| 5.5 | ❌ | **Distributed home AI cluster** | llama.cpp's RPC backend can split a model across several PCs on your LAN | Run models bigger than any one of your machines could hold |

---

## Level 6 · Work track: network test engineering

Ideas that sit where **this setup** meets **the day job**: integration testing of router software for data-centre networks. They use the same technologies as the job (Python and Go test automation; gNMI, OpenConfig, gNSI and TACACS+; FastAPI, Gunicorn, Redis and RQ; Docker), and they reuse what's already built here:
- **docchat's quote check:** a claim is kept only if its quoted text is really in the source;
- **qbuild's verify-then-retry loop:** an output is tested against something real before you see it;
- **codeguide's tricks:** fields restricted to real values (JSON-schema enums), and names checked against the source.

That matters more at work than anywhere. **A test tool that invents a gNMI path or a log line is worse than no tool**, because a wrong verdict costs a day of debugging or ships a bug.

> 🔐 **Build these with public stand-ins, not your employer's material.** Everything below has a free public equivalent:
> - [OpenConfig YANG models](https://github.com/openconfig/public) and [gNSI](https://github.com/openconfig/gnsi) definitions;
> - [featureprofiles](https://github.com/openconfig/featureprofiles), real Go integration tests written with Ondatra;
> - [Nokia SR Linux](https://learn.srlinux.dev/) as a containerised router that speaks gNMI and OpenConfig;
> - a `tac_plus` container, and [RFC 8907](https://www.rfc-editor.org/rfc/rfc8907) (TACACS+) as a spec.
>
> Check your company's policy before pointing any of it at internal code, logs or devices. The local model is the right shape for that later, because nothing leaves the machine.

| # | Here? | Idea | What it does | Model | Uses | Difficulty |
|---|---|---|---|---|---|---|
| 6.1 | ✅ | **Test log triage** | A failed run (pytest / JUnit XML + device logs) → each failure classified as *product bug · test bug · infra · flaky suspect*, with the log lines that show it, checked to exist | `fast` / `coder` | long context, JSON schema | ★★ |
| 6.2 | 🟢 | **gNMI path builder** | "interface counters for Ethernet1" → the OpenConfig path, the gNMI `Get`/`Subscribe` request, and an example `Set` payload. The path is picked only from paths that exist in the YANG models | `coder` | retrieval, enums | ★★ |
| 6.3 | ✅ | **Test plan writer** | A feature spec, RFC or design doc → a test plan (functional, integration, negative, edge, scale, security). Each case is traced to a quoted requirement, and a coverage table lists the requirements with no test | `coder` / `chat` | long context, verified quotes | ★★★ |
| 6.4 | 🟢 | **YANG edge-case generator** | Boundary and negative values derived from YANG types without the model (ranges, lengths, patterns, enums, leafrefs, `mandatory`, `max-elements`). The model adds semantic cases and writes `pytest.mark.parametrize` tables, each with its expected accept/reject | `coder` | code, deterministic + LLM | ★★★ |
| 6.5 | ✅ | **gNSI policy explainer & diff** | A gNSI authz (or pathz) policy → "who may call which RPC / path" in plain words, a diff between two versions ("`noc` loses gNMI `Set`"), and an allow + deny test for every rule. A small evaluator checks the explanation | `coder` | JSON, deterministic check | ★★★ |
| 6.6 | 🟡 | **TACACS+ intent checker** | Policy in English ("NOC is read-only: `show` yes, `configure` no") → an expected *user × command → permit/deny* matrix. Real authorization requests go to a `tac_plus` container, and mismatches are reported, plus negative cases (wrong secret, server down) | `coder` | JSON schema, tools | ★★★ |
| 6.7 | 🟡 | **LLM job service (your work stack)** | FastAPI + Gunicorn in front, Redis + RQ behind, in Docker Compose. One API for every tool built here (commit writer, docchat, qbuild, codeguide, 6.1–6.6), with queued jobs, progress, cached results, retries and timeouts | any | queueing, caching | ★★★ |
| 6.8 | 🟡 | **Go test companion** | `codeguide` on featureprofiles ("which test covers `ON_CHANGE` subscriptions for interface counters?"), plus a Go test writer that shows nothing until `go vet` and `go build` pass | `coder` | code, verify loop | ★★★ |
| 6.9 | 🟡 | **Lab copilot over gNMI** | "Which interfaces on `leaf1` are down, and since when?" → read-only gNMI tool calls to an SR Linux container. A `Set` needs a dry-run diff and your confirmation | `fast` / `coder` | **tool calling** | ★★★★ |
| 6.10 | ✅ | **Flaky test detective** | Every run's JUnit XML goes into SQLite. Statistics flag the flaky tests without the model (mixed verdicts on one build, timing spread). The model compares logs of a passing and a failing run and suggests a cause | `coder` | SQL, long context | ★★★ |
| 6.11 | ✅ | **Defect report drafter** | A failed test → a bug report draft: steps to reproduce (from the test code via `codeguide explain`), expected vs actual, state diff before/after, quoted log lines, and a suggested severity. You edit it before filing | `coder` | long context, verified quotes | ★★ |
| 6.12 | 🟡 | **Spec-to-verdict test agent** | 6.3 plan → 6.4 cases → generated tests → run on SR Linux through 6.7 → 6.1 triage → 6.11 bug drafts, with a human approval between each step | `coder` | agents, everything | ★★★★★ |

### How they connect to what's built

```mermaid
flowchart LR
    subgraph Built["Built here"]
        DC["docchat<br/><small>verified quotes</small>"]
        QB["qbuild<br/><small>verify, then retry</small>"]
        CG["codeguide<br/><small>enums · name check</small>"]
        CW["git ai-commit"]
    end
    subgraph Work["Level 6"]
        T1["6.1 log triage"]
        T2["6.2 gNMI paths"]
        T3["6.3 test plans"]
        T4["6.4 YANG edge cases"]
        T5["6.5 gNSI policies"]
        T6["6.6 TACACS+"]
        T8["6.8 Go tests"]
        T9["6.9 lab copilot"]
        T10["6.10 flaky tests"]
        T11["6.11 bug drafts"]
    end
    SVC["6.7 job service<br/><small>FastAPI · Gunicorn · Redis · RQ</small>"]
    DC --> T3
    DC --> T1
    DC --> T11
    QB --> T2
    QB --> T4
    CG --> T8
    CG --> T11
    T2 --> T4
    T2 --> T9
    T1 --> T10
    T1 --> T11
    Built --> SVC
    Work --> SVC
    SVC --> AG["6.12 spec → verdict agent"]
```

### The ideas in more detail

**6.1 Test log triage** ★★
- **Input:** JUnit XML (or pytest's `--junitxml`) plus the device and test logs of each failure.
- **Output:** a table of failures with category, one-line cause, and 1–3 quoted log lines. The category is a JSON-schema enum, so the model can't invent a fifth kind.
- **Checks:** every quote must be found in the logs (docchat's matcher). An unverified claim is shown as such.
- **Edge cases:** huge logs (keep the lines around the failure plus a search, as docchat does); a single infrastructure cause behind 40 failures, grouped as one.
- **Builds on:** docchat (its loader and quote matcher). It feeds 6.10 and 6.11.

**6.2 gNMI path builder** ★★ (the `qbuild` of gNMI)
- **How:** `pyang -f tree` turns the OpenConfig models into a list of real paths with their descriptions. A keyword search (codeguide's) picks ~200 candidates, and the model may only choose among them (an enum), so an invented path is impossible.
- **Output:** the path with its keys (`/interfaces/interface[name=Ethernet1]/state/counters`), a `gnmic` command, and the JSON for a `Get`, `Subscribe` (sample vs `ON_CHANGE`) or `Set`.
- **Checks:** a `Set` value is validated against the leaf's YANG type. With a lab target (6.9), the request is actually run.
- **Evaluation:** 40 English requests with known paths, scored like qbuild.

**6.3 Test plan writer** ★★★
- **Input:** a spec PDF / Markdown (the docchat loader), e.g. RFC 8907 for TACACS+, or an OpenConfig model's documentation.
- **Output:** test cases with ID, category, preconditions, steps, expected result, and the **quoted requirement** it covers (verified). It also gives a **coverage table**: the requirements (MUST/SHOULD sentences, found without the model) that no case covers yet.
- **Exports:** Markdown and CSV for a test-management tool.
- **Why it's credible:** the plan is traceable to the spec line by line, and the gaps list is computed, not claimed.

**6.4 YANG edge-case generator** ★★★
- **Without the model:** for each leaf, generate boundary values: `min−1, min, max, max+1` for ranges and lengths; a string that breaks the `pattern`; an unknown enum value; a leafref to a missing key; omitting a `mandatory` leaf; one entry more than `max-elements`. Each gets an expected *accept / reject*.
- **With the model:** semantic negatives the types can't express ("sub-interface MTU larger than its parent", "delete an interface that a VLAN still references"), each labelled as the model's suggestion.
- **Output:** `pytest` parametrize tables that drive gNMI `Set` + `Get` against a target.

**6.5 gNSI policy explainer & diff** ★★★
- **A tiny evaluator** (~100 lines) implements the policy semantics: allow/deny rules and the principals, users and groups they match, for RPC methods (authz) or gNMI paths (pathz).
- **The model** writes the plain-language explanation and the diff summary. Each "X may / may not do Y" sentence is a structured claim, checked against the evaluator before display.
- **Tests:** for every rule, one call that must be allowed and one that must be denied, plus the default-deny case.

**6.6 TACACS+ intent checker** ★★★
- **Lab:** a `tac_plus` container, with the Python `tacacs_plus` client sending authentication, authorization and accounting requests.
- **Flow:** English policy → expected matrix (a JSON schema; users and commands come from the server config, as enums) → real requests → **mismatch report**.
- **Negative and edge cases:** wrong shared secret, unknown user, a command with arguments that a prefix rule shouldn't match, the server unreachable (timeout behaviour), accounting start/stop pairing.

**6.7 LLM job service: the hub** ★★★
- **Stack (exactly the work one):** FastAPI behind Gunicorn (Uvicorn workers), Redis for the cache, RQ for jobs, one `docker compose up`.
- **Why it fits this machine:** llama-server answers one request at a time, so **one RQ worker on the `llm` queue** turns that limit into a design. Requests queue instead of colliding, an `interactive` queue jumps ahead of `batch`, and results are cached in Redis by a hash of the input and model (a rerun is instant, like codeguide's summaries).
- **Endpoints:** `POST /jobs/{tool}`, `GET /jobs/{id}` (status, progress), server-sent events for progress, `DELETE` to cancel.
- **Test it as you would at work:**
  - functional tests;
  - negative tests: bad payloads, unknown tool, oversize input;
  - edge cases: the LLM server down, a worker killed mid-job, Redis restarted, a duplicate submit;
  - a small load test.

**6.8 Go test companion** ★★★
- **Read:** `codeguide` already parses Go. Point it at featureprofiles for "which test covers…", "what does this Ondatra helper do", and onboarding docs for the test tree.
- **Write:** "a test that checks interface admin-status round-trips over gNMI" → a Go test in the repository's own style (retrieved examples). It is shown only after `gofmt`, `go vet` and `go build ./...` pass, with up to three repair rounds, as in qbuild.
- **Bonus:** it's also a real-world Go evaluation for `codeguide` (today's evaluation is Python, bash and Markdown).

**6.9 Lab copilot over gNMI** ★★★★
- **Tools:** `gnmi_get(path)`, `gnmi_subscribe_once(path)`, and `capabilities()`. Paths come from 6.2's validated list.
- **Safety:** `gnmi_set` is off by default. When enabled, it shows a dry-run diff (current vs proposed) and waits for **y** (the tool-calling safety rule in Level 2).
- **Answers** quote the returned values with their paths and timestamps, so "Ethernet3 has been down since 14:02" is traceable to a response.

**6.10 Flaky test detective** ★★★
- **Without the model:** SQLite over every run computes the failure rate, mixed verdicts on the same build, duration spread, and "fails only after test X" (order dependence).
- **With the model:** given one passing and one failing log of the same test, the first divergence and a likely cause: a timing race, state leaked from an earlier test, the device not converged yet, or the infrastructure. Each cause is backed by quoted lines.
- **Output:** a weekly "top flaky tests" report.

**6.11 Defect report drafter** ★★
- **Gathers:** the test's code (`codeguide explain` for the steps), the failure (6.1), gNMI state snapshots before and after (a JSON diff, without the model), the build and topology.
- **Writes:** title, environment, steps to reproduce, expected vs actual, logs (verified quotes), and suggested severity and component. It's always a draft for you to edit; it never files anything itself.

**6.12 Spec-to-verdict test agent** ★★★★★
- **The whole chain, one human gate per step:** approve the plan → approve the cases → review the generated tests → let them run (through 6.7 on SR Linux) → read the triage → edit the bug drafts.
- **Why it's a moonshot:** local models need every step verified (tests compile, quotes exist, paths are real, verdicts come from the device). That's exactly what 6.1–6.11 build, one piece at a time.

### Suggested order

```mermaid
flowchart LR
    S1["Weekend 1<br/>6.1 log triage<br/>(reuses docchat)"] --> S2["Weekend 2<br/>6.2 gNMI paths<br/>(reuses qbuild)"]
    S2 --> S3["Weeks 2–3<br/>6.7 job service<br/>(FastAPI · Redis · RQ)"]
    S3 --> S4["Weeks 4–5<br/>6.3 plans + 6.4 edge cases"]
    S4 --> S5["Then: 6.9 lab copilot<br/>→ 6.12 agent"]
```

> 🎯 **Recommended first: 6.1 test log triage.** It needs nothing new, it's useful from day one with any pytest suite, and it reuses docchat's verified quotes directly. Next, **6.7** gives every later tool a home, built with the same FastAPI / Redis / RQ stack as at work.

---

## Level 7 · New stack: adjacent technologies

Each project adds **one technology you don't use yet**, chosen to sit right next to what you already know:
- gRPC and protobuf, which gNMI is built on;
- Kubernetes, the next step after Docker;
- Prometheus and Grafana, for services you already run;
- Postgres, next to Redis;
- Rust and TypeScript, next to Python and Go.

They aren't tied to the job, but most of them build on what's here: the tools in `projects/`, the evaluations, and the 6.7 job service. That gives each one a **measured result** to put on a resume rather than "I tried X".

| # | Here? | Idea | What you build | New technology | Builds on | Difficulty |
|---|---|---|---|---|---|---|
| 7.1 | ✅ **built** | **MCP server for your tools** | `codeguide`, `docchat`, `qbuild` and `git ai-commit` exposed as Model Context Protocol tools, so Claude Code (already running on these local models) and other MCP clients can call them. **Built:** [`projects/mcp-server/`](https://github.com/humorouswarrior/llm-mcp/blob/main/README.md), run as `llm-mcp` | **MCP** (JSON-RPC over stdio / HTTP) | every built tool | ★★★ |
| 7.2 | 🟡 | **Observability for the LLM stack** | Dashboards and alerts for tokens/s, queue depth, cache hit rate, per-tool latency and **verification failure rate**, with traces that follow one job from API to model and back | **Prometheus, Grafana, OpenTelemetry** | llama-server's `--metrics`, 6.7 | ★★★ |
| 7.3 | 🟢 | **gRPC front for the tools** | A `.proto` API for the tools with server-streaming answers, a Python server, a Go client, and mutual TLS | **gRPC, protobuf, mTLS** (gNMI's own transport) | 6.7, 6.8 | ★★★ |
| 7.4 | 🟡 | **Kubernetes deployment** | The 6.7 service on a local cluster: a Helm chart, health and readiness probes, a Redis StatefulSet, workers autoscaled on queue length, rolling upgrades without lost jobs. llama-server stays on the host (the GPU) | **Kubernetes (kind), Helm, KEDA** | 6.7 | ★★★★ |
| 7.5 | 🟡 | **Event-driven test pipeline** | Test results published as events; triage, flaky detection and notifications are independent consumers that can be replayed from the stream. Compared against the RQ version | **NATS JetStream** (streams, consumers, replay) | 6.1, 6.10 | ★★★ |
| 7.6 | 🟡 | **Hybrid retrieval, measured** | docchat and codeguide search moved to Postgres: full-text (BM25-like) + pgvector embeddings, fused. Scored on the **existing** 80-question and 35-question evaluations against today's keyword search | **PostgreSQL, pgvector**, an embedding model | docchat, codeguide, their evals | ★★★ |
| 7.7 | 🟡 | **Rust core for search** | The BM25 index and the quote matcher that docchat and codeguide share, rewritten in Rust and called from Python, with identical results (the same tests pass) and a benchmark | **Rust, PyO3, maturin** | docchat, codeguide | ★★★ |
| 7.8 | 🟡 | **TypeScript front end** | One web app for every tool, over the 6.7 API: live progress over WebSockets, typed API client generated from FastAPI's OpenAPI schema, end-to-end tests | **TypeScript, React (or Svelte), Playwright** | 6.7, the two web UIs | ★★★ |
| 7.9 | 🟡 | **Durable agent workflows** | The 6.12 agent as a Temporal workflow: each step an activity with retries; human approvals as signals; survives a crash or reboot mid-run and resumes where it stopped | **Temporal** | 6.12 | ★★★★ |
| 7.10 | 🟡 | **Network change validator** | A change request in plain English → a config diff (the model) → **Batfish** checks it before anything is applied: reachability, ACL and BGP-session invariants, before vs after | **Batfish** (network configuration analysis) | 6.2, 6.9 | ★★★★ |
| 7.11 | 🟡 | **Eval regression CI** | Every change to a tool runs its tests and evaluation on a self-hosted runner (this machine, the GPU); scores go into DuckDB; a drop beyond the measured run-to-run variance fails the check | **GitHub Actions** (self-hosted runner), **DuckDB** | all `eval_*.py` | ★★★ |

### The ideas in more detail

**7.1 MCP server for your tools** ★★★ (✅ **built**: [`projects/mcp-server/`](https://github.com/humorouswarrior/llm-mcp/blob/main/README.md))
- **Built as** `llm-mcp`: 12 tools (`codebase_*`, `documents_*`, `regex_build`, `sql_build`, `commit_message`, `llm_status`), each returning its verification status. Standard library only, over stdio and Streamable HTTP.
- **New skills it took:** the protocol and its revisions; scheduling one GPU slot for many callers (a bounded queue, cancellation, progress notifications); caches with change detection; the HTTP transport's sessions and security.
- **Measured result:** 50/50 tests through the real transports (including robustness against a stuck LLM server and hostile input), the official MCP SDK as the client, and Claude Code end to end. 439 searches/s on llama.cpp over stdio, 124/s with 8 HTTP clients. The first benchmark (15/s) led to a 13× faster search in codeguide itself.

**7.2 Observability for the LLM stack** ★★★
- **Build:** start llama-server with `--metrics` for Prometheus. Instrument the 6.7 service: request counters and latency histograms per tool, RQ queue length, cache hits, and *verification failed / retried* counters. Add Grafana dashboards, two alerts (queue stuck, error rate) and OpenTelemetry traces across API → worker → model.
- **Why it's resume-worthy:** "verification failure rate" is a quality metric for AI output that ordinary monitoring doesn't have.

**7.3 gRPC front for the tools** ★★★
- **Build:** a `codeguide.proto` / `docchat.proto` with a unary `Ask` and a server-streaming `AskStream` (progress, then the answer). It has a Python server, a Go client, mutual TLS with your own small CA, deadlines, cancellation, and error codes mapped from the tools' errors.
- **Why it fits you:** it's the same machinery as gNMI and gNSI (gRPC, protobuf, certificates), seen from the server side.

**7.4 Kubernetes deployment** ★★★★
- **Build:** a kind cluster in Docker running the API (Deployment), workers (Deployment), and Redis (StatefulSet with a volume). It uses a Helm chart with values per environment, liveness and readiness probes, and a KEDA scaler on the Redis queue length.
- **Honest constraint:** model work stays on **one** worker, because llama-server has one slot. Autoscaling applies to the API and to CPU-only jobs (scanning, indexing). Saying so, with numbers, is the interesting part.
- **Tests:** kill a worker pod mid-job (the job is retried, not lost), do a rolling upgrade under load, restart Redis.

**7.5 Event-driven test pipeline** ★★★
- **Build:** a `tests.results` stream receives one event per test run. The 6.1 triage, 6.10 flaky statistics and a notifier are separate durable consumers. Adding a new consumer replays history: run a new triage prompt over last month's failures.
- **Compare:** the same pipeline on RQ (6.7) versus streams, covering ordering, replay, back-pressure and failure handling. Write up when each fits.

**7.6 Hybrid retrieval, measured** ★★★
- **Build:** chunks in Postgres with a `tsvector` column (full-text) and a `vector` column (pgvector, from a small embedding model on port 8081), with results fused by reciprocal rank.
- **The point:** this setup already has strict evaluations. Run docchat's hard set and codeguide's 35 questions with keyword search, embeddings and hybrid search, and report recall and accuracy. codeguide found keyword search enough on small repositories; this tests where that stops being true, with numbers.

**7.7 Rust core for search** ★★★
- **Build:** a Rust crate with the tokenizer (identifier splitting, stemming), BM25 and the quote matcher, exposed to Python through PyO3 and built with maturin.
- **Proof:** docchat's and codeguide's existing test suites pass unchanged against the Rust version. A benchmark shows index time and memory on llama.cpp (3,215 files) and on the Ghostscript manual (477 pages).

**7.8 TypeScript front end** ★★★
- **Build:** one app (React or Svelte) for docchat, codeguide, qbuild and triage over the 6.7 API. Its typed client is generated from the service's OpenAPI schema, and progress arrives over WebSockets.
- **Tests:** Playwright end-to-end tests, replacing the hand-written browser driver (the DevTools client in the current UI tests), plus visual snapshots in light and dark themes.

**7.9 Durable agent workflows** ★★★★
- **Build:** 6.12's steps (plan, cases, tests, run, triage, bug drafts) as Temporal activities with timeouts and retries. Your approvals arrive as **signals**, and the workflow's state can be queried from a small UI.
- **Show it:** reboot the machine halfway through a run, and the workflow resumes at the step it was on, with the earlier steps' results intact.

**7.10 Network change validator** ★★★★
- **Build:** a lab topology's configs (SR Linux, or the example networks that come with Batfish) plus a request such as "let the 10.2.0.0/16 servers reach the monitoring host". The model proposes a config diff. Batfish computes before vs after: which flows now pass or fail, BGP sessions up or down, unused ACL lines.
- **Rule:** the model proposes and Batfish decides. A change that breaks an invariant goes back to the model with Batfish's finding, up to three rounds, as in qbuild.
- **Memory:** Batfish is a Java service that needs several GB; pair it with `chat` or `fast`, not `coder`.

**7.11 Eval regression CI** ★★★
- **Build:** put the setup in git, register this machine as a self-hosted GitHub Actions runner, and add a workflow that runs the unit tests on every push and the evaluations of the tools whose code changed. Results go into DuckDB, with a small report per run.
- **The gate:** a score drop counts only if it's bigger than the measured run-to-run variance (±2–3 tasks for qbuild, for example). That's the statistical honesty the evaluations here already practise, made automatic.

### What each adds to a resume

| Technology | Project | One-line result to aim for |
|---|---|---|
| MCP | 7.1 | "exposed 4 verified local-LLM tools to coding agents over MCP" |
| Prometheus / Grafana / OpenTelemetry | 7.2 | "instrumented an LLM job service, including an output-verification failure rate" |
| gRPC / protobuf / mTLS | 7.3 | "streaming gRPC API with mutual TLS, Python server, Go client" |
| Kubernetes / Helm / KEDA | 7.4 | "Helm-deployed queue service; no job lost when worker pods are killed" |
| NATS JetStream | 7.5 | "replayable event pipeline for test results, compared against Redis Queue" |
| PostgreSQL / pgvector | 7.6 | "measured hybrid retrieval against keyword search on 115 known-answer questions" |
| Rust / PyO3 | 7.7 | "Rust search core, drop-in for Python, N× faster at equal results" |
| TypeScript / Playwright | 7.8 | "typed front end generated from the OpenAPI schema, end-to-end tested" |
| Temporal | 7.9 | "crash-safe multi-step agent with human approval signals" |
| Batfish | 7.10 | "LLM-proposed network changes verified for reachability before applying" |
| GitHub Actions / DuckDB | 7.11 | "GPU evaluation CI with variance-aware regression gating" |

> ✅ **7.1 is built:** [`projects/mcp-server/`](https://github.com/humorouswarrior/llm-mcp/blob/main/README.md). `claude mcp add --scope user llm-tools -- llm-mcp` gives Claude Code all 11 tools plus a status tool. 50/50 tests, including the official MCP SDK as the client and a fault-injection suite (a stuck LLM server, hostile input, broken tools); 439 searches/s on llama.cpp over stdio. Building it also made codeguide's search 13× faster.
> 🎯 **Next: 7.2 or 7.6**, depending on whether you'd rather go towards infrastructure or towards retrieval.

---

## Picking a project

```mermaid
flowchart TD
    S(["What do you want?"]) --> A{"Learn the basics?"}
    A -- yes --> L1["Level 1<br/>start with 1.1 commit writer"]
    A -- no --> B{"Save time on<br/>your own work?"}
    B -- "coding" --> L2a["2.1 code reviewer → 3.2 codebase Q&A"]
    B -- "documents" --> L2b["3.5 doc pipeline → 4.3 document processor"]
    B -- "knowledge" --> L2c["2.2 chat with PDF → 3.1 private RAG"]
    B -- "my job: network testing" --> L6["Level 6<br/>start with 6.1 log triage"]
    B -- "learn a new stack" --> L7["Level 7<br/>start with 7.1 MCP server"]
    B -- no --> C{"Build something<br/>others would use?"}
    C -- yes --> L4["Level 4<br/>pick one with a privacy story"]
    C -- no --> L5["Level 5<br/>for the challenge"]
```

### Suggested learning path

```mermaid
flowchart LR
    W1["Week 1<br/>1.1 commit writer<br/>1.10 regex/SQL builder"] --> W2["Week 2<br/>6.9 lab copilot or 3.8<br/>(learn tools + safety)"]
    W2 --> W3["Weeks 3–4<br/>3.1 private RAG<br/>(learn embeddings)"]
    W3 --> W4["Weeks 5–8<br/>3.3 research agent<br/>(learn agent loops + eval)"]
    W4 --> P["Then: a Level 4 product<br/>combining all four skills"]
```

| Skill | Learned in | Unlocks |
|---|---|---|
| Prompting + API basics | Level 1 | everything |
| Structured output (JSON / schemas) | 1.10, 3.5, 6.2 | pipelines, products |
| Tool calling + safety | 3.8, 6.9, 7.1 | agents, automation |
| Retrieval (embeddings + vector DB) | 3.1 | knowledge products |
| Agent loops + verification | 3.3, 3.6 | autonomous workflows |
| Evaluation | 3.7 | knowing whether a change actually helped |
| Verified outputs for testing work | 6.1, 6.2, 6.5 | tools you can trust with a test verdict |
| Queues and services (FastAPI, Redis, RQ) | 6.7 | sharing one local model between many tools |
| Deploying and operating services | 7.2, 7.4 | running it like production: metrics, alerts, rollouts |

### Choosing the model per project

| If your project needs… | Use | Why |
|---|---|---|
| Code generation, editing, agents | `coder` | Best coding scores; reliable tool calls; ~50 tok/s with MTP |
| Speed on simple text tasks, maths | `fast` | Quickest to answer; adjustable reasoning |
| Writing, translation, chat, photos | `chat` | Strong multilingual, fully on GPU, loads in ~5 s |
| Reading screenshots of code or UI | `coder` | Vision + code knowledge together |
| Batch jobs over thousands of items | `fast` or `chat` | Pick one and keep it loaded; avoid swapping |

---

> 🚀 **Next step:** pick one idea, run `llm start`, and build it with the starter code above. If something breaks, `llm doctor` tells you what. When a project needs image generation, speech or embeddings, see [README 3.2](../README.md#32-other-recommended-models-not-installed) for the models to add.
