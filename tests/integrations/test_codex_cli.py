"""Provedor do Codex CLI com um ``codex`` de mentira no PATH: processo real, nenhuma conta."""

from __future__ import annotations

import os
import sys
import time

import pytest

from felixo_notion_mcp.integrations.codex_cli import ProvedorCodexCLI
from felixo_notion_mcp.integrations.openrouter import ProvedorErro, ProvedorIA

#: Devolve os argumentos e o prompt que recebeu, se a pasta em que abriu estiver vazia.
ECO = """
import sys
from pathlib import Path
argumentos = sys.argv[1:]
assert not list(Path().iterdir())
saida = Path(argumentos[argumentos.index("--output-last-message") + 1])
saida.write_bytes(" ".join(argumentos).encode() + b"\\n" + sys.stdin.buffer.read())
"""
SEM_LOGIN = "import sys; sys.exit(1)"
SEM_COTA = """
import sys
if sys.argv[1:] != ["login", "status"]:
    sys.exit("detalhe\\nERROR: usage limit reached")
"""


@pytest.fixture
def instalar_codex(tmp_path, monkeypatch):
    def instalar(codigo: str) -> None:
        (tmp_path / "codex.py").write_text(codigo, encoding="utf-8")
        chamada = f'"{sys.executable}" "{tmp_path / "codex.py"}"'
        if os.name == "nt":
            (tmp_path / "codex.cmd").write_text(f"@{chamada} %*\n", encoding="utf-8")
        else:
            (tmp_path / "codex").write_text(f'#!/bin/sh\n{chamada} "$@"\n', encoding="utf-8")
            (tmp_path / "codex").chmod(0o755)
        monkeypatch.setenv("PATH", str(tmp_path), prepend=os.pathsep)

    return instalar


def test_entrega_o_prompt_em_utf8_e_devolve_a_ultima_mensagem(instalar_codex):
    instalar_codex(ECO)
    provedor = ProvedorCodexCLI()
    assert isinstance(provedor, ProvedorIA)

    argumentos, prompt = provedor.completar("Olá — ação\n\n- item", modelo="gpt-x").split("\n", 1)

    assert prompt == "Olá — ação\n\n- item"
    assert argumentos.startswith("exec ") and argumentos.endswith(" --model gpt-x -")
    assert "--sandbox read-only --disable shell_tool" in argumentos


def test_sem_codex_no_path_o_erro_diz_o_que_falta(tmp_path, monkeypatch):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(ProvedorErro, match="não foi encontrado no PATH"):
        ProvedorCodexCLI().completar("oi")


@pytest.mark.parametrize(
    ("codigo", "mensagem"),
    [
        (SEM_LOGIN, "rode `codex login`"),
        (SEM_COTA, "código 1.*usage limit reached"),
        ("", "não devolveu texto"),
    ],
)
def test_falha_do_codex_vira_erro_claro(instalar_codex, codigo, mensagem):
    instalar_codex(codigo)
    with pytest.raises(ProvedorErro, match=mensagem):
        ProvedorCodexCLI().completar("oi")


def test_tempo_limite_encerra_tambem_o_processo_por_tras_do_atalho(instalar_codex):
    instalar_codex("import time; time.sleep(60)")
    inicio = time.monotonic()
    with pytest.raises(ProvedorErro, match="não respondeu em 2 s"):
        ProvedorCodexCLI(timeout=2).completar("oi")
    # O filho segura o stderr: se continuasse vivo, a chamada só voltaria aos 60 s.
    assert time.monotonic() - inicio < 30
