"""Explicit review and application of user-supplied patches, never model output."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
from typing import Any

from .catalog import by_tool

MAX_PATCH_BYTES = 2 * 1024 * 1024


def _git_apply(root: Path, patch: bytes, *options: str) -> subprocess.CompletedProcess[bytes]:
    # Do not let Git discover the enclosing All-in-One repository: otherwise
    # git apply run in a subdirectory can silently ignore project-relative paths.
    env = os.environ.copy()
    for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'GIT_PREFIX'):
        env.pop(key, None)
    env['GIT_CEILING_DIRECTORIES'] = str(root.parent)
    try:
        return subprocess.run(['git', 'apply', '--no-index', *options, '-'], cwd=root, input=patch,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30, check=False, env=env)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f'git apply unavailable or timed out: {exc}') from exc


def review_patch(runtime: Any, tool: str, patch_path: Path, *, apply: bool = False,
                 approved: bool = False, digest: str | None = None, reverse: bool = False) -> dict[str, Any]:
    spec = by_tool().get(tool)
    if spec is None:
        raise ValueError('unknown tool')
    if spec.name == 'gpt4free' and not runtime.config.get('allow_unofficial_providers', False):
        raise ValueError('unofficial providers are disabled in configuration')
    root = runtime.resolve_repo(spec.name)
    if root is None:
        raise ValueError('project source unavailable')
    try:
        with patch_path.open('rb') as f:
            patch = f.read(MAX_PATCH_BYTES + 1)
    except OSError as exc:
        raise ValueError(f'cannot read patch: {exc}') from exc
    if not patch or len(patch) > MAX_PATCH_BYTES:
        raise ValueError('patch must be non-empty and no larger than 2 MiB')
    sha = hashlib.sha256(patch).hexdigest()
    if apply and (not approved or digest != sha):
        raise ValueError('applying requires --approved and the exact reviewed --digest')
    # A patch can alter executable code, delete files or modify symlinks: inspection is not a safety proof.
    direction = ('--reverse',) if reverse else ()
    check = _git_apply(root, patch, *direction, '--check')
    summary = _git_apply(root, patch, *direction, '--stat')
    result: dict[str, Any] = {'tool': tool, 'sha256': sha, 'applicable': check.returncode == 0,
                              'stat': summary.stdout.decode('utf-8', errors='replace'),
                              'check_error': check.stderr.decode('utf-8', errors='replace'),
                              'applied': False, 'direction': 'reverse' if reverse else 'forward',
                              'note': 'Inspect the patch itself. Applicability is not a test, security review, or backup.'}
    if apply and check.returncode == 0:
        change = _git_apply(root, patch, *direction)
        result['applied'] = change.returncode == 0
        result['apply_error'] = change.stderr.decode('utf-8', errors='replace')
    return result


def test_patch(runtime: Any, tool: str, patch_path: Path, image: str, command: list[str], *,
               approved: bool = False, timeout: int = 60) -> dict[str, Any]:
    """Copy a project into a temporary directory and test the patch in offline Docker."""
    import shutil
    import tempfile
    from .sandbox import sandbox_command

    if not approved:
        raise ValueError('patch testing requires explicit approval')
    spec = by_tool().get(tool)
    if not spec:
        raise ValueError('unknown tool')
    if spec.name == 'gpt4free' and not runtime.config.get('allow_unofficial_providers', False):
        raise ValueError('unofficial providers are disabled in configuration')
    source = runtime.resolve_repo(spec.name)
    if source is None:
        raise ValueError('project source unavailable')
    with patch_path.open('rb') as f:
        patch = f.read(MAX_PATCH_BYTES + 1)
    if not patch or len(patch) > MAX_PATCH_BYTES:
        raise ValueError('patch must be non-empty and no larger than 2 MiB')
    with tempfile.TemporaryDirectory(prefix='all-in-one-patch-') as temp:
        Path(temp).chmod(0o755)
        copied = Path(temp) / 'project'
        # Preserve symlinks rather than following them into unrelated host directories.
        shutil.copytree(source, copied, symlinks=True,
                        ignore=shutil.ignore_patterns('.git', '.runtime', '.venv', 'node_modules', '__pycache__'))
        check = _git_apply(copied, patch, '--check')
        if check.returncode != 0:
            return {'ok': False, 'sha256': hashlib.sha256(patch).hexdigest(), 'stage': 'check',
                    'error': check.stderr.decode('utf-8', errors='replace')}
        applied = _git_apply(copied, patch)
        if applied.returncode != 0:
            return {'ok': False, 'sha256': hashlib.sha256(patch).hexdigest(), 'stage': 'apply',
                    'error': applied.stderr.decode('utf-8', errors='replace')}
        class CopiedRuntime:
            config = runtime.config
            def resolve_repo(self, name: str) -> Path | None:
                return copied if name == spec.name else None
        result = sandbox_command(CopiedRuntime(), tool, image, command, approved=True, timeout=timeout)
        return {'ok': result['ok'], 'sha256': hashlib.sha256(patch).hexdigest(),
                'test': result, 'note': 'Only this copied snapshot was tested; source and image may change before application.'}
