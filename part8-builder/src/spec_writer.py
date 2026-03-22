#!/usr/bin/env python3
import argparse, json, os, sys, time
from pathlib import Path

TEMPLATES_DIR = Path(__file__).parent.parent / "templates"
DEFAULT_OUTPUT = "/tmp/builder_spec"

SPACE_CONFIGS = {
    "echo-worker": {
        "template": "fastapi_base",
        "description": "Echo worker - returns input as output. Used for testing.",
        "endpoints": ["/process", "/health"],
        "input_schema": '{"text": "string"}',
        "output_schema": '{"echo": "string", "status": "ok"}',
        "requirements_extra": [],
        "test_payloads": [
            {"endpoint": "/process", "payload": {"text": "hello world"}, "expected_key": "echo"},
            {"endpoint": "/health", "payload": None, "expected_key": "status"},
        ],
    },
    "pdf-worker": {
        "template": "fastapi_base",
        "description": "PDF extraction worker.",
        "endpoints": ["/extract", "/health"],
        "input_schema": '{"file_url": "string"}',
        "output_schema": '{"text": "string", "status": "ok"}',
        "requirements_extra": ["pdfplumber", "pypdf"],
        "test_payloads": [{"endpoint": "/health", "payload": None, "expected_key": "status"}],
    },
    "embed-worker": {
        "template": "fastapi_base",
        "description": "Text embedding worker.",
        "endpoints": ["/embed", "/health"],
        "input_schema": '{"texts": ["string"]}',
        "output_schema": '{"embeddings": [[0.0]], "status": "ok"}',
        "requirements_extra": ["sentence-transformers", "faiss-cpu"],
        "test_payloads": [{"endpoint": "/health", "payload": None, "expected_key": "status"}],
    },
}

DEFAULT_CONFIG = {
    "template": "fastapi_base",
    "description": "Generic OpenClaw worker Space.",
    "endpoints": ["/process", "/health"],
    "input_schema": '{"data": "any"}',
    "output_schema": '{"result": "any", "status": "ok"}',
    "requirements_extra": [],
    "test_payloads": [
        {"endpoint": "/health", "payload": None, "expected_key": "status"},
        {"endpoint": "/process", "payload": {"data": "test"}, "expected_key": "result"},
    ],
}


def render_template(template_text, replacements):
    result = template_text
    for key, value in replacements.items():
        result = result.replace("{{" + key + "}}", str(value))
    return result


def write_spec(gap_type, output_dir, hf_username="", timestamp=0):
    config = SPACE_CONFIGS.get(gap_type, dict(DEFAULT_CONFIG))
    template_name = config["template"]
    template_path = TEMPLATES_DIR / template_name

    if not template_path.exists():
        template_path = TEMPLATES_DIR / "fastapi_base"

    os.makedirs(output_dir, exist_ok=True)

    if not timestamp:
        timestamp = int(time.time())
    if not hf_username:
        hf_username = os.environ.get("HF_USERNAME", "openclaw")

    space_name = f"worker-{gap_type}-{timestamp}"
    full_repo_id = f"{hf_username}/{space_name}"
    space_url = f"https://{hf_username}-{space_name}.hf.space"

    replacements = {
        "SPACE_NAME": space_name,
        "SPACE_TYPE": gap_type,
        "DESCRIPTION": config["description"],
        "ENDPOINTS": ", ".join(config["endpoints"]),
        "TIMESTAMP": str(timestamp),
        "HF_USERNAME": hf_username,
        "REPO_ID": full_repo_id,
    }

    generated = {}

    for fname in ["app.py", "Dockerfile"]:
        tmpl_file = template_path / fname
        if tmpl_file.exists():
            content = render_template(tmpl_file.read_text(), replacements)
            out_path = os.path.join(output_dir, fname)
            with open(out_path, "w") as f:
                f.write(content)
            generated[fname] = out_path

    base_reqs = ["fastapi", "uvicorn[standard]", "httpx", "pydantic"]
    all_reqs = base_reqs + config.get("requirements_extra", [])
    reqs_path = os.path.join(output_dir, "requirements.txt")
    with open(reqs_path, "w") as f:
        f.write("\n".join(all_reqs) + "\n")
    generated["requirements.txt"] = reqs_path

    test_payloads = config.get("test_payloads", DEFAULT_CONFIG["test_payloads"])
    test_path = os.path.join(output_dir, "test_payloads.json")
    with open(test_path, "w") as f:
        json.dump({"space_url": space_url, "tests": test_payloads}, f, indent=2)
    generated["test_payloads.json"] = test_path

    meta = {
        "gap_type": gap_type,
        "space_name": space_name,
        "repo_id": full_repo_id,
        "space_url": space_url,
        "hf_username": hf_username,
        "timestamp": timestamp,
    }
    meta_path = os.path.join(output_dir, "meta.json")
    with open(meta_path, "w") as f:
        json.dump(meta, f, indent=2)
    generated["meta.json"] = meta_path

    print(f"[spec_writer] Generated spec for type={gap_type!r}: {space_url}")
    return {**generated, "meta_data": meta}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--type", required=True)
    parser.add_argument("--output-dir", default=DEFAULT_OUTPUT)
    parser.add_argument("--hf-username", default="")
    parser.add_argument("--timestamp", type=int, default=0)
    args = parser.parse_args()
    result = write_spec(args.type, args.output_dir, args.hf_username, args.timestamp)
    print(json.dumps(result["meta_data"], indent=2))


if __name__ == "__main__":
    main()
