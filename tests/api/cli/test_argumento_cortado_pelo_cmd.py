"""Texto com quebra de linha no Windows: chega inteiro ou o comando recusa.

Chamado por um atalho ``.cmd``, o cmd.exe perde tudo depois da primeira quebra, e a CLI gravava o
pedaço dizendo que deu certo. Os processos são de verdade; nenhum chega a falar com o Notion.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from scripts.empacotamento.smoke_native import ambiente_isolado

from felixo_notion_mcp.api.cli import notion_tasks as cli

so_no_windows = pytest.mark.skipif(os.name != "nt", reason="o cmd.exe só existe no Windows")


def _erro_de_append(comando: Path, base: Path, *argumentos: str) -> str:
    """Mensagem de erro de ``editar-linha --append``; a de texto sem ``=`` repete o que chegou."""

    resultado = subprocess.run(
        [str(comando), "--json", "editar-linha", "pagina", "--append", *argumentos],
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, **ambiente_isolado(base)},
        timeout=60,
        check=False,
    )
    assert resultado.returncode == 2, resultado.stderr
    return json.loads(resultado.stdout)["erro"]["mensagem"]


@pytest.fixture
def atalho(tmp_path):
    caminho = tmp_path / "notion-tasks.cmd"
    chamada = f'@"{sys.executable}" -m felixo_notion_mcp.api.cli %*\n'
    caminho.write_text(chamada, encoding="utf-8")
    return caminho


@so_no_windows
def test_o_executavel_entrega_o_texto_inteiro(tmp_path):
    texto = 'primeira linha\n\n- "aspas" & 100% %PATH% ^ | <ação> C:\\pasta\\\n\tfim ✓'
    executavel = Path(sys.executable).with_name("notion-tasks.exe")

    assert repr(texto) in _erro_de_append(executavel, tmp_path, texto)


@so_no_windows
@pytest.mark.parametrize(
    "argumentos",
    [
        ["Resumo=\n\nMais uma nota"],
        ["Resumo=primeira linha\nsegunda linha"],
        ['Resumo=com "aspas" na primeira\nsegunda linha'],
        ["Resumo=primeira linha\nsegunda linha", "--dry-run"],
    ],
)
def test_o_atalho_cmd_que_corta_o_texto_e_recusado(tmp_path, atalho, argumentos):
    assert "aspa aberta" in _erro_de_append(atalho, tmp_path, *argumentos)


@so_no_windows
def test_o_atalho_cmd_sem_quebra_de_linha_continua_valendo(tmp_path, atalho):
    assert "'uma linha só'" in _erro_de_append(atalho, tmp_path, "uma linha só")


def test_append_vazio_e_recusado_antes_de_falar_com_o_notion():
    def _sem_cliente():
        raise AssertionError("não devia criar o cliente")

    codigo, saida = cli.executar(
        ["editar-linha", "pagina", "--append", "Resumo="], client_factory=_sem_cliente
    )

    assert codigo == 2
    assert "--append sem texto para acrescentar em: Resumo" in saida
