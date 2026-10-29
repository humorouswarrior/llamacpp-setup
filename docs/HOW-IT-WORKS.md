# How this llama.cpp setup works

**The machinery behind [README.md](../README.md):** what's inside the model files, how text is generated, where each model lives in memory, how the GPU is driven, how a request travels from Claude Code or Copilot to the model and back, and why the speeds are what they are.

> 📏 **Every number here was measured or read on this machine** (2026-10-25), unless it's marked *estimate*.
> - **Architecture:** GGUF file headers.
> - **Memory placement:** `llama-fit-params`.
> - **Timings:** server log and test runs.
> - **Correctness:** llama.cpp's own test suites.
>
> [Section 15](#15-check-it-yourself) shows how to reproduce each fact.

---

## Contents

| | |
|---|---|
| **The big picture** | [1. Overview](#1-overview) |
| **The model** | [2. Model files (GGUF)](#2-model-files-gguf) · [3. How text is generated](#3-how-text-is-generated) · [4. Mixture-of-experts](#4-mixture-of-experts) · [5. Attention and the KV cache](#5-attention-and-the-kv-cache) |
| **The machine** | [6. Memory placement](#6-memory-placement) · [7. GPU backend](#7-gpu-backend) |
| **The server** | [8. Inside llama-server](#8-inside-llama-server) · [9. Router mode](#9-router-mode) · [10. Vision](#10-vision) |
| **The glue** | [11. Helper scripts](#11-helper-scripts) · [12. Claude Code and Copilot](#12-claude-code-and-copilot) · [13. A request, end to end](#13-a-request-end-to-end) |
| **The numbers** | [14. Why the speeds are what they are](#14-why-the-speeds-are-what-they-are) · [15. Check it yourself](#15-check-it-yourself) |
| **Reference** | [16. Files and processes](#16-files-and-processes) · [17. Glossary](#17-glossary) |

---

## 1. Overview

```mermaid
flowchart TD
    subgraph C["Clients"]
        CC["Claude Code<br/>POST /v1/messages"]
        CP["Copilot Chat<br/>POST /v1/chat/completions"]
        WB["Web UI · scripts · llm test"]
    end
    subgraph R["Router · llama-server :8080 · ~12 MB RAM"]
        RT{"model in request?<br/>coder / fast / chat"}
        SW["stop current child<br/>spawn requested one<br/>5–13 s"]
    end
    subgraph I["Model instance · llama-server on a random port"]
        TPL["chat template<br/>+ tokenizer"]
        LOOP["prefill → decode loop"]
        PAR["parse thinking + tool calls"]
    end
    subgraph H["Hardware"]
        GPU["RX 7700 XT · Vulkan<br/>attention · KV cache · most layers"]
        CPU["i5-12400F · RAM<br/>overflow MoE experts"]
    end
    CC & CP & WB --> RT
    RT -- "not loaded" --> SW --> TPL
    RT -- "loaded" --> TPL
    TPL --> LOOP --> PAR
    LOOP <--> GPU
    LOOP <--> CPU
    PAR -- "streamed back (SSE)" --> C
```

**Four ideas carry the design:**

| # | Idea | Section |
|---|---|---|
| 1 | Models are **compressed to 2–4 bits per weight** in GGUF files | [2](#2-model-files-gguf) |
| 2 | **MoE models touch only a small fraction of their weights per token**, so idle experts can wait in RAM | [4](#4-mixture-of-experts) |
| 3 | **Auto-fit** decides per model what goes on the GPU vs the CPU, given the VRAM actually free | [6](#6-memory-placement) |
| 4 | A **router** swaps models on demand behind one address | [9](#9-router-mode) |
| 5 | For `coder`, **preloaded experts + MTP speculative decoding** turn per-token overhead into multi-token steps: ~50 tok/s writing, ~930 tok/s reading | [6.4](#64-loading-mmap-vs-preload---load-mode), [8.4](#84-mtp-speculative-decoding-coder) |

---

## 2. Model files (GGUF)

A **GGUF** file is one self-contained model:

```mermaid
flowchart LR
    G["model.gguf"] --> M["Metadata<br/>architecture · layer counts · experts<br/>tokenizer vocabulary · chat template (Jinja)"]
    G --> T["Tensors<br/>weight matrices, each in a format:<br/>F32 · Q6_K · IQ3_XXS · MXFP4 …"]
```

### 2.1 The three models, from their headers

| | `coder` | `fast` | `chat` |
|---|---|---|---|
| Model | Qwen3.6-35B-A3B | gpt-oss-20b | Gemma-4-12B-It |
| Architecture | `qwen35moe` | `gpt-oss` | `gemma4` |
| Layers | 40 + **1 MTP layer** (`nextn_predict_layers = 1`, block 40) | 24 | 48 |
| File used | `UD-IQ3_XXS` from the **MTP** repo (14.1 GB) | `MXFP4` | `Q4_K_M` |
| Hidden size | 2,048 | 2,880 | 3,840 |
| Kind | **MoE**: 256 experts, **8 used** + 1 shared | **MoE**: 32 experts, **4 used** | **Dense** |
| Attention | **Hybrid**: 10 full + 30 linear (Gated DeltaNet) | Alternating: 128-token window / full | 40 local (1,024 window) + 8 global |
| Query / KV heads | 16 / 2 | 64 / 8 | 16 / 8 local, 16 / **1** global |
| Trained context | 262,144 | 131,072 | 262,144 |
| Context used here | 65,536 | 65,536 | 65,536 |
| Vocabulary | 248,320 | 201,088 | 262,144 |

### 2.2 Quantization: fitting 35B weights in 12.3 GiB

At 16 bits per weight, 35B parameters would need ~70 GB. Quantized formats store small blocks of weights with a shared scale factor:

| Format family | Examples | Bits per weight | Idea |
|---|---|---|---|
| **K-quants** | `Q4_K`, `Q6_K` | ~4.5 / ~6.6 | Blocks of 32 inside super-blocks of 256, with per-block scales |
| **I-quants** | `IQ2_S`, `IQ3_XXS`, `IQ4_XS` | ~2.5–4.3 | Weights as indices into a lattice "codebook"; best quality at very low bit rates |
| **MXFP4** | gpt-oss experts | ~4.25 | 4-bit floats; 32 share one 8-bit exponent (gpt-oss was trained this way) |
| **Q8_0 / F16 / F32** | small or sensitive tensors | 8.5 / 16 / 32 | Near-lossless |

**Where each file spends its bytes** (measured from the tensor list):

```text
coder  (12.29 GiB + 0.8 GiB MTP layer in the MTP build = 13.1 GiB / 14.1 GB on disk)
                    ████████████████████████████████████████░░░░░░░  experts 84% · IQ2_S / IQ3_XXS / IQ4_XS
                    attention 6.4% · embeddings 6.3% · linear-attn 1.7% · shared expert 0.8%   (all Q6_K)

fast   (11.27 GiB)  ████████████████████████████████████████░░░░░░░  experts 84% · MXFP4
                    embeddings/output 10.2% · attention 5.6%                                     (Q8_0)

chat   ( 6.62 GiB)  ██████████████████████████████████░░░░░░░░░░░░░  feed-forward 72% · Q4_K / Q6_K
                    attention 19.6% · embeddings 8.0%
```

> 💡 **That's what "UD" (Unsloth Dynamic) means.** The bulk (experts) is squeezed to 2–3 bits, while the small parts that every token touches stay at 6-bit. The name says IQ3_XXS, but most expert tensors are actually IQ2_S.

**Vision projectors** (`mmproj-F16.gguf`, 0.84 GiB for Qwen, 0.16 GiB for Gemma) are separate files kept at 16-bit.

---

## 3. How text is generated

### 3.1 The pipeline

```mermaid
flowchart LR
    A["your message"] --> B["chat template<br/>roles · system prompt · tools"]
    B --> C["tokenizer<br/>text → token ids"]
    C --> D["embedding<br/>id → vector"]
    D --> E["N layers<br/>attention + FFN/MoE"]
    E --> F["output head<br/>score per vocab token"]
    F --> G["sampler<br/>temp · top-k · top-p · min-p"]
    G --> H["next token"]
    H -- "append and repeat<br/>until end-of-turn" --> D
```

### 3.2 Two phases with different bottlenecks

```mermaid
flowchart LR
    subgraph P["PREFILL (reading the prompt)"]
        P1["all prompt tokens at once<br/>batches of 512"] --> P2["big matrix × matrix<br/>bottleneck: COMPUTE"]
    end
    subgraph D["DECODE (writing the answer)"]
        D1["one token per step"] --> D2["read every active weight<br/>for one token of math<br/>bottleneck: MEMORY BANDWIDTH"]
    end
    P --> D
```

| | `coder` (MTP, preloaded) | `fast` | `chat` |
|---|---|---|---|
| Prefill (reading) | 830–950 tok/s | 819 tok/s | 988 tok/s |
| Decode (writing) | ~50 tok/s | 44 tok/s | 40 tok/s |

So Claude Code's ~10k-token opening prompt takes ~12 s to read on `coder`, while the answer streams at reading pace ([section 14](#14-why-the-speeds-are-what-they-are) has the maths).

### 3.3 Sampling

Settings come from each model card and live in the preset:

| Knob | Meaning | `coder` | `fast` | `chat` |
|---|---|---|---|---|
| temperature | randomness | 0.6 | 1.0 | 1.0 |
| top-k | keep the k likeliest tokens | 20 | off | 64 |
| top-p | keep the smallest set covering p | 0.95 | 1.0 | 0.95 |
| min-p | drop tokens far below the best | 0 | — | — |

### 3.4 Thinking

All three models can reason before answering. llama-server separates the reasoning from the answer (`--reasoning-format auto`):

```mermaid
flowchart LR
    M["model output stream"] --> S{"llama-server parser"}
    S -- "reasoning part" --> R1["OpenAI: reasoning_content<br/>Anthropic: thinking block"]
    S -- "answer part" --> R2["content / text block"]
    S -- "tool call" --> R3["tool_calls / tool_use block"]
```

- **Qwen3.6** thinks by default. Before writing `is_prime` it thought for ~4k characters.
- **gpt-oss** has `reasoning_effort` low / medium / high.

---

## 4. Mixture-of-experts

A dense layer's feed-forward block is one big network that every token uses. An **MoE** layer splits it into many small experts, plus a tiny router that picks a few per token:

```mermaid
flowchart LR
    T["token vector"] --> RT["router<br/>(ffn_gate_inp)<br/>scores all experts"]
    RT --> TOP["top 8 of 256"]
    TOP --> E1["expert 17"] & E2["expert 94"] & E3["… 6 more"]
    T --> SH["shared expert<br/>(always on)"]
    E1 & E2 & E3 & SH --> SUM["weighted sum → next layer"]
```

| | `coder` | `fast` |
|---|---|---|
| Expert weights in file | 10.35 GiB | 9.48 GiB |
| Experts used per token | 8 of 256 (3.1%) | 4 of 32 (12.5%) |
| Expert bytes read per token (*estimate*) | **~0.32 GiB** | **~1.19 GiB** |
| Name | "35B-**A3B**" = 3B active | 21B total, 3.6B active |

> 💡 **The trick this setup relies on:** each token needs only a sliver of the expert weights, so experts can live in **system RAM** and run on the CPU. The parts every token needs (attention, shared expert, embeddings, KV cache) stay on the fast GPU. A dense model like `chat` can't do this, because every weight is needed for every token.

---

## 5. Attention and the KV cache

### 5.1 What the KV cache is

Attention lets each token look back at earlier tokens. Each attention layer stores a **key** and a **value** per token it has seen (the KV cache), so the past isn't recomputed. It grows with context length.

```text
KV bytes per token per layer = KV heads × head dim × 2 (K and V) × bytes per element
                               (q8_0 ≈ 1.06 B for coder/chat · F16 = 2 B for fast)
```

### 5.2 Layer maps: why 64k context is cheap here

Each model limits which layers keep a growing cache:

```text
coder (40 layers)  L L L F │ L L L F │ L L L F │ … ×10        F = full attention (KV grows)
                                                             L = linear attention (fixed-size state)

fast  (24 layers)  S F S F S F S F S F S F …                 S = sliding window, last 128 tokens
                                                             F = full attention

chat  (48 layers)  S S S S S G │ S S S S S G │ … ×8          S = sliding window, last 1,024 tokens
                   global at layers 5, 11, 17, 23, 29, 35, 41, 47
```

| | Layers with a growing cache | Per token | At 64k tokens |
|---|---|---|---|
| `coder` | 10 (2 KV heads × 256 dims, q8_0) | ~11 KB | **≈ 0.7 GB**, plus a fixed tens-of-MB state for the 30 linear layers |
| `fast` | 12 (8 KV heads × 64 dims, F16) | ~24 KB | **≈ 1.6 GB**, plus tiny window caches |
| `chat` | 8 (1 KV head × 512 dims, no separate V) | ~4–9 KB | **≈ 0.3–0.6 GB**, plus a fixed ≈ 0.18 GB for window layers |

> ✅ **Measured:** raising `chat` from 32k to 64k context added only **217 MB** of VRAM (9,644 → 9,861 MB).

### 5.3 Flash attention

`-fa on` computes attention in tiles without building the full token-by-token score matrix. That means less memory and faster long contexts, and it's required for the 8-bit KV cache.

### 5.4 Prompt caching and checkpoints

```mermaid
flowchart TD
    N["new request<br/>(whole conversation again)"] --> T["tokenize"]
    T --> M{"same start as the cached tokens?"}
    M -- "yes" --> R["reuse the cached prefix<br/>process only the new tokens"]
    M -- "edited / branched" --> CK["restore nearest checkpoint<br/>(--ctx-checkpoints, 32 per slot)"]
    M -- "no match" --> F["process everything"]
    CK --> R
```

- **Measured:** sending the same 7,378-token prompt twice, the second run processed **4 tokens**. Claude Code sees this as `cache_read_input_tokens`.
- **Why checkpoints exist:** linear-attention (`coder`) and sliding-window (`fast`, `chat`) layers can't rewind token by token, so the server saves snapshots instead.
- **Watch the RAM:** saved prompt states can use up to **8 GiB** of system RAM by default (`--cache-ram`). On this 16 GB machine, with `coder` holding ~6.5 GB, a long run of distinct prompts (a 35-task evaluation) used that up and the kernel's out-of-memory killer struck. **`llm` now passes `--cache-ram 1024`** (override with `LLM_CACHE_RAM`). Measured: each distinct ~4k-token prompt added ~100 MB of cache.

---

## 6. Memory placement

### 6.1 The VRAM budget

```text
RX 7700 XT VRAM  12,272 MiB  ████████████████████████████████████████████████
desktop (no iGPU) 1,816 MiB  ███████                                           ← measured, nothing loaded
fit safety margin 1,024 MiB         ████
free for a model ≈ 9,400 MiB             █████████████████████████████████████  weights + KV + buffers
```

### 6.2 How auto-fit decides

```mermaid
flowchart TD
    S["model instance starts"] --> A["measure free VRAM"]
    A --> B["estimate memory:<br/>weights + KV cache + compute buffers"]
    B --> C{"fits with 1 GiB margin?"}
    C -- yes --> G["everything on GPU"]
    C -- no --> D{"MoE model?"}
    D -- yes --> E["move expert tensors to CPU<br/>starting from the LAST layer"]
    D -- no --> F["move whole layers to CPU"]
    E --> C
    F --> C
```

### 6.3 What it decided for each model

From `llama-fit-params`, run with nothing else loaded:

```text
coder (40 + MTP)    layer:  0 ─────────────── 24 │25│ 26 ──────────── 39 │ 40 (MTP)
                    attn    GPU GPU GPU … GPU GPU│GPU│GPU GPU … GPU GPU    │ GPU
                    experts GPU GPU GPU … GPU GPU│ ½ │CPU CPU … CPU CPU    │ CPU   ≈ 40% of experts → ~6.5 GB held in RAM

fast  (24 layers)   layer:  0 ────────── 14 │15│ 16 ────────── 24
                    attn    GPU GPU … GPU   │GPU│GPU GPU … GPU
                    experts GPU GPU … GPU   │ ½ │CPU CPU … CPU            ≈ 40% of experts in RAM

chat  (48 layers)   everything on GPU (-ngl -1)
```

| Model | Fitted arguments (short form) | VRAM in use (whole card) |
|---|---|---|
| `coder` (MTP) | `-ngl 41 -ot "blk.25.ffn_…,blk.26–40.ffn_*_exps=CPU"` | 11.3 GB |
| `fast` | `-ngl 25 -ot "blk.15.ffn_…,blk.16–24.ffn_*_exps=CPU"` | 11.1 GB |
| `chat` | `-ngl -1` | 9.9 GB |

> ⚠️ **The split depends on free VRAM at load time.** If a game or browser holds VRAM when a model loads, more experts go to the CPU and the model runs slower.

> 🧪 **Tested variation:** an 8-bit KV cache for `fast` (F16 today) frees ~0.8 GB but moves only one more partial layer onto the GPU. The preset was left unchanged.

### 6.4 Loading: mmap vs preload (`--load-mode`)

```mermaid
flowchart LR
    F["GGUF on NVMe"] --> A{"load mode"}
    A -- "mmap (fast, chat)" --> M["CPU-side weights read through<br/>the Linux page cache<br/>light on RAM, kernel can evict them"]
    A -- "none (coder)<br/>the video's --no-mmap" --> N["CPU-side weights copied into<br/>RAM the process owns<br/>~6.5 GB held while loaded"]
    M --> P1["prefill 537 tok/s"]
    N --> P2["prefill 1,127 tok/s · 2.1×"]
```

- **mmap** (`fast`, `chat`): CPU-side weights are read straight from the file through the page cache. `ps` shows a large resident size (~7.4 GB for `fast`), mostly file-backed and evictable.
- **`--load-mode none`** (`coder`): llama.cpp allocates its own host buffers and copies the CPU-side experts in at load. Writing speed was unchanged, but **prompt reading doubled** (537 → 1,127 tok/s). The most likely reason is that its own host buffers can be streamed to the GPU efficiently when llama.cpp offloads the large prompt-batch matrix multiplies, whereas page-cache memory can't.
- **The cost** is RAM: ~6.5 GB held, leaving ~2.4 GB free with the desktop open.
- **Too big to preload:** a 17 GB model plus MTP in this mode exhausted RAM for the GPU driver (`Not enough memory for command submission` → `ErrorDeviceLost`).
- **`--load-mode mlock`** would also pin pages, but the user's locked-memory limit is 8 MB.

---

## 7. GPU backend

### 7.1 Software stack

```mermaid
flowchart TD
    L["llama.cpp<br/>architectures · tokenizer · sampling · server"] --> G["ggml<br/>builds a compute graph per batch<br/>assigns each op to a backend"]
    G --> GC["ggml-cpu<br/>native build: AVX2 · FMA · F16C · AVX-VNNI<br/>(no AVX-512 on this CPU)"]
    G --> GV["ggml-vulkan · libggml-vulkan.so (40 MB)<br/>SPIR-V shaders compiled at BUILD time<br/>from 188 GLSL sources by glslc"]
    GV --> VL["Vulkan loader · libvulkan.so"]
    VL --> RADV["RADV (Mesa 26.2)<br/>ACO compiles SPIR-V → RDNA3 code on first use<br/>cached in ~/.cache/mesa_shader_cache (25 MB)"]
    RADV --> HW["RX 7700 XT · 54 CUs · 12 GB GDDR6 · ~432 GB/s"]
    GC --> CPUHW["i5-12400F · 6 cores / 12 threads · DDR5"]
```

> 💡 **This explains two setup details:**
> - `glslc` and SPIRV-Headers were needed because GPU kernels are compiled while llama.cpp builds.
> - A model's very first run is slightly slower while RADV compiles and caches its shaders.

### 7.2 What the backend detected

From `ggml_vulkan` at startup (seen in the test logs):

```text
ggml_vulkan: 0 = AMD Radeon RX 7700 XT (RADV NAVI32) (radv) | uma: 0 | fp16: dot2 | bf16: 0 | fp4: 0 |
             warp size: 64 | shared memory: 65536 | int dot: 1 | matrix cores: KHR_coopmat
```

| Field | Meaning |
|---|---|
| `matrix cores: KHR_coopmat` | Uses RDNA3's matrix instructions (WMMA) for big multiplies, which speeds up prefill |
| `fp16: dot2` | Fast half-precision dot products |
| `int dot: 1` | Fast 8-bit integer dot products for quantized weights |
| `uma: 0` | Discrete GPU with its own VRAM, separate from system RAM |
| `warp size: 64` | RDNA wavefront size |

**Correctness is verified:** `test-backend-ops` compared the GPU against the CPU reference on **9,539 cases** across the 7 key operations, and all passed ([15](#15-check-it-yourself)).

### 7.3 Why Vulkan, not ROCm

| | Vulkan (RADV) ✅ chosen | ROCm / HIP |
|---|---|---|
| Install | Already part of Mesa | Multi-GB SDK |
| RX 7700 XT (gfx1101) | Works as-is | Often needs `HSA_OVERRIDE_GFX_VERSION=11.0.0` |
| Speed | Competitive at decode | Possibly faster prefill (worth benchmarking) |

### 7.4 CPU ↔ GPU handoff for offloaded experts

For each `coder` token, in each of layers 25–40:

```mermaid
sequenceDiagram
    participant GPU
    participant CPU
    GPU->>GPU: attention + expert router
    GPU->>CPU: hidden vector (2,048 values, ~8 KB)
    CPU->>CPU: run the 8 chosen experts from RAM
    CPU->>GPU: result vector
    Note over GPU,CPU: repeated about 16 times per token, so latency adds up
```

---

## 8. Inside llama-server

### 8.1 Endpoints used

| Endpoint | Used by |
|---|---|
| `POST /v1/messages` (Anthropic) | Claude Code |
| `POST /v1/chat/completions` (OpenAI) | Copilot, web UI, `llm test`, scripts |
| `GET /models`, `GET /v1/models` | model status (router), `claude-local`, `llm test` |
| `GET /props?model=…` | context size, modalities |
| `POST /models/load` · `/models/unload` | router control |
| `GET /` | web UI (gzip) |

### 8.2 One request, inside the instance

```mermaid
flowchart TD
    A["HTTP request<br/>OpenAI or Anthropic shape"] --> B["normalize: messages · images · tools · settings"]
    B --> C["run the model's own Jinja chat template (--jinja)<br/>Qwen: tool_call XML · gpt-oss: harmony channels · Gemma: own format"]
    C --> D["tokenize"]
    D --> E{"prefix in KV cache?"}
    E -- "yes" --> F["skip cached tokens"]
    E -- "no" --> G["full prefill"]
    F --> H["prefill new tokens (batches of 512)"]
    G --> H
    H --> I["decode loop: 1 token per step"]
    I --> J["streaming parser<br/>thinking → reasoning / thinking blocks<br/>tool syntax → tool_calls / tool_use"]
    J --> K["SSE stream to client"]
    I -- "end-of-turn / max tokens / tool call" --> L["final usage + stop reason"]
```

> 💡 **Why tool calling works across very different models:** each model writes tools in its **native** format, and llama-server translates both ways. Verified on all three models by `llm test`, and by a Copilot-style request that streamed back `run_in_terminal {"command":"ls"}` with `finish_reason: tool_calls`.

### 8.3 Slots

`-np 1` gives one slot, so the whole 64k context and cache belong to one conversation, and a second simultaneous request waits. More slots would split the context and multiply KV memory.

### 8.4 MTP speculative decoding (`coder`)

Qwen3.6's MTP build contains an extra **multi-token prediction** layer, trained to guess the next tokens. With `--spec-type draft-mtp`, every decode step works like this:

```mermaid
flowchart LR
    A["main model emits token t"] --> B["MTP layer drafts<br/>t+1, t+2, t+3<br/>(cheap: one extra layer)"]
    B --> C["main model checks all drafts<br/>in ONE batched pass"]
    C --> D{"each draft matches what<br/>the model would have chosen?"}
    D -- "yes" --> E["keep it: several tokens per step"]
    D -- "first mismatch" --> F["discard the rest,<br/>keep the corrected token"]
    E & F --> A
```

- **Why it helps `coder` so much:** `coder` was limited by per-step overhead (40 layers of small kernels and 16 CPU↔GPU handoffs per token), not by bytes. Verifying ~3 drafts in one pass spreads that overhead over several tokens.
- **Measured:**
  - **73–85% of drafts accepted** on code and chat, with a mean accepted length of 3.2–3.5 tokens per step.
  - **Writing speed:** 42 → **50 tok/s** on IQ3_XXS; 30 → 46 tok/s on Q3_K_XL.
- **Output is unchanged.** Drafts are only kept if the main model agrees, so the text matches what the model would have written anyway (up to sampling randomness).
- **The log shows it working:** `draft acceptance = 0.83333 (770 accepted / 924 generated), mean len = 3.50`.
- **Cost:** the MTP layer adds 0.9 GB to the file. Its experts sit on the CPU, like the other late layers.

---

## 9. Router mode

### 9.1 Processes

```mermaid
flowchart LR
    U["clients"] -- ":8080" --> RT["ROUTER (PID 35626)<br/>llama-server --models-preset presets.ini<br/>--models-max 1 · RSS ≈ 12 MB<br/>loads no weights"]
    RT -- "proxy to 127.0.0.1:60711" --> CH["CHILD (PID 36819)<br/>llama-server --model gpt-oss-20b…gguf<br/>--alias fast --ctx-size 65536 …<br/>holds the model"]
    INI["~/.cache/llm/presets.ini<br/>written by llm serve<br/>from PRESETS in bin/llm"] -.-> RT
```

Each child gets that preset's flags plus the router's own (`--jinja -fa on -np 1`). Child output goes to `~/.cache/llm/serve.log`, prefixed with its port, e.g. `[42107]`.

<details>
<summary><b>Generated <code>presets.ini</code> (excerpt)</b></summary>

```ini
version = 1

[coder]
model = /home/malaipaneer/models/coder/Qwen3.6-35B-A3B-UD-IQ3_XXS.gguf
load-on-startup = true
mmproj = /home/malaipaneer/models/coder/mmproj-F16.gguf
c = 65536
ctk = q8_0
ctv = q8_0
temp = 0.6
top-p = 0.95
top-k = 20
...
```

Section name = model name clients request. Keys = llama-server flags without dashes.
</details>

### 9.2 A swap, step by step

```mermaid
sequenceDiagram
    participant Client
    participant Router as Router :8080
    participant Coder as coder child
    participant Fast as fast child
    Client->>Router: request, model = fast
    Router->>Coder: stop (models-max 1)
    Coder-->>Router: exited, VRAM freed
    Router->>Fast: spawn on a random port
    Fast->>Fast: mmap GGUF, fit, upload to VRAM, allocate KV (10–12 s)
    Fast-->>Router: ready
    Router->>Fast: forward the waiting request
    Fast-->>Client: streamed answer
```

The same sequence in the server log:

```text
run: instance name=coder exited with status 0
load: spawning server instance with name=fast on port 57777
[57777] load_model: loading model '/home/malaipaneer/models/fast/gpt-oss-20b-MXFP4.gguf'
[57777] load_model: initializing, n_slots = 1, n_ctx_slot = 65536
proxy_reques: proxying request to model fast on port 57777
```

| Measured load time | `coder` | `fast` | `chat` |
|---|---|---|---|
| spawn → ready | 11–12.5 s | 9.7–11.7 s | 4.6–6 s |

VRAM stayed flat at ~11.2 GB across fast → chat → coder swaps, so each old model was fully released.

### 9.3 Model names

- **Router mode:** the request's `model` must be `coder`, `fast` or `chat`.
- **Single mode** (`llm serve coder`): the name is ignored.

That's why the same Claude Code and Copilot configs work in both modes.

---

## 10. Vision

```mermaid
flowchart LR
    I["image"] --> P["resize, cut into patches"]
    P --> V["vision encoder<br/>(mmproj, F16, GPU)"]
    V --> T["N image tokens"]
    T --> L["inserted into the prompt<br/>where the image was"]
    L --> M["language model reads them<br/>like words"]
```

**More image tokens = more detail:**

| Model | Image-token budget | Why |
|---|---|---|
| `coder` | ≥ 1,024 (`--image-min-tokens 1024`) | Without it, a 256×256 image got ~64 tokens and the model called the Arch logo "Assassin's Creed". With it, the description was accurate. |
| `chat` | capped at **512** (model supports 1,120) | Log: `cap image_max_tokens (original=1120) to 512 (n_ubatch = 512) because model needs non-causal attention on image`. Gemma processes an image in one batch, so `-ub 1024` would lift the cap at some VRAM cost (*untested*). |

The projectors report these input types (`/models` → `input_modalities`): Qwen text/image/video; Gemma text/image/audio/video. Only image input has been tested.

---

## 11. Helper scripts

Commands live in [`bin/`](../bin/) (linked into `~/.local/bin`); test scripts live in [`tests/`](../tests/) and run through `llm test` / `llm bench`. The full map is in [README 15.1](../README.md#151-directory-hierarchy).

### 11.1 `llm` ([`bin/llm`](../bin/llm), bash)

Everything is driven by one table:

```text
PRESETS[name]="hf_repo | model file | mmproj file or - | llama-server flags"
```

```mermaid
flowchart TD
    L(["llm + subcommand"]) --> S{"which subcommand?"}
    S -- "list" --> LI["check ~/models/name/file exists, print size"]
    S -- "get p" --> GE["curl -C - from huggingface.co/repo/resolve/main/file<br/>+ mmproj"]
    S -- "serve" --> SA["write ~/.cache/llm/presets.ini from PRESETS<br/>exec llama-server --models-preset … --models-max 1"]
    S -- "serve p" --> SP["exec llama-server -m file --alias p<br/>+ preset flags + your flags"]
    S -- "test" --> TE["exec python3 tests/llm-test.py"]
    S -- "claude on/off dir" --> CL["merge / remove env block<br/>in dir/.claude/settings.local.json"]
    S -- "claude-env m" --> CE["print the Claude Code env as JSON<br/>(shared by claude on + claude-local)"]
    S -- "update" --> UP["git pull --ff-only + cmake --build"]
    S -- "start / stop / restart" --> ST["systemd-run --user --unit llm-server llm serve<br/>(own cgroup, MemoryMax 11G, log to serve.log)<br/>wait for a loaded model · systemctl --user stop"]
    S -- "status" --> SS["GET /models + VRAM/RAM from /sys and /proc"]
    S -- "doctor" --> DR["exec bin/llm-doctor"]
```

- **`exec`:** `llm serve` replaces the shell with llama-server, so Ctrl-C and `pkill` reach the server directly.
- **`llm start`:** runs `llm serve` as a transient systemd user unit, `llm-server` (`systemd-run --user`), logging to `~/.cache/llm/serve.log`. The unit has its own memory cgroup with `MemoryMax=11G`. When the server was started from VS Code's terminal it lived in VS Code's cgroup, so an out-of-memory event took VS Code processes down with it. It watches `systemctl --user is-active llm-server`, so "server died during start" is detected immediately. Without systemd it falls back to `setsid nohup` and tracks the PID.
- **`llm stop`:** `systemctl --user stop llm-server` (router and model child together), then `pkill -x llama-server` for servers started with plain `llm serve`.

### 11.2 `claude-local` ([`bin/claude-local`](../bin/claude-local), bash)

```mermaid
flowchart LR
    A["GET /models"] --> B{"server up?"}
    B -- no --> X["error: start it with llm start"]
    B -- yes --> C["pick the loaded model<br/>(else coder)"]
    C --> D["export env from<br/>llm claude-env model"]
    D --> E["read n_ctx from /props<br/>→ CLAUDE_CODE_MAX_CONTEXT_TOKENS"]
    E --> F["exec claude …"]
```

Starting on the already-loaded model means launching never triggers a swap.

### 11.3 `llm-test.py` ([`tests/llm-test.py`](../tests/llm-test.py), python)

| Step | What it does |
|---|---|
| 1 | Pick the model: `$LLM_MODEL` or the loaded one |
| 2 | 1-token warm-up (loads the model in router mode) |
| 3 | **Coding:** ask for `is_prime(n)` → run it in `python3 -I` with a 10 s timeout → compare with the primes below 30 |
| 4 | **Tools:** offer `get_weather` → expect a structured call with `city` = Mumbai |
| 5 | **Vision** (if `/props` says so): send `/usr/share/backgrounds/cosmic/COSMIC-logo-Dark.png` → expect "COSMIC" in the answer |
| 6 | Print PASS/FAIL with llama-server's own timing figures |

### 11.4 `llm-doctor` ([`bin/llm-doctor`](../bin/llm-doctor), bash)

Read-only health check that walks the stack from the bottom up, so the **first failure points at the root cause**:

| # | Layer | Checks | Typical fix it suggests |
|---|---|---|---|
| 1 | Install | `llama-server` version; `llm`, `claude-local`, `claude` on PATH | rebuild / relink |
| 2 | GPU | `llama-server --list-devices` shows Vulkan0; `journalctl -k` for amdgpu errors in the last hour | driver check; "RAM exhaustion" hint |
| 3 | Models | the 5 GGUF files exist and are non-empty | `llm get <preset>` |
| 4 | Memory | `MemAvailable` (warn < 2 GB, fail < 1 GB), swap, VRAM | close apps / unload `coder` |
| 5 | Server | process count; who owns port 8080 (`ss`); `/health`; `/models`; web UI; recent errors in `serve.log` | `llm restart` |
| 6 | Inference | one 16-token reply from the loaded model, timed (skipped with `--quick`) | `llm restart`, then `llm test` |
| 7 | Clients | Copilot's `chatLanguageModels.json` lists coder/fast/chat; optionally a project's `.claude/settings.local.json` | README 6 / `llm claude on` |

With `--fix`, a server problem (layers 5–6) triggers `llm restart`. Exit codes: 0 ok, 1 warnings, 2 failures, so it can be scripted (e.g. `llm doctor --quick || llm restart`).

---

## 12. Claude Code and Copilot

### 12.1 Claude Code

```mermaid
flowchart TD
    subgraph Where["Where the settings come from"]
        A1["claude-local<br/>process env, one terminal session"]
        A2["llm claude on dir<br/>dir/.claude/settings.local.json<br/>read by the CLI AND the VS Code panel"]
    end
    A1 & A2 --> CC["Claude Code"]
    CC -- "picker row chosen" --> MAP{"which slot?"}
    MAP -- "Opus · local · coder" --> M1["model: coder"]
    MAP -- "Sonnet · local · fast" --> M2["model: fast"]
    MAP -- "custom · local · chat" --> M3["model: chat"]
    MAP -- "Haiku · background, subagents" --> M1
    M1 & M2 & M3 --> R["POST 127.0.0.1:8080/v1/messages<br/>router loads that model"]
```

| Variable | Value | Why |
|---|---|---|
| `ANTHROPIC_BASE_URL` | `http://127.0.0.1:8080` | Send requests to the router, not api.anthropic.com |
| `ANTHROPIC_AUTH_TOKEN` | `local` | Claude Code requires a credential; llama-server ignores it |
| `ANTHROPIC_MODEL` | loaded model / `coder` | Starting model |
| `ANTHROPIC_DEFAULT_OPUS_MODEL` (+ `_NAME`, `_DESCRIPTION`) | `coder` | Picker row "Qwen3.6 35B (local · coder)" |
| `ANTHROPIC_DEFAULT_SONNET_MODEL` (+ …) | `fast` | Picker row "gpt-oss-20b (local · fast)" |
| `ANTHROPIC_CUSTOM_MODEL_OPTION` (+ …) | `chat` | Extra row "Gemma 4 12B (local · chat)" |
| `ANTHROPIC_DEFAULT_HAIKU_MODEL`, `CLAUDE_CODE_SUBAGENT_MODEL` | `coder` | Background jobs don't force swaps while you're on `coder` |
| `CLAUDE_CODE_MAX_CONTEXT_TOKENS` | 65536 | Otherwise Claude Code assumes 200k and overflows the server |
| `API_TIMEOUT_MS` | 3,000,000 | Allow slow first prefills |
| `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` | 1 | No telemetry |

> ℹ️ **Why not the extension's own setting?** `claudeCode.environmentVariables` is machine-scoped, so it would switch every project at once.

> ✅ **Verified:** `--model opus` ran on `coder`, `sonnet` on `fast`, `chat` on `chat`.

### 12.2 Copilot Chat

```mermaid
flowchart LR
    CP["Copilot Chat<br/>Custom Endpoint provider"] --> CFG["chatLanguageModels.json<br/>group: Local llama.cpp<br/>ids: coder · fast · chat"]
    CFG --> KEY["API key → VS Code secret storage<br/>file holds only a reference: input:chat.lm.secret.…"]
    CFG --> URL["POST 127.0.0.1:8080/v1/chat/completions"]
    URL --> RT["router loads the chosen model"]
```

- `toolCalling: true` on all three (needed for Agent mode); `vision` on except for `fast`.
- A key typed directly into the file resolves to nothing, which is why it had to be entered through the dialog.
- **Measured:** the first real Copilot chat was an **8,527-token** request, processed in **22 s** (384 tok/s).

---

## 13. A request, end to end

You pick **gpt-oss-20b (local · fast)** in a switched project while `coder` is loaded, and ask "what does calc.py do?":

```mermaid
sequenceDiagram
    autonumber
    participant CC as Claude Code
    participant R as Router :8080
    participant F as fast child
    participant HW as GPU + CPU
    CC->>R: POST /v1/messages, model fast, ~20k tokens of system prompt and tools
    R->>R: coder loaded, so stop it and spawn fast (~10–12 s)
    R->>F: forward request
    F->>F: harmony chat template, tokenize, no cached prefix
    F->>HW: prefill ~20k tokens at ~800 tok/s (~25 s)
    HW-->>F: decode at ~44 tok/s: thinking, then a Read tool call
    F-->>CC: tool_use block (Read calc.py)
    CC->>CC: runs Read locally
    CC->>R: next request = same prefix + tool result
    R->>F: forward (already loaded)
    F->>HW: prefix cache hit, only the new tokens (~1 s)
    F-->>CC: final answer streams into the panel
```

Later turns skip the swap and most of the prefill.

---

## 14. Why the speeds are what they are

### 14.1 Decode is bandwidth-bound

**Upper bound: tokens/s ≤ bandwidth ÷ bytes read per token.**

*Estimates*, using the measured tensor sizes, the GPU's 432 GB/s spec, and an assumed ~60 GB/s for dual-channel DDR5:

| | `chat` (dense) | `fast` (MoE) | `coder` (MoE) |
|---|---|---|---|
| Read per token from VRAM | ~6.6 GiB (all weights; output head = embedding matrix) | ~1.9 GiB (attn 0.63 + output ~0.57 + GPU experts ~0.72) | ~1.8 GiB (attn/SSM/shared ~1.18 + output ~0.39 + GPU experts ~0.19) |
| Read per token from RAM | 0 | ~0.47 GiB | ~0.13 GiB |
| Time at full bandwidth | ~16 ms | ~5 + ~8 ms | ~4.4 + ~2.4 ms |
| **Ceiling** | **~60 tok/s** | **~75 tok/s** | **~150 tok/s** |
| **Measured** | **40** (~65%) | **44** (~60%) | **42 without MTP** (~28%) · **50 with MTP** |

```text
share of ceiling reached
chat   █████████████░░░░░░░  ~65%   textbook bandwidth-bound dense model
fast   ████████████░░░░░░░░  ~60%   big experts; 40% of them stream from slower RAM
coder  ██████░░░░░░░░░░░░░░  ~28%   overhead-bound: many small kernels + 16 CPU↔GPU handoffs per token
         → MTP verifies ~3.4 tokens per pass, which hides much of that overhead (42 → 50 tok/s)
```

- **`coder`** reads the least data per token, but loses the most to per-layer overhead: 256-expert routing, linear-attention updates, and handoffs ([7.4](#74-cpu--gpu-handoff-for-offloaded-experts)). That makes it the ideal case for **MTP speculative decoding** ([8.4](#84-mtp-speculative-decoding-coder)): one batched pass checks several drafted tokens, so the per-step overhead is shared.

### 14.2 Prefill is compute-bound

Batches of 512 tokens reuse each weight 512 times, so the GPU's math units become the limit. That's why prefill is 10–25× faster than decode.

- **`coder` with mmap** read at 340–537 tok/s, held back by its CPU-side experts. **Preloading them** (`--load-mode none`) lifted it to 930–1,127 tok/s ([6.4](#64-loading-mmap-vs-preload---load-mode)).
- **Tested:** `-ub 2048` made `coder` *slower* (138 tok/s with mmap). The bigger buffers pushed more experts to the CPU.

### 14.3 What would change the numbers

| Change | Effect |
|---|---|
| More free VRAM (close GPU apps) | More experts on GPU, so `coder` / `fast` get faster |
| 32 GB / faster RAM | Better `coder` quant; faster offloaded experts |
| ROCm backend | Possibly faster prefill (benchmark it) |
| Shorter context (`-c 16384`) | Less KV, more room for experts. Helps `fast` most. |
| `q8_0` KV for `fast` | ~0.8 GB freed, one more partial layer on GPU |

### 14.4 Quality: what the speed costs

Speed and quality trade against the same 12 GB of VRAM + 16 GB of RAM:

```mermaid
flowchart LR
    F["Qwen3.6-35B-A3B<br/>full precision ~70 GB<br/>SWE-bench Verified 73.4<br/>≈ Claude Haiku 4.5 / Sonnet 4"] --> Q["UD-IQ3_XXS<br/>experts at 2–3 bits<br/>attention/embeddings at 6 bits"]
    Q --> L["our coder<br/>14.1 GB · fits 16 GB RAM<br/>some quality lost (unmeasured)"]
    F -. "Q4 (22 GB) would lose less,<br/>but needs ~32 GB RAM" .-> X["not possible here"]
```

- **What compression keeps:** Unsloth's dynamic quant keeps the parts every token touches (attention, embeddings, shared expert, linear-attention) at 6-bit. Only the routed experts, 84% of the bytes, go down to 2–3 bits. Each expert is used for ~3% of tokens, so errors in any one of them are diluted.
- **What it still costs:** nobody has published SWE-bench for this exact file. Expect a real but moderate drop from the full model's 73.4. In our Claude Code runs it applied edits 8 of 10 times in a normal folder, with occasional premature "Fixed" claims.
- **MTP and preloading cost nothing in quality.** MTP drafts are only kept when the main model agrees, and `--load-mode` only changes where weights sit, not their values.
- **Net result:** about **Haiku-4.5 class on small, well-scoped tasks**, below that on long multi-file work. The README's [8.4](../README.md#84-which-claude-model-is-it-equivalent-to) has the full comparison. The biggest quality upgrade available is more RAM, which would allow the Q4 quant.

---

## 15. Check it yourself

Every claim above can be reproduced with tools already on this machine:

| Claim | Command | Tool / test path |
|---|---|---|
| Model architecture (layers, experts, attention) | `python3 -c 'import sys; sys.path.insert(0,"/home/malaipaneer/llama.cpp/gguf-py"); from gguf import GGUFReader; r=GGUFReader(sys.argv[1]); [print(k, r.fields[k].contents()) for k in r.fields if k.split(".")[0] not in ("tokenizer",)]' <file.gguf>` | `~/llama.cpp/gguf-py/` |
| GPU / CPU placement | `llama-fit-params -m <file.gguf> -c 65536 -ctk q8_0 -ctv q8_0 -fa on -np 1` | `~/llama.cpp/build/bin/llama-fit-params` |
| GPU computes correctly | `~/llama.cpp/build/bin/test-backend-ops test -b Vulkan0 -o MUL_MAT_ID` (unload the model first) | `~/llama.cpp/build/bin/test-backend-ops` · ✅ 9,539/9,539 on 7 ops |
| llama.cpp internals pass | `ctest --test-dir ~/llama.cpp/build -j6` | `~/llama.cpp/build/bin/test-*` (51 programs), `~/llama.cpp/tests/` · ⚠️ 62/64 (failures unrelated) |
| Models work end to end | `llm test` / `LLM_MODEL=chat llm test` | [`tests/llm-test.py`](../tests/llm-test.py) · ✅ 8/8 |
| Server API tests | see `~/llama.cpp/tools/server/tests/README.md` (needs pytest) | `~/llama.cpp/tools/server/tests/` · not run |
| Speeds of a full server config (incl. MTP, load mode) | `llm bench <label> <file.gguf> [flags]` (unload the router's model first) | [`tests/llm-bench.py`](../tests/llm-bench.py) · ✅ coder: 954 / 52.5 tok/s, 83% drafts |
| MTP acceptance live | `grep "draft acceptance" ~/.cache/llm/serve.log` | — |
| Raw kernel speeds | `llama-bench -m <file.gguf> -fa 1` | `~/llama.cpp/build/bin/llama-bench` |
| What's loaded, VRAM | `curl -s 127.0.0.1:8080/models` · `cat /sys/class/drm/card*/device/mem_info_vram_used` | — |
| Router behaviour | `tail -f ~/.cache/llm/serve.log` | — |
| GPU features | `vulkaninfo \| grep -E "cooperative_matrix\|shaderFloat16"` | — |

> 📋 The full test inventory, with results and the two known `ctest` failures explained, is in [README → 9. Tests](../README.md#9-tests).

---

## 16. Files and processes

| Path / process | What it is |
|---|---|
| `~/llama.cpp/` | Source (commit `2280f0f`) · `build/bin/` binaries + 51 test programs · `tests/` test sources |
| `~/llama.cpp/gguf-py/` | Python GGUF reader |
| `~/models/{coder,fast,chat}/` | Weights + vision projectors (~33 GB). `coder/` holds the MTP model. |
| `~/.cache/llm/bench-*.log` | Logs from `tests/llm-bench.py` runs |
| `~/.cache/llm/presets.ini` | Router config, regenerated by each `llm serve` |
| `~/.cache/llm/serve.log` | Router + child logs (background server) |
| `~/.cache/mesa_shader_cache/` | RADV compiled shaders (25 MB) |
| `~/.local/opt/` | cmake/ctest, Vulkan-Headers, SPIRV headers |
| `<project>/.claude/settings.local.json` | Claude Code env from `llm claude on` |
| `~/.config/Code - OSS/User/chatLanguageModels.json` | Copilot models (+ `.bak-*` backups) |
| **Process:** router | `llama-server --models-preset …` on :8080, ~12 MB |
| **Process:** model child | `llama-server --model …` on a random 127.0.0.1 port, only while loaded |

Handy commands:

```fish
curl -s http://127.0.0.1:8080/models | python3 -m json.tool                  # loaded model
ps -eo pid,ppid,rss,args | grep llama-server                                 # router + child
tail -f ~/.cache/llm/serve.log                                               # loads, swaps
curl -s -X POST http://127.0.0.1:8080/models/unload -d '{"model":"coder"}'   # free the GPU
```

---

## 17. Glossary

| Term | Meaning |
|---|---|
| **Token** | A word piece the model reads or writes (~3–4 characters) |
| **Context** | Tokens visible at once: prompt + conversation + answer (64k here) |
| **Prefill / pp** | Reading the prompt; parallel and compute-bound |
| **Decode / tg** | Writing tokens one by one; bandwidth-bound |
| **KV cache** | Stored keys/values of past tokens; grows with context |
| **Sliding-window attention** | A layer that only sees the last N tokens; fixed-size cache |
| **Linear attention / Gated DeltaNet** | A layer with a fixed-size running state instead of a per-token cache |
| **MoE** | Many expert sub-networks per layer; a router picks a few per token |
| **Active parameters** | Weights used per token (3B of 35B for `coder`) |
| **Quantization** | Storing weights in 2–8 bits with shared scales |
| **GGUF** | llama.cpp's model file: metadata + tensors |
| **mmproj** | Vision encoder that turns images into tokens |
| **ggml** | Tensor library under llama.cpp; runs compute graphs on backends |
| **Vulkan / SPIR-V** | Cross-vendor GPU API / its shader bytecode |
| **RADV / ACO** | Mesa's AMD Vulkan driver / its shader compiler |
| **Fit** | Automatic GPU/CPU placement of layers and experts |
| **Router mode** | llama-server as a proxy that spawns one child per model on demand |
| **Slot** | One conversation's context + cache in llama-server (`-np`) |
| **Chat template** | Jinja program in the GGUF that formats messages and tools |
| **SSE** | Server-Sent Events: token streaming to clients |
| **MTP** | Multi-token prediction: an extra trained layer that drafts the next tokens for speculative decoding |
| **Speculative decoding** | Draft several tokens cheaply, verify them in one pass of the main model, keep the ones it agrees with |
| **Load mode** | How weights reach memory: `mmap` (page cache) or `none` (copied into the process's own RAM) |
