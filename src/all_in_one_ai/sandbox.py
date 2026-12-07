"""Opt-in, offline Docker evaluation of commands against bundled source trees."""
from __future__ import annotations

import re
import subprocess
import tempfile
import time
from typing import Any
from uuid import uuid4

from .catalog import by_tool


def sandbox_command(runtime: Any, tool: str, image: str, command: list[str], *,
                    approved: bool = False, timeout: int = 60) -> dict[str, Any]:
    spec = by_tool().get(tool)
    if not spec:
        raise ValueError(f'unknown tool: {tool}')
    if spec.name == 'gpt4free' and not runtime.config.get('allow_unofficial_providers', False):
        raise ValueError('unofficial providers are disabled in configuration')
    if not approved:
        raise ValueError('sandbox execution requires explicit approval')
    if not image or image.startswith('-') or not re.fullmatch(r'[a-zA-Z0-9_./:@-]+', image):
        raise ValueError('invalid image name')
    if not command or not all(isinstance(arg, str) and arg for arg in command):
        raise ValueError('supply a non-empty command and arguments')
    if not 1 <= timeout <= 300:
        raise ValueError('timeout must be between 1 and 300 seconds')
    root = runtime.resolve_repo(spec.name)
    if root is None:
        raise ValueError(f'project not available: {spec.name}')
    if ',' in str(root):
        raise ValueError('project path cannot contain commas when using Docker mount syntax')
    name = 'all-in-one-' + uuid4().hex
    args = ['docker', 'run', '--rm', '--name', name, '--pull=never', '--network=none',
            '--read-only', '--cap-drop=ALL', '--security-opt=no-new-privileges',
            '--pids-limit=128', '--memory=1g', '--cpus=1', '--user=65534:65534',
            '--tmpfs', '/tmp:rw,nosuid,nodev,noexec,size=128m',
            '--mount', f'type=bind,src={root},dst=/project,readonly',
            '--workdir', '/project', image, *command]
    start = time.monotonic()
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        try:
            proc = subprocess.run(args, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr,
                                  timeout=timeout, check=False)
            code, timed_out, error = proc.returncode, False, None
        except subprocess.TimeoutExpired:
            code, timed_out, error = None, True, None
        except OSError as exc:
            code, timed_out, error = None, False, str(exc)
        finally:
            # Removing by name also stops a container whose Docker client timed out.
            # A daemon failure may prevent cleanup, so report that explicitly.
            try:
                subprocess.run(['docker', 'rm', '-f', name], stdin=subprocess.DEVNULL,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                         timeout=10, check=False)
                cleanup_attempted = True
            except (OSError, subprocess.TimeoutExpired):
                cleanup_attempted = False
        def output(stream: Any) -> str:
            stream.seek(0)
            return stream.read(65536).decode('utf-8', errors='replace')
        return {'ok': code == 0 and not timed_out and error is None, 'tool': tool,
                'image': image, 'command': command, 'returncode': code,
                'timed_out': timed_out, 'error': error, 'stdout': output(stdout),
                'stderr': output(stderr), 'duration_seconds': round(time.monotonic() - start, 3),
                'cleanup_attempted': cleanup_attempted, 'container_name': name,
                'note': 'Exit code only; Docker isolation is not a complete security boundary.'}


def compare_projects(runtime: Any, baseline: str, candidate: str, image: str, command: list[str], *,
                     approved: bool = False, timeout: int = 60) -> dict[str, Any]:
    """Run the same test against two projects; never modify or promote either."""
    # Validate both before running anything.
    for tool in (baseline, candidate):
        spec = by_tool().get(tool)
        if not spec or not runtime.resolve_repo(spec.name):
            raise ValueError(f'unknown or unavailable tool: {tool}')
        if spec.name == 'gpt4free' and not runtime.config.get('allow_unofficial_providers', False):
            raise ValueError('unofficial providers are disabled in configuration')
    before = sandbox_command(runtime, baseline, image, command, approved=approved, timeout=timeout)
    after = sandbox_command(runtime, candidate, image, command, approved=approved, timeout=timeout)
    # Infrastructure errors are not failed tests, and neither result proves improvement.
    comparable = all(not r['timed_out'] and not r['error'] and r['returncode'] not in (None, 125, 126, 127)
                     for r in (before, after))
    return {'baseline': before, 'candidate': after, 'comparable': comparable,
            'summary': 'Both passed' if comparable and before['ok'] and after['ok'] else
                       'Review exit codes and output' if comparable else 'Inconclusive: execution or infrastructure error',
            'promotion_performed': False}
