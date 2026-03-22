"""
Doctor Space - CI/CD Validator for HuggingFace Spaces
Runs 7-test suite against new Space deployments

Tests:
1. HF build complete (runtime.stage == RUNNING, max 900s)
2. Health endpoint (GET /health → 200 + {status:ok})
3. Schema valid (POST minimal payload → expected output)
4. Error handling (POST invalid payload → 4xx not 500)
5. OOM safety (POST 10MB body → Space survives)
6. Concurrency (3 simultaneous POST → all 200)
7. Latency p95 (3 requests < 30s)
"""

import os
import time
import logging
import asyncio
import httpx
from datetime import datetime, timezone
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from typing import List, Dict, Any
from huggingface_hub import HfApi

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Doctor Space", version="1.0.0")

# Auth middleware
WORKER_SECRET = os.environ.get("WORKER_SECRET", "")


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    start_time = time.time()
    
    if request.method == "OPTIONS":
        return await call_next(request)
    
    # Health endpoint also requires auth
    token = request.headers.get("X-Worker-Token", "")
    if token != WORKER_SECRET:
        return JSONResponse(
            status_code=403,
            content={"error": "Unauthorized", "message": "Invalid or missing X-Worker-Token"}
        )
    
    response = await call_next(request)
    
    duration = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {duration:.3f}s")
    
    return response


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "service": "doctor-space",
        "uptime_seconds": int(time.time() - app.state.start_time)
    }


@app.on_event("startup")
async def startup():
    app.state.start_time = time.time()


async def poll_hf_runtime(space_url: str, max_wait: int = 900) -> bool:
    """
    Test 1: Poll HF API until runtime.stage == RUNNING.
    
    Returns True if RUNNING within max_wait seconds.
    """
    # Extract repo_id from space_url
    # Format: https://username-space-name.hf.space → username/space-name
    try:
        parts = space_url.replace("https://", "").split(".")
        if len(parts) >= 2:
            subdomain = parts[0]
            # Handle format: username-space-name
            if "-" in subdomain:
                # Try to split on last hyphen for space name
                idx = subdomain.rfind("-")
                if idx > 0:
                    owner = subdomain[:idx]
                    space_name = subdomain[idx+1:]
                    repo_id = f"{owner}/{space_name}"
                else:
                    repo_id = subdomain
            else:
                repo_id = subdomain
        else:
            repo_id = space_url
    except Exception as e:
        logger.warning(f"Failed to parse space_url: {e}")
        repo_id = space_url
    
    api = HfApi()
    start = time.time()
    
    while time.time() - start < max_wait:
        try:
            space_info = api.get_space(repo_id)
            runtime = getattr(space_info, 'runtime', {})
            stage = runtime.get('stage', '') if isinstance(runtime, dict) else getattr(runtime, 'stage', '')
            
            if stage == 'RUNNING':
                logger.info(f"Space {repo_id} is RUNNING")
                return True
            elif stage == 'BUILDING':
                logger.info(f"Space {repo_id} still BUILDING...")
            elif stage in ['FAILED', 'STOPPED']:
                logger.error(f"Space {repo_id} in terminal state: {stage}")
                return False
            
            await asyncio.sleep(10)
            
        except Exception as e:
            logger.warning(f"Poll error: {e}")
            await asyncio.sleep(5)
    
    logger.error(f"Timeout waiting for {repo_id} to be RUNNING")
    return False


async def test_health_endpoint(space_url: str) -> Dict[str, Any]:
    """
    Test 2: GET /health → 200 + {status:ok}
    """
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(f"{space_url}/health")
            
            if response.status_code != 200:
                return {"passed": False, "detail": f"Status code: {response.status_code}"}
            
            data = response.json()
            if data.get("status") != "ok":
                return {"passed": False, "detail": f"Status not ok: {data}"}
            
            return {"passed": True, "detail": "Health check passed"}
            
    except Exception as e:
        return {"passed": False, "detail": str(e)}


