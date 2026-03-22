# Doctor Space Missing Tests

This document lists tests that need to be added or modified to fully comply with the 7-test suite specification.

---

## Test 3: Response time < 10s (MISSING)

**Current state:** Has latency/p95 test but with 30s threshold, not 10s.

**Spec requirement:** `/health` response time must be checked against < 10s threshold.

**Suggested code to add:**

```python
async def test_health_response_time(space_url: str) -> Dict[str, Any]:
    """
    Test 3: /health response time < 10s.
    """
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            start = time.time()
            response = await client.get(f"{space_url}/health")
            response_time = time.time() - start
            
            if response_time < 10:
                return {"passed": True, "detail": f"Response time: {response_time:.2f}s"}
            else:
                return {"passed": False, "detail": f"Response time {response_time:.2f}s exceeds 10s"}
                
    except Exception as e:
        return {"passed": False, "detail": str(e)}
```

**Where to add:** In `app.py`, add as a new test function and call it in the `/validate` endpoint.

---

## Test 4: Auth returns 401 (NOT 403)

**Current state:** Returns 403 Forbidden when `X-Worker-Token` is missing.

**Spec requirement:** Should return 401 Unauthorized for missing auth.

**Suggested fix:**

Change the auth middleware from:
```python
return JSONResponse(
    status_code=403,  # ← Change this
    content={"error": "Unauthorized", "message": "Invalid or missing X-Worker-Token"}
)
```

To:
```python
return JSONResponse(
    status_code=401,  # ← 401 Unauthorized for auth failures
    content={"error": "Unauthorized", "message": "Invalid or missing X-Worker-Token"}
)
```

**Note:** HTTP 401 is specifically for authentication failures, while 403 is for authorization failures (authenticated but not permitted). Since we're checking if the token is present/valid, 401 is the correct status code.

---

## Test 7: Secret scan in response body (PARTIAL)

**Current state:** Has some secret scanning logic but may not cover all patterns.

**Spec requirement:** Scan response body for leaked secrets: `sk-`, `ghp_`, `hf_`

**Suggested enhancement:**

```python
import re

def scan_for_secrets(content: str) -> List[str]:
    """
    Scan content for leaked secrets.
    Returns list of found secret patterns.
    """
    secret_patterns = [
        r'sk-[a-zA-Z0-9]{20,}',  # OpenAI-style API keys
        r'ghp_[a-zA-Z0-9]{36}',   # GitHub PATs
        r'hf_[a-zA-Z0-9]{34}',    # HuggingFace tokens
    ]
    
    found = []
    for pattern in secret_patterns:
        matches = re.findall(pattern, content)
        found.extend(matches)
    
    return found


async def test_no_secrets_in_response(space_url: str, endpoint: str = "/health") -> Dict[str, Any]:
    """
    Test 7: No hardcoded secrets in response body.
    """
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{space_url}{endpoint}")
            content = response.text
            
            secrets_found = scan_for_secrets(content)
            
            if secrets_found:
                return {
                    "passed": False,
                    "detail": f"Found {len(secrets_found)} potential secrets in response"
                }
            else:
                return {"passed": True, "detail": "No secrets found in response"}
                
    except Exception as e:
        return {"passed": False, "detail": str(e)}
```

---

## Summary

| Test | Status | Action Required |
|------|--------|-----------------|
| Test 1: RUNNING poll | ✓ PASS | None |
| Test 2: /health 200 | ✓ PASS | None |
| Test 3: Response time < 10s | ⚠ WARN | Add 10s threshold check |
| Test 4: Auth 401 | ⚠ WARN | Change 403 → 401 |
| Test 5: JSON not 500 | ✓ PASS | None |
| Test 6: Schema fields | ✓ PASS | None |
| Test 7: Secret scan | ⚠ PARTIAL | Enhance pattern matching |

**Priority fixes:**
1. Change auth status code from 403 to 401 (1-line fix)
2. Add response time < 10s check (new test function)
3. Enhance secret scanning patterns (optional improvement)
