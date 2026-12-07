"""Local readiness diagnostics; network probing is opt-in."""
from __future__ import annotations

import shutil
import sqlite3
import sys
from typing import Any

from .engine import ModelDiscovery
from .workbench import project_health


def doctor(runtime: Any, *, probe_ollama: bool = False) -> dict[str, Any]:
    checks: dict[str, Any] = {
        'python': {'version': sys.version.split()[0], 'ok': sys.version_info >= (3, 10)},
        'docker': {'available': shutil.which('docker') is not None,
                   'note': 'CLI presence does not verify daemon, image, or permissions.'},
        'ollama': {'probed': False, 'note': 'Use --probe-ollama to query the configured server.'},
    }
    try:
        with sqlite3.connect(':memory:') as conn:
            conn.execute('CREATE VIRTUAL TABLE fts_check USING fts5(content)')
        checks['sqlite_fts5'] = {'ok': True, 'version': sqlite3.sqlite_version}
    except sqlite3.Error as exc:
        checks['sqlite_fts5'] = {'ok': False, 'error': str(exc)}
    if probe_ollama:
        checks['ollama'] = {'probed': True, **ModelDiscovery.probe_ollama(str(runtime.config.get('ollama_base_url', 'http://127.0.0.1:11434')))}
    health = project_health(runtime)
    checks['source_trees'] = {'present': sum(p['available'] for p in health['projects']),
                              'total': health['count'], 'note': health['note']}
    return {'checks': checks, 'note': 'Diagnostic checks do not install or execute upstream projects.'}
