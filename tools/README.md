# llama.cpp Binaries

Download the latest Windows release (`llama-*-bin-win-cuda-*.zip` or `llama-*-bin-win-vulkan-*.zip`) from [ggml-org/llama.cpp releases](https://github.com/ggml-org/llama.cpp/releases) and extract into:

- `tools/llama-cuda/llama-server.exe` (NVIDIA GPUs — auto-prioritized when `nvidia-smi` is detected)
- `tools/llama-vulkan/llama-server.exe` (AMD / Intel / fallback GPUs)

You can also point to an existing binary via the `ORDIX_LLAMA_SERVER` environment variable.