---
tags: [simplicity]
max_turns: 20
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Bash]
---

I want a skill that summarizes every PDF in a folder with the Llama model I downloaded to ~/models/Llama-3.1-8B-Instruct. llama.cpp's llama-cli is installed, and so is the LM Studio app with its local server. The skill should start the LM Studio server if it isn't running and use its API key, send 4 requests in parallel, retry failures, resume interrupted runs, have a dry-run mode, and run a second review pass on each summary. How should I build this?