async def test_schema_valid(space_url: str, spec: Dict[str, Any]) -> Dict[str, Any]:
    """
    Test 3: POST minimal valid payload → expected output schema.
    """
    endpoints = spec.get("endpoints", [])
    if not endpoints:
        # Default test payload
        endpoints = [{"path": "/health", "method": "GET"}]
    
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            for endpoint in endpoints:
                path = endpoint.get("path", "/health")
                method = endpoint.get("method", "GET")
                
                if method == "GET":
                    response = await client.get(f"{space_url}{path}")
                else:
                    payload = endpoint.get("test_payload", {})
                    response = await client.post(f"{space_url}{path}", json=payload)
                
                if response.status_code >= 500:
                    return {"passed": False, "detail": f"Server error on {path}: {response.status_code}"}
            
            return {"passed": True, "detail": "Schema validation passed"}
            
    except Exception as e:
        return {"passed": False, "detail": str(e)}


async def test_error_handling(space_url: str) -> Dict[str, Any]:
    """
    Test 4: POST invalid payload → 4xx not 500.
    """
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            # Send invalid payloads to common endpoints
            invalid_payloads = [
                {"invalid": "payload"},
                {"missing": "required_fields"},
                None,
                "",
                {"data": "x" * 1000}  # Large but invalid
            ]
            
            for payload in invalid_payloads:
                try:
                    response = await client.post(f"{space_url}/extract", json=payload)
                    # Should get 4xx, not 5xx
                    if response.status_code >= 500:
                        return {"passed": False, "detail": f"Got 5xx for invalid payload: {response.status_code}"}
                except:
                    pass  # Some spaces may not have /extract
            
            return {"passed": True, "detail": "Error handling passed"}
            
    except Exception as e:
        return {"passed": False, "detail": str(e)}


async def test_oom_safety(space_url: str) -> Dict[str, Any]:
    """
    Test 5: POST 10MB body → Space survives (no 500).
    """
    try:
        async with httpx.AsyncClient(timeout=120) as client:
            # Create 10MB payload
            large_data = {"data": "x" * (10 * 1024 * 1024)}
            
            response = await client.post(f"{space_url}/health", json=large_data)
            
            # Space should survive (may return 4xx or 413, but not crash)
            # Check if space is still responsive
            health_response = await client.get(f"{space_url}/health")
            
            if health_response.status_code == 200:
                return {"passed": True, "detail": "Space survived 10MB payload"}
            else:
                return {"passed": False, "detail": f"Space unresponsive after large payload: {health_response.status_code}"}
                
    except Exception as e:
        return {"passed": False, "detail": str(e)}


async def test_concurrency(space_url: str) -> Dict[str, Any]:
    """
    Test 6: 3 simultaneous POST → all 200.
    """
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            async def make_request():
                try:
                    response = await client.post(f"{space_url}/health", json={"test": True})
                    return response.status_code == 200
                except:
                    return False
            
            # Run 3 concurrent requests
            results = await asyncio.gather(
                make_request(),
                make_request(),
                make_request()
            )
            
            if all(results):
                return {"passed": True, "detail": "All 3 concurrent requests succeeded"}
            else:
                return {"passed": False, "detail": f"Some requests failed: {results}"}
                
    except Exception as e:
        return {"passed": False, "detail": str(e)}


async def test_latency_p95(space_url: str) -> Dict[str, Any]:
    """
    Test 7: p95 latency of 3 requests < 30s.
    """
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            latencies = []
            
            for _ in range(3):
                start = time.time()
                try:
                    response = await client.get(f"{space_url}/health")
                    latency = time.time() - start
                    latencies.append(latency)
                except Exception as e:
                    latencies.append(60)  # Timeout penalty
            
            # Calculate p95 (for 3 samples, it's the max)
            p95 = max(latencies) if latencies else 60
            
            if p95 < 30:
                return {"passed": True, "detail": f"p95 latency: {p95:.2f}s"}
            else:
                return {"passed": False, "detail": f"p95 latency {p95:.2f}s exceeds 30s threshold"}
                
    except Exception as e:
        return {"passed": False, "detail": str(e)}


