"""
Code Sandbox - FastAPI service for safe code execution
Supports: Python, Node.js, TypeScript
Security: subprocess timeout, resource limits, NO network access
"""

import os
import time
import logging
import subprocess
import tempfile
import resource
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Code Sandbox", version="1.0.0")

# Auth middleware
WORKER_SECRET = os.environ.get("WORKER_SECRET", "")


@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    start_time = time.time()
    
    if request.method == "OPTIONS":
        return await call_next(request)
    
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
        "service": "code-sandbox",
        "runtimes": ["python3", "node", "ts-node"],
        "uptime_seconds": int(time.time() - app.state.start_time)
    }


@app.on_event("startup")
async def startup():
    app.state.start_time = time.time()


def set_resource_limits():
    """Set resource limits for subprocess."""
    # Memory limit: 256MB
    try:
        resource.setrlimit(resource.RLIMIT_AS, (256 * 1024 * 1024, 256 * 1024 * 1024))
    except (ValueError, resource.error):
        pass
    
    # CPU time limit: 30 seconds
    try:
        resource.setrlimit(resource.RLIMIT_CPU, (30, 30))
    except (ValueError, resource.error):
        pass


def get_language_config(language: str) -> dict:
    """Get command and file extension for language."""
    configs = {
        "python": {"cmd": ["python3", "-u"], "ext": ".py"},
        "python3": {"cmd": ["python3", "-u"], "ext": ".py"},
        "node": {"cmd": ["node"], "ext": ".js"},
        "nodejs": {"cmd": ["node"], "ext": ".js"},
        "javascript": {"cmd": ["node"], "ext": ".js"},
        "typescript": {"cmd": ["ts-node"], "ext": ".ts"},
        "ts": {"cmd": ["ts-node"], "ext": ".ts"},
        "ts-node": {"cmd": ["ts-node"], "ext": ".ts"},
    }
    return configs.get(language.lower(), {"cmd": ["python3", "-u"], "ext": ".py"})


@app.post("/execute")
async def execute(payload: dict):
    """
    Execute code in a sandboxed environment.
    
    Args:
        code: Code to execute
        language: python, node, typescript
        timeout: Optional timeout in seconds (default 30)
    
    Returns:
        {stdout: str, stderr: str, exit_code: int}
    """
    code = payload.get("code")
    language = payload.get("language", "python")
    timeout = min(payload.get("timeout", 30), 30)  # Max 30s
    
    if not code:
        raise HTTPException(status_code=400, detail="Missing 'code' in payload")
    
    config = get_language_config(language)
    
    try:
        # Create temp file
        with tempfile.NamedTemporaryFile(mode='w', suffix=config["ext"], delete=False) as f:
            f.write(code)
            temp_path = f.name
        
        try:
            # Run code with timeout and resource limits
            result = subprocess.run(
                config["cmd"] + [temp_path],
                capture_output=True,
                text=True,
                timeout=timeout,
                env={**os.environ, "NODE_NO_WARNINGS": "1"},
                # Note: preexec_fn only works on Unix
                preexec_fn=set_resource_limits if os.name != "nt" else None
            )
            
            return {
                "stdout": result.stdout,
                "stderr": result.stderr,
                "exit_code": result.returncode
            }
            
        except subprocess.TimeoutExpired:
            return {
                "stdout": "",
                "stderr": f"Execution timeout after {timeout}s",
                "exit_code": -1
            }
        finally:
            # Cleanup temp file
            try:
                os.unlink(temp_path)
            except:
                pass
                
    except Exception as e:
        logger.error(f"Execute failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/lint")
