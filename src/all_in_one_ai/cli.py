"""CLI and stdio MCP server for standalone All-in-One package."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import sys

from .catalog import ALL_IN_ONE_REPOS
from .runtime import AllInOneRuntime, AllInOneMemory
from .workbench import execute_project, project_health, source_search
from .sandbox import sandbox_command, compare_projects
from .coordinator import run_workflow, workflow_preview
from .diagnostics import doctor
from .review import review_patch, test_patch
from pathlib import Path


def _serve_mcp(rt: AllInOneRuntime) -> None:
    tools = [
        {
            "name": "all_in_one_run",
            "description": "Seed skills, recall FTS5 memory, inspect runtimes, and crystallize trajectories.",
            "inputSchema": {"type": "object", "properties": {"goal": {"type": "string"}}, "required": ["goal"]},
        },
        {
            "name": "all_in_one_bootstrap",
            "description": "Seed FTS5 memory from real superpowers, voyager, a-evolve, ultron, and ouroboros repos.",
            "inputSchema": {"type": "object", "properties": {}},
        },
        {
            "name": "all_in_one_evolve",
            "description": "Plan an Ouroboros-gated evolution step across textgrad, EvoAgentX, openevolve, or evolver.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "target": {"type": "string", "default": "prompt"},
                    "dry_run": {"type": "boolean", "default": True},
                    "approved": {"type": "boolean", "default": False},
                },
            },
        },
    ] + rt.export_mcp_tools()
    tools.extend([
        {"name": "all_in_one_health", "description": "Report source availability for all projects.",
         "inputSchema": {"type": "object", "properties": {}}},
        {"name": "all_in_one_search", "description": "Search bundled source code as untrusted reference material.",
         "inputSchema": {"type": "object", "properties": {"query": {"type": "string"},
                         "tool": {"type": "string"}, "limit": {"type": "integer"}}, "required": ["query"]}},
    ])
    for line in sys.stdin:
        if not line.strip():
            continue
        req_id = None
        try:
            req = json.loads(line)
            if not isinstance(req, dict):
                raise ValueError("request must be an object")
            method, req_id, params = req.get("method"), req.get("id"), req.get("params") or {}
            if method == "notifications/initialized":
                continue
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05", "serverInfo": {"name": "all-in-one-ai", "version": "0.2.0"}, "capabilities": {"tools": {}}}
            elif method == "tools/list":
                result = {"tools": tools}
            elif method == "tools/call":
                name = str(params.get("name", ""))
                args = dict(params.get("arguments") or {})
                if name == "all_in_one_run":
                    out = rt.run_task(str(args["goal"]))
                elif name == "all_in_one_bootstrap":
                    out = rt.bootstrap()
                elif name == "all_in_one_health":
                    out = project_health(rt)
                elif name == "all_in_one_search":
                    out = source_search(rt, str(args["query"]), args.get("tool"), int(args.get("limit", 30)))
                elif name == "all_in_one_evolve":
                    out = rt.plan_evolution(target=str(args.get("target", "prompt")),
                                            dry_run=bool(args.get("dry_run", True)),
                                            approved=bool(args.get("approved", False)))
                elif name in {r.tool_name for r in ALL_IN_ONE_REPOS}:
                    out = rt.invoke(name, action=str(args.get("action", "inspect")),
                                    dry_run=bool(args.get("dry_run", True)), approved=bool(args.get("approved", False)))
                else:
                    raise ValueError(f"Unknown tool: {name}")
                result = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
            else:
                if req_id is not None:
                    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}}) + "\n")
                    sys.stdout.flush()
                continue
            if req_id is not None:
                sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "result": result}) + "\n")
                sys.stdout.flush()
        except (ValueError, KeyError, TypeError, RuntimeError) as exc:
            code = -32700 if isinstance(exc, json.JSONDecodeError) else -32602
            sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": str(exc)}}) + "\n")
            sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="all-in-one", description="Standalone All-in-One agent & self-evolution CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog")
    sub.add_parser("tools")
    sub.add_parser("bootstrap")
    sub.add_parser("mcp")
    sub.add_parser("health", help="Check all bundled source trees")
    dashboard = sub.add_parser("dashboard", help="Serve a read-only project dashboard")
    dashboard.add_argument("--host", default="127.0.0.1")
    dashboard.add_argument("--port", type=int, default=8765)
    dashboard.add_argument("--allow-remote", action="store_true", help="Allow binding beyond loopback (no authentication)")
    history = sub.add_parser("history", help="Show recent local task and workflow trajectories")
    history.add_argument("--limit", type=int, default=20)
    recall = sub.add_parser("recall", help="Search local memory")
    recall.add_argument("query")
    recall.add_argument("--limit", type=int, default=5)
    patch = sub.add_parser("patch", help="Review or explicitly apply a user-supplied patch")
    patch.add_argument("--tool", required=True)
    patch.add_argument("--file", required=True)
    patch.add_argument("--apply", action="store_true")
    patch.add_argument("--reverse", action="store_true", help="Check or apply the reverse of the patch")
    patch.add_argument("--approved", action="store_true")
    patch.add_argument("--digest", help="SHA-256 of reviewed patch bytes")
    patch_test = sub.add_parser("patch-test", help="Test a patch on a temporary project copy in offline Docker")
    patch_test.add_argument("--tool", required=True)
    patch_test.add_argument("--file", required=True)
    patch_test.add_argument("--image", required=True)
    patch_test.add_argument("--approved", action="store_true")
    patch_test.add_argument("--timeout", type=int, default=60)
    patch_test.add_argument("command_args", nargs=argparse.REMAINDER)
    workflow = sub.add_parser("workflow", help="Run a coordinated workflow from a JSON file")
    workflow.add_argument("file", help="Path to a trusted workflow JSON file")
    workflow.add_argument("--execute", action="store_true", help="Run configured jobs in Docker")
    workflow.add_argument("--approved", action="store_true", help="Explicitly approve all jobs")
    workflow.add_argument("--check", action="store_true", help="Validate and fingerprint without running or writing memory")
    workflow.add_argument("--approval-digest", help="Require the reviewed workflow SHA-256 digest")
    diag = sub.add_parser("doctor", help="Check local dependencies and source availability")
    diag.add_argument("--probe-ollama", action="store_true", help="Contact configured Ollama server")
    search = sub.add_parser("search", help="Search source code across projects")
    search.add_argument("query")
    search.add_argument("--tool")
    search.add_argument("--limit", type=int, default=30)
    execute = sub.add_parser("exec", help="Run an explicitly approved command in a project (not sandboxed)")
    execute.add_argument("--tool", required=True)
    execute.add_argument("--approved", action="store_true")
    execute.add_argument("--timeout", type=int, default=60)
    execute.add_argument("command_args", nargs=argparse.REMAINDER)
    sandbox = sub.add_parser("sandbox", help="Run a command in an offline Docker container")
    sandbox.add_argument("--tool", required=True)
    sandbox.add_argument("--image", required=True, help="Locally available Docker image")
    sandbox.add_argument("--approved", action="store_true")
    sandbox.add_argument("--timeout", type=int, default=60)
    sandbox.add_argument("command_args", nargs=argparse.REMAINDER)
    compare = sub.add_parser("compare", help="Compare exit codes for the same command on two projects")
    compare.add_argument("--baseline", required=True)
    compare.add_argument("--candidate", required=True)
    compare.add_argument("--image", required=True)
    compare.add_argument("--approved", action="store_true")
    compare.add_argument("--timeout", type=int, default=60)
    compare.add_argument("command_args", nargs=argparse.REMAINDER)
    inv = sub.add_parser("invoke")
    inv.add_argument("--tool", required=True)
    inv.add_argument("--action", default="inspect")
    evo = sub.add_parser("evolve")
    evo.add_argument("--target", default="prompt")
    evo.add_argument("--dry-run", action="store_true", default=True)
    evo.add_argument("--execute", action="store_true", default=False)
    evo.add_argument("--approved", action="store_true", default=False)
    run_p = sub.add_parser("run")
    run_p.add_argument("--goal", required=True)
    run_p.add_argument("--provider", default="dry_run")

    args = parser.parse_args(argv)
    rt = AllInOneRuntime()
    if args.command == "dashboard":
        from .dashboard import serve
        if args.host not in ('127.0.0.1', 'localhost', '::1') and not args.allow_remote:
            print('Non-loopback binding requires --allow-remote; dashboard has no authentication', file=sys.stderr)
            return 2
        if not 1 <= args.port <= 65535:
            print('port must be between 1 and 65535', file=sys.stderr)
            return 2
        serve(rt, args.host, args.port)
        return 0
    if args.command == "patch-test":
        command = args.command_args
        if command and command[0] == "--":
            command = command[1:]
        try:
            result = test_patch(rt, args.tool, Path(args.file), args.image, command,
                                approved=args.approved, timeout=args.timeout)
        except (ValueError, OSError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2))
        return 0 if result['ok'] else 2
    if args.command == "patch":
        try:
            result = review_patch(rt, args.tool, Path(args.file), apply=args.apply,
                                  approved=args.approved, digest=args.digest, reverse=args.reverse)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2))
        return 0 if result['applicable'] and (not args.apply or result['applied']) else 2
    if args.command in {"history", "recall"}:
        if not 1 <= args.limit <= 100:
            print("limit must be between 1 and 100", file=sys.stderr)
            return 2
        memory = AllInOneMemory(rt.db_path, cache_limit=max(100, int(rt.config.get('max_memory_cache_items', 256))))
        try:
            data = memory.recent_trajectories(args.limit) if args.command == 'history' else memory.recall(args.query, args.limit)
        finally:
            memory.close()
        print(json.dumps({'items': data}, indent=2))
        return 0
    if args.command == "workflow":
        try:
            with open(args.file, encoding="utf-8") as stream:
                definition = json.load(stream)
            if args.check and (args.execute or args.approved or args.approval_digest):
                raise ValueError("--check cannot be combined with execution or approval flags")
            result = workflow_preview(rt, definition) if args.check else run_workflow(
                rt, definition, execute=args.execute, approved=args.approved, approval_digest=args.approval_digest)
        except (ValueError, OSError) as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2))
        return 0 if result.get("status") != "failed" else 2
    if args.command == "doctor":
        print(json.dumps(doctor(rt, probe_ollama=args.probe_ollama), indent=2))
        return 0
    if args.command == "health":
        print(json.dumps(project_health(rt), indent=2))
        return 0
    if args.command == "search":
        try:
            print(json.dumps(source_search(rt, args.query, args.tool, args.limit), indent=2))
            return 0
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
    if args.command == "exec":
        command = args.command_args
        if command and command[0] == "--":
            command = command[1:]
        try:
            result = execute_project(rt, args.tool, command, args.approved, args.timeout)
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2))
        return 0 if result["ok"] else 2
    if args.command in {"sandbox", "compare"}:
        command = args.command_args
        if command and command[0] == "--":
            command = command[1:]
        try:
            if args.command == "sandbox":
                result = sandbox_command(rt, args.tool, args.image, command,
                                         approved=args.approved, timeout=args.timeout)
                ok = result["ok"]
            else:
                result = compare_projects(rt, args.baseline, args.candidate, args.image, command,
                                          approved=args.approved, timeout=args.timeout)
                ok = result["comparable"] and result["candidate"]["ok"]
        except ValueError as exc:
            print(str(exc), file=sys.stderr)
            return 2
        print(json.dumps(result, indent=2))
        return 0 if ok else 2
    if args.command == "catalog":
        print(json.dumps({"count": len(ALL_IN_ONE_REPOS), "repos": [asdict(r) for r in ALL_IN_ONE_REPOS]}, indent=2))
        return 0
    if args.command == "tools":
        print(json.dumps({"count": len(ALL_IN_ONE_REPOS), "tools": rt.export_mcp_tools()}, indent=2))
        return 0
    if args.command == "bootstrap":
        print(json.dumps(rt.bootstrap(), indent=2))
        return 0
    if args.command == "invoke":
        res = rt.invoke(args.tool, action=args.action, dry_run=True)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 2
    if args.command == "evolve":
        dry = not args.execute
        res = rt.plan_evolution(target=args.target, dry_run=dry, approved=args.approved)
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 2
    if args.command == "run":
        print(json.dumps(rt.run_task(args.goal, provider=args.provider), indent=2))
        return 0
    if args.command == "mcp":
        _serve_mcp(rt)
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
