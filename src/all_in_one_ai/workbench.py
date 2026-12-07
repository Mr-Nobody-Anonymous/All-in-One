"""Source discovery and explicit local execution for the bundled projects.

Execution is deliberately CLI-only: this is not a sandbox or an automated agent.
"""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import tempfile
from typing import Any

from .catalog import ALL_IN_ONE_REPOS, by_tool

SKIP = {'.git', 'node_modules', '.venv', '__pycache__', 'dist', 'build', '.next', 'vendor'}
TEXT_SUFFIXES = {'.py', '.md', '.txt', '.json', '.yaml', '.yml', '.toml', '.js', '.ts', '.tsx', '.go', '.c', '.h', '.sh'}


def source_search(runtime: Any, query: str, tool: str | None = None, limit: int = 30) -> dict[str, Any]:
    """Search small source files without running or importing upstream code."""
    if not query.strip() or len(query) > 200:
        raise ValueError('query must contain 1-200 characters')
    if not 1 <= limit <= 100:
        raise ValueError('limit must be between 1 and 100')
    if tool is not None and tool not in by_tool():
        raise ValueError(f'unknown tool: {tool}')
    matches: list[dict[str, Any]] = []
    scanned = 0
    capped = False
    for repo in ALL_IN_ONE_REPOS:
        if tool and repo.tool_name != tool:
            continue
        root = runtime.resolve_repo(repo.name)
        if not root:
            continue
        for directory, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not d.startswith('.'))
            for name in sorted(files):
                path = Path(directory) / name
                if path.is_symlink() or path.suffix.lower() not in TEXT_SUFFIXES:
                    continue
                try:
                    if path.stat().st_size > 256_000:
                        continue
                    scanned += 1
                    for number, line in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
                        if query.casefold() in line.casefold():
                            matches.append({'tool': repo.tool_name, 'path': str(path.relative_to(root)), 'line': number, 'text': line.strip()[:300]})
                            if len(matches) >= limit:
                                capped = True
                                break
                except OSError:
                    continue
                if capped or scanned >= 20000:
                    return {'query': query, 'matches': matches, 'files_scanned': scanned, 'truncated': True}
    return {'query': query, 'matches': matches, 'files_scanned': scanned, 'truncated': False}


def project_health(runtime: Any) -> dict[str, Any]:
    projects = []
    for repo in ALL_IN_ONE_REPOS:
        path = runtime.resolve_repo(repo.name)
        present = [m for m in repo.source_modules if path and (path / m).exists()]
        projects.append({'name': repo.name, 'tool': repo.tool_name, 'category': repo.layer,
                         'available': bool(path), 'verified_modules': present,
                         'missing_modules': [m for m in repo.source_modules if m not in present],
                         'entrypoint_hint': repo.entrypoint_hint, 'caveat': repo.caveat,
                         'disabled': repo.name == 'gpt4free' and not runtime.config.get('allow_unofficial_providers', False)})
    return {'count': len(projects), 'projects': projects,
            'note': 'Source availability does not verify dependencies or runtime readiness.'}


def execute_project(runtime: Any, tool: str, command: list[str], approved: bool = False, timeout: int = 60) -> dict[str, Any]:
    """Run a user-provided argv in a project's directory, never through a shell.

    Approval is a consent flag, not an authorization or isolation mechanism.
    """
    spec = by_tool().get(tool)
    if not spec:
        raise ValueError(f'unknown tool: {tool}')
    if spec.name == 'gpt4free' and not runtime.config.get('allow_unofficial_providers', False):
        raise ValueError('unofficial providers are disabled in configuration')
    if not approved:
        raise ValueError('execution requires explicit --approved')
    if not command or not all(isinstance(arg, str) and arg for arg in command):
        raise ValueError('supply a non-empty command and arguments')
    if not 1 <= timeout <= 300:
        raise ValueError('timeout must be between 1 and 300 seconds')
    root = runtime.resolve_repo(spec.name)
    if not root:
        raise ValueError(f'project not available: {spec.name}')
    # Temporary files keep a noisy subprocess from consuming unlimited Python RAM.
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        try:
            result = subprocess.run(command, cwd=root, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                    timeout=timeout, check=False)
            code, timed_out = result.returncode, False
        except subprocess.TimeoutExpired:
            code, timed_out = None, True
        except OSError as exc:
            return {'ok': False, 'tool': tool, 'error': str(exc)}
        def read_output(stream: Any) -> str:
            stream.seek(0)
            return stream.read(65536).decode('utf-8', errors='replace')
        return {'ok': code == 0 and not timed_out, 'tool': tool, 'command': command,
                'returncode': code, 'timed_out': timed_out, 'stdout': read_output(stdout),
                'stderr': read_output(stderr), 'output_limit_bytes_per_stream': 65536,
                'warning': 'Ran on the host, not in a sandbox; child processes may survive a timeout.'}
