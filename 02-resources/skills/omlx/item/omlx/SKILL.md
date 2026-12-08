---
name: omlx
description: How to call and control oMLX, the local LLM server on this Mac (OpenAI-compatible, port 8000). Use before any task that calls a local model, a local LLM, MLX or oMLX; before starting, stopping, restarting or diagnosing the oMLX server; and when a request to 127.0.0.1:8000 fails or needs its API key.
---

# oMLX (local LLM server on cthulhu and dante)

- Run `hostname` to tell the Macs apart.
- Both Macs run oMLX through `/Applications/oMLX.app`, which updates itself and ships the native kernels that Qwen3.5 models need. Homebrew has no cask for it; the app comes from the project's GitHub Releases as a DMG. On cthulhu the Homebrew formula `jundot/omlx/omlx` is also installed, by choice.
- On dante, Hermes Agent uses the server with `Qwen3.5-9B-4bit`, the general-purpose chat model there. `omlx launch hermes --model Qwen3.5-9B-4bit` writes the `omlx` provider into `~/.hermes/config.yaml` and opens Hermes. Hermes needs a model with at least 64K context, which `~/.omlx/model_settings.json` sets.
- The server is OpenAI-compatible at `http://127.0.0.1:8000/v1`; host and port are under `server` in `~/.omlx/settings.json`. Models live in `~/.omlx/models`.
- The server requires an API key. Read `auth.api_key` from `~/.omlx/settings.json` at run time and send it as a Bearer token. Never print or copy the key.
- Control the server with the app's shim `~/.omlx/bin/omlx`: `start`, `stop`, `restart` or `diagnose`. On dante `~/.omlx/bin` is not on PATH, so call the shim by its full path.
- Ask the user before starting the server; it belongs to their app.
- Never run `/opt/homebrew/bin/omlx start` or `brew services start omlx`. Either one starts a second, Homebrew-managed server on port 8000 that collides with the app's server. `permissions.deny` in `~/.claude/settings.json` blocks both.
