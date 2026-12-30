"""Roda ``tests/hospedado`` num processo à parte.

O Django aceita um ``settings`` por processo, e o app local e o hospedado têm cada um o seu.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("django")
pytest.importorskip("cryptography")

RAIZ = Path(__file__).resolve().parents[2]


def test_suite_do_servidor_hospedado():
    resultado = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/hospedado"],
        cwd=RAIZ,
        env={**os.environ, "PYTHONUTF8": "1"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    assert resultado.returncode == 0, resultado.stdout[-6000:] + resultado.stderr[-2000:]