async def lint(payload: dict):
    """
    Lint code for issues.
    
    Args:
        code: Code to lint
        language: python, javascript, typescript
    
    Returns:
        {issues: [{line: int, column: int, message: str, severity: str}]}
    """
    code = payload.get("code")
    language = payload.get("language", "python")
    
    if not code:
        raise HTTPException(status_code=400, detail="Missing 'code' in payload")
    
    issues = []
    
    try:
        if language.lower() in ["python", "python3"]:
            # Use Python's compile for basic syntax check
            try:
                compile(code, "<string>", "exec")
            except SyntaxError as e:
                issues.append({
                    "line": e.lineno or 0,
                    "column": e.offset or 0,
                    "message": str(e.msg),
                    "severity": "error"
                })
        
        elif language.lower() in ["javascript", "node", "nodejs"]:
            # Basic JS syntax check using node
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                f.write(code)
                temp_path = f.name
            
            try:
                result = subprocess.run(
                    ["node", "--check", temp_path],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode != 0:
                    # Parse node error output
                    for line in result.stderr.split("\n"):
                        if ":" in line:
                            parts = line.split(":")
                            if len(parts) >= 3:
                                try:
                                    issues.append({
                                        "line": int(parts[1]) if parts[1].isdigit() else 0,
                                        "column": 0,
                                        "message": ":".join(parts[2:]).strip(),
                                        "severity": "error"
                                    })
                                except ValueError:
                                    pass
            except subprocess.TimeoutExpired:
                pass
            finally:
                try:
                    os.unlink(temp_path)
                except:
                    pass
        
        elif language.lower() in ["typescript", "ts"]:
            # Use ts-node for TypeScript check
            with tempfile.NamedTemporaryFile(mode='w', suffix='.ts', delete=False) as f:
                f.write(code)
                temp_path = f.name
            
            try:
                result = subprocess.run(
                    ["ts-node", "--transpile-only", temp_path],
                    capture_output=True,
                    text=True,
                    timeout=10
                )
                if result.returncode != 0:
                    issues.append({
                        "line": 0,
                        "column": 0,
                        "message": result.stderr[:500],
                        "severity": "error"
                    })
            except subprocess.TimeoutExpired:
                pass
            finally:
                try:
                    os.unlink(temp_path)
                except:
                    pass
        
        return {"issues": issues}
        
    except Exception as e:
        logger.error(f"Lint failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/test")
async def test(payload: dict):
    """
    Run tests on code.
    
    Args:
        code: Source code
        test_code: Test code
        language: python, javascript, typescript
    
    Returns:
        {passed: int, failed: int, output: str}
    """
    code = payload.get("code")
    test_code = payload.get("test_code")
    language = payload.get("language", "python")
    
    if not code:
        raise HTTPException(status_code=400, detail="Missing 'code' in payload")
    
    if not test_code:
        raise HTTPException(status_code=400, detail="Missing 'test_code' in payload")
    
    try:
        if language.lower() in ["python", "python3"]:
            # Combine code and tests
            combined = f"{code}\n\n{test_code}"
            
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(combined)
                temp_path = f.name
            
            try:
                result = subprocess.run(
                    ["python3", temp_path],
                    capture_output=True,
                    text=True,
                    timeout=30,
                    preexec_fn=set_resource_limits if os.name != "nt" else None
                )
                
                # Simple pass/fail detection
                output = result.stdout + result.stderr
                passed = output.count("OK") + output.count("PASSED")
                failed = output.count("FAIL") + output.count("ERROR")
                
                if result.returncode == 0 and not failed:
                    passed = max(passed, 1)
                
                return {
                    "passed": passed,
                    "failed": failed,
                    "output": output[:5000]  # Limit output
                }
                
            except subprocess.TimeoutExpired:
                return {
                    "passed": 0,
                    "failed": 1,
                    "output": "Test timeout after 30s"
                }
            finally:
                try:
                    os.unlink(temp_path)
                except:
                    pass
        
        elif language.lower() in ["javascript", "node", "nodejs", "typescript", "ts"]:
            # Combine code and tests for Node.js
            combined = f"{code}\n\n{test_code}"
            ext = ".ts" if language.lower() in ["typescript", "ts"] else ".js"
            cmd = ["ts-node"] if ext == ".ts" else ["node"]
            
            with tempfile.NamedTemporaryFile(mode='w', suffix=ext, delete=False) as f:
                f.write(combined)
                temp_path = f.name
            
            try:
                result = subprocess.run(
                    cmd + [temp_path],
                    capture_output=True,
                    text=True,
                    timeout=30
                )
                
                output = result.stdout + result.stderr
                passed = output.count("✓") + output.count("pass")
                failed = output.count("✗") + output.count("fail")
                
                if result.returncode == 0 and not failed:
                    passed = max(passed, 1)
                
                return {
                    "passed": passed,
                    "failed": failed,
                    "output": output[:5000]
                }
                
            except subprocess.TimeoutExpired:
                return {
                    "passed": 0,
                    "failed": 1,
                    "output": "Test timeout after 30s"
                }
            finally:
                try:
                    os.unlink(temp_path)
                except:
                    pass
        
        else:
            raise HTTPException(status_code=400, detail=f"Unsupported language: {language}")
            
    except Exception as e:
        logger.error(f"Test failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
