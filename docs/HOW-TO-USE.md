# How to Use Your Local LLM

**A step-by-step guide for everyday use.** Each section is one task: what to type, what you'll see, and what to do if it doesn't work.

> 📚 **Other docs:** [README](../README.md) is the full reference (setup, tests, tuning, file map). [HOW-IT-WORKS](HOW-IT-WORKS.md) explains the internals. [PROJECT-IDEAS](PROJECT-IDEAS.md) has things to build.

---

## Contents

| # | Task |
|---|---|
| 1 | [Start the server](#1-start-the-server) |
| 2 | [Chat in the browser](#2-chat-in-the-browser) |
| 3 | [Code with Claude Code in the terminal](#3-code-with-claude-code-in-the-terminal) |
| 4 | [Code with the Claude Code panel in VS Code](#4-code-with-the-claude-code-panel-in-vs-code) |
| 5 | [Use Copilot Chat with local models](#5-use-copilot-chat-with-local-models) |
| 6 | [Choose the right model](#6-choose-the-right-model) |
| 7 | [Use the models from your own scripts](#7-use-the-models-from-your-own-scripts) |
| 8 | [Check that everything works](#8-check-that-everything-works) |
| 9 | [Fix problems](#9-fix-problems) |
| 10 | [Stop the server and free memory](#10-stop-the-server-and-free-memory) |
| 11 | [Keep it up to date](#11-keep-it-up-to-date) |
| 12 | [Cheat sheet](#12-cheat-sheet) |

---

## A typical day

```mermaid
flowchart LR
    A(["log in"]) --> B["llm start<br/>~10 s"]
    B --> C{"what now?"}
    C -- "code" --> D["claude-local<br/>or VS Code panel"]
    C -- "chat" --> E["browser<br/>127.0.0.1:8080"]
    C -- "VS Code chat" --> F["Copilot →<br/>(local · …) model"]
    D & E & F --> G{"problem?"}
    G -- yes --> H["llm doctor --fix"]
    G -- no --> I(["done → llm stop<br/>(or leave it running)"])
    H --> C
```

---

## 1. Start the server

Everything else needs the server running. It **doesn't survive a logout or reboot**, so do this once per session.

```fish
llm start
```

You'll see dots while the default model (`coder`) loads, then the status:

```text
starting (log: ~/.cache/llm/serve.log) ......... ready
server:  running, router mode (all models)
  chat   unloaded
  coder  loaded
  fast   unloaded
VRAM:    11318 MiB used of 12272 · RAM: 5084 MiB available · swap used: 1683 MiB
web UI:  http://127.0.0.1:8080   ·   OpenAI API: http://127.0.0.1:8080/v1   ·   Anthropic API: http://127.0.0.1:8080/v1/messages
```

| Want to… | Command |
|---|---|
| Check later whether it's running | `llm status` |
| Watch what it's doing | `tail -f ~/.cache/llm/serve.log` |
| See it in the foreground instead | `llm serve` (Ctrl-C stops it) |

> ❓ **"already running"?** Fine, it's up. **"server exited during start"?** Run `llm doctor` ([section 9](#9-fix-problems)).

---

## 2. Chat in the browser

1. Start the server ([section 1](#1-start-the-server)).
2. Open **http://127.0.0.1:8080**.
3. Pick a model at the top: `coder`, `fast` or `chat`. A different model takes 5–12 s to load the first time.
4. Type and send.

| To… | Do this |
|---|---|
| Ask about an image | Click the paperclip or drag the image in (works with `coder` and `chat`) |
| Ask about a PDF or text file | Attach it the same way |
| See how the model reasoned | Expand the thinking block above the answer |
| Retry or change your question | Regenerate, or edit your message (older versions are kept as branches) |
| Set a system prompt / temperature | Gear icon → Settings |
| Keep a conversation | Export it. Chats are stored **in this browser only**, so clearing site data deletes them. |

---

## 3. Code with Claude Code in the terminal

```fish
cd ~/code/my-project
claude-local
```

Use it exactly like normal `claude`. `claude-local` points it at your local server for **this session only**; plain `claude` still uses Anthropic's models.

**What to expect:**
- **First message:** ~12 s while it reads Claude Code's instructions. After that, a small edit takes ~30 s.
- **Switching models:** type `/model` and pick a "(local · …)" row ([section 6](#6-choose-the-right-model)).
- **One-shot questions:** `claude-local -p "explain what main.py does"`.

> ⚠️ **Check its edits.** The local model sometimes says "Fixed" without changing anything (about 2 in 10 times in testing). If no diff appears, reply **"apply it"**, and check with `git diff`.

---

## 4. Code with the Claude Code panel in VS Code

**One-time per project:** switch the project to local models.

```fish
llm claude on ~/code/my-project
```

**Then:**
1. Open the folder in VS Code.
2. Start a **new** Claude conversation in the panel. Existing ones keep their old settings.
3. Type `/model` and pick a row:

| Row | Model | Use for |
|---|---|---|
| **Qwen3.6 35B (local · coder)** (default) | `coder` | Real coding work |
| **gpt-oss-20b (local · fast)** | `fast` | Quick questions, scripts |
| **Gemma 4 12B (local · chat)** | `chat` | Explanations, docs, images |
| Qwen3.6 35B (local · background tasks) | `coder` | Ignore. Claude Code uses it internally. |

**Back to real Claude:**

```fish
llm claude off ~/code/my-project
```

Then start a new conversation.

> 💡 **Is a project switched?** Run `llm doctor --project ~/code/my-project`. Also add `.claude/settings.local.json` to the project's `.gitignore`.

---

## 5. Use Copilot Chat with local models

Already configured on this machine.

1. Make sure the server is running (`llm status`).
2. Open Copilot Chat in VS Code.
3. In the model picker, choose **Qwen3.6 35B (local · coder)**, **gpt-oss-20b (local · fast)** or **Gemma 4 12B (local · chat)**.
4. Chat, or use Agent mode. All three support tools.

| Note | |
|---|---|
| Models don't appear | Reload the window (Ctrl-Shift-P → *Developer: Reload Window*) |
| Images | Work with `coder` and `chat`, not `fast` |
| Tab completions | Copilot can't use local models for these, only for chat |
| Set it up again from scratch | [README 6](../README.md#6-copilot-chat) |

---

## 6. Choose the right model

```mermaid
flowchart TD
    Q(["your task"]) --> A{"editing code<br/>in a repo?"}
    A -- yes --> C["coder"]
    A -- no --> B{"has an image?"}
    B -- "code / UI screenshot" --> C
    B -- "photo / document" --> H["chat"]
    B -- no --> D{"need it fast,<br/>or maths?"}
    D -- yes --> F["fast"]
    D -- no --> H
```

| Model | Strength | Writing speed | Sees images | Loads in |
|---|---|---|---|---|
| `coder` | Coding, agents, debugging | ~50 tok/s | ✅ | ~10 s |
| `fast` | Quick answers, maths, scripts | ~44 tok/s | ❌ | ~11 s |
| `chat` | Writing, translation, photos | ~40 tok/s | ✅ | ~5 s |

**How switching works:** only one model fits in memory, so picking another one unloads the current model and loads the new one. The **first** reply after a switch waits 5–12 s; after that it's full speed. Stick with one model for a stretch of work to avoid waiting.

**Make a model think harder or faster** (restart the server with one model):

```fish
llm stop; llm serve fast --chat-template-kwargs '{"reasoning_effort":"high"}'   # fast: think harder
llm stop; llm serve coder --chat-template-kwargs '{"enable_thinking":false}'    # coder: answer instantly
```

Run `llm start` afterwards to go back to the normal all-models mode.

---

## 7. Use the models from your own scripts

The server speaks the **OpenAI API** at `http://127.0.0.1:8080/v1`, so most AI libraries and tools work. Set `model` to `coder`, `fast` or `chat`. Any API key is accepted.

**Python, no extra packages:**

```python
import json, urllib.request

def ask(prompt, model="fast"):
    body = {"model": model, "messages": [{"role": "user", "content": prompt}]}
    req = urllib.request.Request("http://127.0.0.1:8080/v1/chat/completions",
                                 json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)["choices"][0]["message"]["content"]

print(ask("Write a one-line git commit message for: fixed pagination bug"))
```

**Terminal:**

```fish
curl -s http://127.0.0.1:8080/v1/chat/completions -H 'Content-Type: application/json' \
  -d '{"model":"chat","messages":[{"role":"user","content":"Hello"}]}'
```

**Other apps** (Open WebUI, Aider, Continue, LangChain, the `openai` SDK): base URL `http://127.0.0.1:8080/v1`, API key `local`.

> 💡 **Tips**
> - **JSON back:** add `"response_format": {"type": "json_object"}`.
> - **Faster replies from `coder`:** add `"chat_template_kwargs": {"enable_thinking": false}`.
> - **Project ideas:** see [PROJECT-IDEAS](PROJECT-IDEAS.md).

---

## 8. Check that everything works

| Check | Command | Takes | Good result |
|---|---|---|---|
| Quick health | `llm doctor --quick` | ~2 s | `all checks passed` |
| Full health (includes a test reply) | `llm doctor` | ~5 s | `all checks passed` |
| Model quality check | `llm test` | ~40 s | 3 × `[PASS]` (coding, tool calling, vision) |
| Test a specific model | `LLM_MODEL=chat llm test` | ~40 s | `[PASS]` lines |
| Speed benchmark | `llm bench <label> <file.gguf> [flags]` | ~1 min | see [README 9](../README.md#9-tests) |

---

## 9. Fix problems

**Step 1, always:**

```fish
llm doctor
```

It checks the install, GPU, model files, memory, server, a test reply and client settings, and prints a **→ fix** under anything wrong.

**Step 2, if it says the server is broken:**

```fish
llm doctor --fix      # restarts the server automatically
```

**Common situations:**

| What you see | What to do |
|---|---|
| "no llama-server" / connection refused | `llm start` |
| Server running but not answering | `llm restart` |
| First reply takes 10–30 s | Normal: a model is loading |
| Everything slow (under 5 tok/s) | RAM is full: close apps, run `free -h`. `coder` holds ~6.5 GB. |
| Other apps crash with out-of-memory | Unload the model: `curl -X POST 127.0.0.1:8080/models/unload -d '{"model":"coder"}'` |
| Claude Code says "Fixed" but nothing changed | Reply "apply it"; check `git diff` |
| VS Code panel still uses real Claude | Start a **new** conversation after `llm claude on` |
| Server gone after a reboot | Expected: `llm start` |
| Anything else | `tail -100 ~/.cache/llm/serve.log`, and the full table in [README 14](../README.md#14-troubleshooting) |

---

## 10. Stop the server and free memory

| Want to… | Command | Frees |
|---|---|---|
| Stop everything | `llm stop` | GPU + ~6.5 GB RAM |
| Keep the server, free the GPU and RAM | `curl -X POST 127.0.0.1:8080/models/unload -d '{"model":"coder"}'` | Same; the next request reloads the model |
| Restart cleanly | `llm restart` | — |

> 💡 **Gaming or heavy work?** Run `llm stop` first. The model holds most of the GPU and a big chunk of RAM.

---

## 11. Keep it up to date

```fish
llm update       # pull + rebuild llama.cpp (~2–5 min)
llm restart      # load the new build
llm test         # confirm it still works
claude update    # update the Claude Code CLI
```

**Add another model:** add a line to `PRESETS` in [`bin/llm`](../bin/llm), then:

```fish
llm get <name>
llm restart
LLM_MODEL=<name> llm test
```

Details are in [README 13.2](../README.md#132-adding-a-model).

---

## 12. Cheat sheet

```text
START / STOP                     USE                                   CHECK / FIX
llm start      start (bg)        http://127.0.0.1:8080  browser chat   llm status        quick look
llm stop       stop              claude-local           Claude Code    llm doctor        health check
llm restart    restart           llm claude on <dir>    VS Code panel  llm doctor --fix  auto-restart
llm serve      foreground        llm claude off <dir>   back to Claude llm test          model check
                                 /model                 switch model   tail -f ~/.cache/llm/serve.log

MODELS                           SCRIPTS                               MAINTAIN
coder  code · images · ~50 t/s   base URL  http://127.0.0.1:8080/v1    llm update   rebuild llama.cpp
fast   quick · maths · ~44 t/s   model     coder | fast | chat         llm list     installed models
chat   writing · photos · ~40    api key   anything                    llm get <p>  download a preset
```
