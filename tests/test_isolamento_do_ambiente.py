"""A suíte nunca lê nem move arquivos reais de quem a executa.

Dois vazamentos reais, ambos invisíveis até alguém rodar a suíte numa máquina com
configuração de verdade:

- ``_migrar_legado`` usa ``shutil.move``. Com um store de perfis antigo (tokens incluídos) em
  um dos endereços de ``ARQUIVOS_LEGADOS``, qualquer teste que carregasse o store o moveria
  para uma pasta temporária do pytest, que some no fim da execução.
- ``notion_tasks`` e o servidor MCP chamam ``carregar_env_file()`` ao serem importados, e o
  checkout principal tem um ``.env`` com ``NOTION_TOKEN`` e ``NOTION_DATABASE_ID`` de verdade.
  Isso acontece na coleta, antes de qualquer fixture existir, e em cada processo filho.

O ``conftest.py`` fecha os dois. Estes testes o prendem.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from felixo_notion_mcp.core import config, workspaces

SENTINELA = "FELIXO_TESTE_SENTINELA_ENV"


@pytest.fixture
def sentinela_limpa(monkeypatch):
    """Garante que a variável de teste não sobra no ``os.environ`` do processo depois."""

    monkeypatch.setenv(SENTINELA, "antes")
    monkeypatch.delenv(SENTINELA)
    return SENTINELA


def _escrever_env(pasta: Path, nome: str = ".env") -> Path:
    arquivo = pasta / nome
    arquivo.write_text(f"{SENTINELA}=veio-do-arquivo\n", encoding="utf-8")
    return arquivo


# --- Perfis legados ----------------------------------------------------------------


def test_nenhum_endereco_legado_de_perfis_vale_dentro_dos_testes():
    assert workspaces.ARQUIVOS_LEGADOS == ()


# --- .env do checkout --------------------------------------------------------------


def test_o_env_padrao_do_checkout_nao_chega_ao_ambiente(monkeypatch, tmp_path, sentinela_limpa):
    """Aponta o ``.env`` padrão para um checkout temporário e confere que ele é ignorado."""

    monkeypatch.setattr(config, "ENV_FILE", _escrever_env(tmp_path))

    config.carregar_env_file()
    config.carregar_config()

    assert SENTINELA not in os.environ


def test_o_env_padrao_tambem_e_ignorado_quando_passado_por_extenso(
    monkeypatch, tmp_path, sentinela_limpa
):
    env = _escrever_env(tmp_path)
    monkeypatch.setattr(config, "ENV_FILE", env)

    config.carregar_env_file(env)

    assert SENTINELA not in os.environ


def test_caminho_explicito_diferente_do_padrao_ainda_carrega(
    monkeypatch, tmp_path, sentinela_limpa
):
    padrao = tmp_path / "checkout"
    padrao.mkdir()
    monkeypatch.setattr(config, "ENV_FILE", padrao / ".env")
    explicito = _escrever_env(tmp_path, "outro.env")

    config.carregar_env_file(explicito)

    assert os.environ[SENTINELA] == "veio-do-arquivo"


@pytest.mark.parametrize(
    ("com_guarda", "esperado"), [(True, "None"), (False, "veio-do-arquivo")]
)
def test_a_guarda_do_env_chega_aos_processos_filhos(tmp_path, com_guarda, esperado):
    """A CLI carrega o ``.env`` ao ser importada; num filho, só o ambiente herdado a protege.

    Sem a guarda o arquivo é lido, como em produção: é o que prova que a sonda vê o vazamento.
    """

    codigo = (
        "import os, sys\n"
        "from pathlib import Path\n"
        "from felixo_notion_mcp.core import config\n"
        "config.ENV_FILE = Path(sys.argv[1])\n"
        "import felixo_notion_mcp.api.cli.notion_tasks\n"
        f"print(os.environ.get({SENTINELA!r}))\n"
    )
    ambiente = {
        **os.environ,
        "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUTF8": "1",
    }
    if not com_guarda:
        del ambiente[config.ENV_SEM_ENV_FILE]

    resultado = subprocess.run(
        [sys.executable, "-c", codigo, str(_escrever_env(tmp_path))],
        cwd=tmp_path,
        env=ambiente,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )

    assert resultado.returncode == 0, resultado.stderr
    assert resultado.stdout.strip() == esperado
