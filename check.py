import json, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))

passes, fails, warns = 0, 0, 0

def p(label, cond, warning=False):
    global passes, fails, warns
    if cond:
        print(f"  PASS  {label}")
        passes += 1
    elif warning:
        print(f"  WARN  {label}")
        warns += 1
    else:
        print(f"  FAIL  {label}")
        fails += 1

def file_contains(path, text):
    try:
        return text in open(path, encoding="utf-8", errors="ignore").read()
    except:
        return False

def word_count(path):
    try:
        return len(open(path, encoding="utf-8", errors="ignore").read().split())
    except:
        return 0

print("\n=== SHARED FILES ===")
p("shared/notify.py exists", os.path.exists("shared/notify.py"))
if os.path.exists("shared/notify.py"):
    for fn in ["notify_info","notify_warn","notify_fatal","notify_status"]:
        p(f"  notify.py  def {fn}", file_contains("shared/notify.py", f"def {fn}"))

p("shared/mem_client.py exists", os.path.exists("shared/mem_client.py"))
if os.path.exists("shared/mem_client.py"):
    for m in ["search_memory","write_fact","get_session","append_session",
              "cache_set","cache_get","save_artifact","get_artifact",
              "register_space","get_space_registry"]:
        p(f"  mem_client def {m}", file_contains("shared/mem_client.py", f"def {m}"))

print("\n=== AGENT ENTRIES ===")
agents_path = "part3-agents/openclaw-agent-entries.json"
agent_ids = []
try:
    raw = json.load(open(agents_path, encoding="utf-8"))
    p("agents JSON valid", True)
    lst = raw if isinstance(raw, list) else \
          raw.get("list", raw.get("agents", {}).get("list", \
          next((v for v in raw.values() if isinstance(v, list)), [])))
    agent_ids = [a.get("id","?") for a in lst] if isinstance(lst, list) else []
    p(f"exactly 5 agents (found {len(agent_ids)})", len(agent_ids) == 5)
    for eid in ["nexus","coder","researcher","keeper","builder"]:
        p(f"  agent id={eid}", eid in agent_ids)
except Exception as e:
    p("agents JSON valid", False)

print("\n=== SOUL.md CHECKS ===")
soul_checks = [
    ("nexus",      "I NEVER run exec"),
    ("coder",      "NEVER use exec on the VM directly"),
    ("researcher", "NEVER writes files"),
    ("keeper",     "NEVER run exec"),
    ("builder",    "NEVER push to main directly"),
]
for agent, phrase in soul_checks:
    path = f"part3-agents/workspaces/{agent}/SOUL.md"
    exists = os.path.exists(path)
    p(f"{agent}/SOUL.md exists", exists)
    if exists:
        p(f"  {agent} phrase present", file_contains(path, phrase))
        wc = word_count(path)
        p(f"  {agent} word count {wc} > 300", wc > 300)

print("\n=== SKILL FILES ===")
skill_map = {
    "nexus":      ["router.md","telegram.md","doctor.md"],
    "coder":      ["coding.md","testing.md","debug.md","fim.md"],
    "researcher": ["research.md","summarize.md"],
    "keeper":     ["memory.md","compress.md"],
    "builder":    ["deploy.md","self-grow.md"],
}
for agent, skills in skill_map.items():
    for skill in skills:
        p(f"{agent}/skills/{skill}", os.path.exists(f"part3-agents/workspaces/{agent}/skills/{skill}"))

print("\n=== DOCKERFILE CHECKS ===")
spaces = ["llm-worker","pdf-worker","embed-worker","browser-worker",
          "code-sandbox","media-worker","doctor-space"]
for s in spaces:
    df = f"part4-spaces/{s}/Dockerfile"
    ap = f"part4-spaces/{s}/app.py"
    p(f"{s}/Dockerfile exists", os.path.exists(df))
    p(f"{s}/app.py exists",     os.path.exists(ap))
    if os.path.exists(df):
        p(f"  {s} EXPOSE 7860", file_contains(df, "EXPOSE 7860"))
        bad = any(file_contains(df, x) for x in ["sk-","ghp_","Bearer ","password="])
        p(f"  {s} no hardcoded secrets", not bad)

print("\n=== OPENCLAW CONFIG ===")
cfg = "part2-vm/config/openclaw.json"
p("openclaw.json exists", os.path.exists(cfg))
if os.path.exists(cfg):
    p('  contains loopback', file_contains(cfg, "loopback"))
    still_placeholder = file_contains(cfg, "ROUTER_URL_FROM_PART1_BUILD_REPORT")
    p('  baseURL updated (not placeholder)', not still_placeholder, warning=True)

print("\n=== BUILD REPORTS ===")
for name, path in [
    ("part1-router.md",  "build-reports/part1-router.md"),
    ("part2-vm.md",      "build-reports/part2-vm.md"),
    ("part3-agents.md",  "build-reports/part3-agents.md"),
    ("part4-spaces.md",  "build-reports/part4-spaces.md"),
    ("part5-memory.md",  "build-reports/part5-memory.md"),
    ("part7-telegram.md","build-reports/part7-telegram.md"),
]:
    p(name, os.path.exists(path))

print("\n=== PART STATUS ===")
part_defs = [
    ("1 - CF Router",        "part1-router",  "build-reports/part1-router.md"),
    ("2 - Azure VM",         "part2-vm",      "build-reports/part2-vm.md"),
    ("3 - Agent Workspaces", "part3-agents",  "build-reports/part3-agents.md"),
    ("4 - HF Spaces",        "part4-spaces",  "build-reports/part4-spaces.md"),
    ("5 - Memory Stack",     "part5-memory",  "build-reports/part5-memory.md"),
    ("6 - Doctor CI/CD",     "part6-cicd",    "build-reports/part6-cicd.md"),
    ("7 - Telegram",         "part7-telegram","build-reports/part7-telegram.md"),
    ("8 - Builder Loop",     "part8-builder", "build-reports/part8-builder.md"),
]
complete = 0
print(f"  {'Part':<25} {'Folder':^14} {'Report':^14} Status")
print("  " + "-"*65)
for name, folder, report in part_defs:
    has_folder = os.path.exists(folder)
    has_report = os.path.exists(report)
    if has_folder and has_report:
        status = "COMPLETE"
        complete += 1
    elif has_folder:
        status = "IN PROGRESS"
    else:
        status = "NOT STARTED"
    print(f"  {name:<25} {'YES' if has_folder else 'NO':^14} {'YES' if has_report else 'NO':^14} {status}")

print(f"\n=== SUMMARY ===")
print(f"  PASS : {passes}  FAIL : {fails}  WARN : {warns}")
print(f"  Parts complete: {complete}/8")

if fails > 0:
    print("\n  NOT READY -- fix failures before provisioning")
    sys.exit(1)
elif warns > 0:
    print("\n  READY WITH WARNINGS -- review warnings above")
else:
    print("\n  ALL CLEAR -- ready to provision")