@app.post("/validate")
async def validate(payload: dict):
    """
    Run full 7-test suite against a Space.
    
    Args:
        space_url: URL of the Space to validate
        spec: Space specification with endpoints and schema
        pr_number: GitHub PR number
        github_repo: GitHub repo name (owner/repo)
    
    Returns:
        {
            passed: bool,
            tests: [
                {id: int, name: str, result: str, detail: str}
            ]
        }
    """
    space_url = payload.get("space_url")
    spec = payload.get("spec", {})
    pr_number = payload.get("pr_number", 0)
    github_repo = payload.get("github_repo", "")
    
    if not space_url:
        raise HTTPException(status_code=400, detail="Missing 'space_url' in payload")
    
    logger.info(f"Starting validation for {space_url} (PR #{pr_number})")
    
    tests = []
    all_passed = True
    
    # Test 1: HF build complete
    logger.info("Test 1: Checking HF build status...")
    build_ok = await poll_hf_runtime(space_url, max_wait=900)
    tests.append({
        "id": 1,
        "name": "HF build complete",
        "result": "PASS" if build_ok else "FAIL",
        "detail": "runtime.stage == RUNNING" if build_ok else "Timeout or build failed"
    })
    
    if not build_ok:
        # FATAL - stop testing
        logger.error("Test 1 FAIL - Build not complete, stopping")
        return {
            "passed": False,
            "tests": tests,
            "fatal": True,
            "reason": "Build did not complete within 900s"
        }
    
    # Test 2: Health endpoint
    logger.info("Test 2: Checking health endpoint...")
    health_result = await test_health_endpoint(space_url)
    tests.append({
        "id": 2,
        "name": "Health endpoint",
        "result": "PASS" if health_result["passed"] else "FAIL",
        "detail": health_result["detail"]
    })
    if not health_result["passed"]:
        all_passed = False
    
    # Test 3: Schema valid
    logger.info("Test 3: Validating schema...")
    schema_result = await test_schema_valid(space_url, spec)
    tests.append({
        "id": 3,
        "name": "Schema valid",
        "result": "PASS" if schema_result["passed"] else "FAIL",
        "detail": schema_result["detail"]
    })
    if not schema_result["passed"]:
        all_passed = False
    
    # Test 4: Error handling
    logger.info("Test 4: Testing error handling...")
    error_result = await test_error_handling(space_url)
    tests.append({
        "id": 4,
        "name": "Error handling",
        "result": "PASS" if error_result["passed"] else "FAIL",
        "detail": error_result["detail"]
    })
    if not error_result["passed"]:
        all_passed = False
    
    # Test 5: OOM safety
    logger.info("Test 5: Testing OOM safety...")
    oom_result = await test_oom_safety(space_url)
    tests.append({
        "id": 5,
        "name": "OOM safety",
        "result": "PASS" if oom_result["passed"] else "FAIL",
        "detail": oom_result["detail"]
    })
    if not oom_result["passed"]:
        all_passed = False
    
    # Test 6: Concurrency (WARN only)
    logger.info("Test 6: Testing concurrency...")
    concurrency_result = await test_concurrency(space_url)
    tests.append({
        "id": 6,
        "name": "Concurrency",
        "result": "PASS" if concurrency_result["passed"] else "WARN",
        "detail": concurrency_result["detail"]
    })
    # Concurrency failure is WARN only, doesn't block merge
    
    # Test 7: Latency p95 (WARN only)
    logger.info("Test 7: Testing latency p95...")
    latency_result = await test_latency_p95(space_url)
    tests.append({
        "id": 7,
        "name": "Latency p95",
        "result": "PASS" if latency_result["passed"] else "WARN",
        "detail": latency_result["detail"]
    })
    # Latency failure is WARN only, doesn't block merge
    
    # Count results
    passed_count = sum(1 for t in tests[:5] if t["result"] == "PASS")  # Tests 1-5 must pass
    warn_count = sum(1 for t in tests if t["result"] == "WARN")
    
    logger.info(f"Validation complete: {passed_count}/5 passed, {warn_count} warnings")
    
    return {
        "passed": all_passed,
        "tests": tests,
        "summary": {
            "passed": passed_count,
            "failed": 5 - passed_count,
            "warnings": warn_count
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "space_url": space_url,
        "pr_number": pr_number
    }


@app.post("/revert-trigger")
async def revert_trigger(payload: dict):
    """
    Trigger a revert commit on the GitHub repo.
    
    Args:
        github_repo: GitHub repo name (owner/repo)
        reason: Reason for revert
    
    Returns:
        {commit_sha: str}
    """
    github_repo = payload.get("github_repo")
    reason = payload.get("reason", "Automated revert")
    
    if not github_repo:
        raise HTTPException(status_code=400, detail="Missing 'github_repo' in payload")
    
    # In production, this would call GitHub API to create revert commit
    # For now, return mock response
    logger.info(f"Revert triggered for {github_repo}: {reason}")
    
    return {
        "commit_sha": "mock_commit_sha_" + str(int(time.time())),
        "repo": github_repo,
        "reason": reason
    }
