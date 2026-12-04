"""CLI and stdio MCP server for standalone All-in-One package."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import sys

from .catalog import ALL_IN_ONE_REPOS
from .runtime import AllInOneRuntime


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
    for line in sys.stdin:
        raw = line.strip()
        if not raw:
            continue
        req = json.loads(raw)
        method, req_id, params = req.get("method"), req.get("id"), req.get("params") or {}
        if method == "initialize":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"protocolVersion": "2024-11-05", "serverInfo": {"name": "all-in-one-ai", "version": "0.2.0"}, "capabilities": {"tools": {}}}}
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"tools": tools}}
        elif method == "tools/call":
            name = str(params.get("name", ""))
            args = dict(params.get("arguments") or {})
            if name == "all_in_one_run":
                out = rt.run_task(str(args["goal"]))
            elif name == "all_in_one_bootstrap":
                out = rt.bootstrap()
            elif name == "all_in_one_evolve":
                out = rt.plan_evolution(
                    target=str(args.get("target", "prompt")),
                    dry_run=bool(args.get("dry_run", True)),
                    approved=bool(args.get("approved", False)),
                )
            else:
                out = rt.invoke(name, action=str(args.get("action", "inspect")), dry_run=bool(args.get("dry_run", True)), approved=bool(args.get("approved", False)))
            resp = {"jsonrpc": "2.0", "id": req_id, "result": {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}}
        else:
            resp = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}
        sys.stdout.write(json.dumps(resp) + "\n")
        sys.stdout.flush()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="all-in-one", description="Standalone All-in-One agent & self-evolution CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("catalog")
    sub.add_parser("tools")
    sub.add_parser("bootstrap")
    sub.add_parser("mcp")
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
