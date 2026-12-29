"""A saída capturada das entradas da CLI é UTF-8 em qualquer codepage.

No Windows, um processo com a saída num pipe escreve na codepage da localidade (cp1252):
``✓`` derruba o comando e os acentos chegam corrompidos a quem lê UTF-8. O filho roda aqui
com cp1252 à força, para o defeito aparecer nos três sistemas.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from scripts.empacotamento.smoke_native import ambiente_isolado

RAIZ = Path(__file__).resolve().parents[3]


@pytest.mark.parametrize(
    ("modulo", "argumentos", "esperado"),
    [
        ("cli.unificada", ["doctor"], "✓ Python"),
        ("cli.unificada", ["--json", "doctor"], "acessível"),
        ("cli.unificada", ["--help"], "páginas"),
        ("cli", ["--help"], "página"),
        ("launcher", ["--action", "inexistente"], "Ação desconhecida"),
    ],
)
def test_saida_capturada_e_utf8(tmp_path, modulo, argumentos, esperado):
    resultado = subprocess.run(
        [sys.executable, "-m", f"felixo_notion_mcp.api.{modulo}", *argumentos],
        capture_output=True,
        cwd=RAIZ,
        env={
            **os.environ,
            **ambiente_isolado(tmp_path),
            "PYTHONPATH": str(RAIZ / "src"),
            "PYTHONIOENCODING": "cp1252",
            "PYTHONUTF8": "0",
            # O doctor consulta o origin/main; a suíte não baixa nada para o checkout.
            "GIT_ALLOW_PROTOCOL": "file",
        },
        timeout=60,
        check=False,
    )

    assert esperado in (resultado.stdout + resultado.stderr).decode("utf-8")
