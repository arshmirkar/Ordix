# ORDIX

**Local-first, USB-portable visual multi-agent AI orchestrator for consumer GPUs.**

ORDIX turns local llama.cpp, Ollama, and OpenAI-compatible models into a visual node pipeline with live Swarm debugging, automatic VRAM hot-swapping, VRAM-sharing clones, and hot-swappable Markdown brains.

## Key Features
- **Visual Pipeline Canvas:** Wire local models in sequence or self-loops with zoom, pan, auto-centering, and inline nicknames.
- **VRAM-Sharing Clones:** Clone any model node with a separate `.md` brain and context window while keeping weights warm in VRAM.
- **Hot Load VRAM Management:** Auto-loads models on turn and unloads previous models when switching weights (built for 8 GB GPUs).
- **Per-Node Context Limits:** Configure context windows (`2k` to `16k` or custom) per node.
- **Swarm Mode Inspector:** Stream live `IN` / `OUT` payloads, tokens/sec, and step-by-step handoffs.
- **Markdown Brains:** Fixed core brain (`brains/ORDIX.md`) plus specialist `.md` files editable in-app.
- **USB-Portable Storage:** Atomic JSON state, Markdown chat logs with monthly `.zip` archiving, and a Hugging Face GGUF downloader.

## Quickstart (Windows)
1. Clone: `git clone https://github.com/arshmirkar/ordix.git && cd ordix`
2. Install dependency: `pip install -r requirements.txt`
3. Place `llama-server.exe` in `tools/llama-cuda/` or `tools/llama-vulkan/` (see `tools/README.md`).
4. Launch: `python run_ordix.py` (or double-click `run_ordix.bat`).

## Open-Core Roadmap
- **v1.1 (Free / GitHub):** Deterministic Logic Nodes (`Gate`, `Filter`, `Merge`), Specialized Looping, and `context/*.md`.
- **ORDIX Pro (Bundled App):** Supra Cluster multi-PC pipelines, Small Ledger AI, mobile connectivity, and turnkey USB builds.
