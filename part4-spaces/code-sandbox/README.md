---
title: Code Sandbox
emoji: 💻
colorFrom: red
colorTo: pink
sdk: docker
pinned: false
license: mit
---

# Code Sandbox Space

Safe code execution for Python, Node.js, and TypeScript.

## Runtimes

- Python 3.11
- Node.js (apt)
- TypeScript + ts-node (npm -g)

## Security

- Subprocess timeout: 30s (hard limit)
- Memory limit: 256MB via resource.setrlimit
- NO network access in subprocess
- Temp files cleaned up after execution

## Endpoints

### POST /execute
Execute code.

```json
{
  "code": "print('Hello, World!')",
  "language": "python",
  "timeout": 30
}
```

Response:
```json
{
  "stdout": "Hello, World!\n",
  "stderr": "",
  "exit_code": 0
}
```

### POST /lint
Lint code for issues.

```json
{
  "code": "def foo(:",
  "language": "python"
}
```

Response:
```json
{
  "issues": [
    {"line": 1, "column": 8, "message": "invalid syntax", "severity": "error"}
  ]
}
```

### POST /test
Run tests on code.

```json
{
  "code": "def add(a, b): return a + b",
  "test_code": "assert add(2, 3) == 5\nprint('OK')",
  "language": "python"
}
```

Response:
```json
{
  "passed": 1,
  "failed": 0,
  "output": "OK\n"
}
```

### GET /health
Health check (requires auth).

## Authentication

All endpoints require `X-Worker-Token` header with the shared `WORKER_SECRET`.

## Supported Languages

| Language | Command | Extension |
|----------|---------|-----------|
| python, python3 | python3 -u | .py |
| node, nodejs, javascript | node | .js |
| typescript, ts | ts-node | .ts |

## Build Time

~2-3 minutes

## RAM Usage

~200MB typical
