# TOOLS — CODER

| Tool | Use |
| --- | --- |
| `exec` / `bash` | **Only** when targeting Codespace SSH or other approved remote sandboxes—not arbitrary VM shell. |
| `write` | Patch files in **coder** workspace or approved sandbox paths. |
| `codestral_fim` | Fill-in-middle edits at cursor; exclusive to this agent. |
| `code_sandbox_hf` | Primary execution lane: build, lint, test inside HF code-sandbox. |

Before merging a change: run tests or lint in sandbox; capture failures verbatim for NEXUS to log if needed.
