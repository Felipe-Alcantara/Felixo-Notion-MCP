"""O ``doctor`` diz de onde vêm o pacote ``felixo_notion_mcp`` e a credencial.

Isto substitui o antigo ``check-dev.py``: o modo de falha que ele guardava (editar o
código e a CLI continuar executando uma cópia antiga instalada) só existia porque o
código vivia em três pacotes. No pacote único a pergunta que sobra é a mesma, numa
frase: "estou rodando o checkout ou uma instalação?".
"""

from __future__ import annotations

import json
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace

import pytest

import felixo_notion_mcp
from felixo_notion_mcp.api.cli import unificada
from felixo_notion_mcp.api.cli.unificada import diagnosticar
from felixo_notion_mcp.core import config, workspaces
from felixo_notion_mcp.core.origem import PACOTE

SEGREDO = "segredoquenaopodeaparecer"


@pytest.fixture(autouse=True)
def _sem_rede_nem_perfis_da_maquina(monkeypatch, tmp_path):
    """O ``doctor`` consulta a API e o git, sonda as portas do app e lê os perfis de quem o roda."""

    monkeypatch.setattr(unificada.socket, "create_connection", lambda *a, **k: nullcontext())
    monkeypatch.setattr(unificada, "_porta_disponivel", lambda porta: True)
    monkeypatch.setattr(unificada, "commits_atras", lambda raiz: (0, True))
    # XDG no POSIX, APPDATA no Windows.
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))


def _check(nome: str = "felixo-notion-mcp") -> dict:
    return {c["nome"]: c for c in diagnosticar()["checks"]}[nome]


def test_doctor_mostra_de_onde_o_pacote_vem():
    checks = {c["nome"]: c for c in diagnosticar()["checks"]}
    detalhe = checks["felixo-notion-mcp"]["detalhe"]
    assert str(Path(felixo_notion_mcp.__file__).resolve().parent) in detalhe
    assert "checkout editável" in detalhe


def test_doctor_mostra_a_versao_junto_da_origem():
    assert unificada.versao_distribuicao() in _check()["detalhe"]


def test_doctor_nao_tem_mais_o_check_do_notion_starter():
    nomes = [c["nome"] for c in diagnosticar()["checks"]]
    assert "notion-starter" not in nomes
    assert nomes.count("felixo-notion-mcp") == 1


def test_doctor_origem_ok_quando_o_pacote_esta_no_checkout():
    check = _check()
    assert check["estado"] == "ok"
    assert check["opcional"] is False


def _fingir_spec(monkeypatch, spec: SimpleNamespace | None) -> None:
    """Troca só a resposta sobre o nosso pacote; os outros checks usam o ``find_spec`` real."""

    real = unificada.importlib.util.find_spec
    monkeypatch.setattr(
        unificada.importlib.util,
        "find_spec",
        lambda nome, *args: spec if nome == PACOTE else real(nome, *args),
    )


def _fingir_pacote(monkeypatch, pasta: Path) -> None:
    _fingir_spec(monkeypatch, SimpleNamespace(origin=str(pasta / "__init__.py")))


def test_doctor_de_instalacao_nao_diz_checkout_editavel(monkeypatch, tmp_path):
    """Em ``site-packages`` não há ``pyproject.toml`` dois níveis acima."""

    pasta = tmp_path / "lib" / "python3.12" / "site-packages" / "felixo_notion_mcp"
    pasta.mkdir(parents=True)
    _fingir_pacote(monkeypatch, pasta)

    check = _check()

    assert check["estado"] == "ok"
    assert str(pasta.resolve()) in check["detalhe"]
    assert "checkout editável" not in check["detalhe"]
    assert "Clone" not in [c["nome"] for c in diagnosticar()["checks"]]


def test_doctor_reconhece_checkout_pelo_pyproject_dois_niveis_acima(monkeypatch, tmp_path):
    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    pasta = tmp_path / "src" / "felixo_notion_mcp"
    pasta.mkdir(parents=True)
    _fingir_pacote(monkeypatch, pasta)

    check = _check()

    assert check["estado"] == "ok"
    assert str(pasta.resolve()) in check["detalhe"]
    assert "checkout editável" in check["detalhe"]


def test_doctor_binario_nativo_nao_se_diz_checkout(monkeypatch, tmp_path):
    """No binário congelado o pacote vive numa pasta temporária de extração."""

    (tmp_path / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    pasta = tmp_path / "src" / "felixo_notion_mcp"
    pasta.mkdir(parents=True)
    _fingir_pacote(monkeypatch, pasta)
    monkeypatch.setattr(unificada.sys, "frozen", True, raising=False)

    check = _check()

    assert check["estado"] == "ok"
    assert "checkout editável" not in check["detalhe"]
    assert "binário nativo" in check["detalhe"]


def test_doctor_erro_quando_o_pacote_nao_esta_instalado(monkeypatch):
    _fingir_spec(monkeypatch, None)

    check = _check()

    assert check["estado"] == "erro"
    assert "reinstale" in check["detalhe"]


# --- Atraso do clone ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("resposta", "estado", "trechos"),
    [
        ((0, True), "ok", ["em dia com o origin/main"]),
        ((8, True), "aviso", ["8 commit(s) atrás do origin/main;", "pull --ff-only"]),
        ((8, False), "aviso", ["8 commit(s) atrás", "o remoto não respondeu agora"]),
        ((0, False), "aviso", ["em dia", "o remoto não respondeu agora"]),
        ((None, False), "aviso", ["atraso não conferido"]),
    ],
)
def test_doctor_diz_o_atraso_do_clone_sem_reprovar(monkeypatch, resposta, estado, trechos):
    monkeypatch.setattr(unificada, "commits_atras", lambda raiz: resposta)

    check = _check("Clone")

    assert check["estado"] == estado
    assert all(trecho in check["detalhe"] for trecho in trechos)
    assert diagnosticar()["ok"] is True


# --- De onde vem a credencial ------------------------------------------------------


def _salvar_perfil() -> None:
    workspaces.adicionar_perfil(
        alias="pessoal",
        token=f"ntn_{SEGREDO}",
        ativar=True,
        caminho=workspaces.caminho_padrao(),
    )


def _usar_env_file(monkeypatch, tmp_path, conteudo: bytes) -> Path:
    """Aponta o ``.env`` para um temporário; o que ele puser no ambiente sai no fim do teste."""

    arquivo = tmp_path / ".env"
    arquivo.write_bytes(conteudo)
    monkeypatch.setattr(config, "ENV_FILE", arquivo)
    monkeypatch.delenv(config.ENV_SEM_ENV_FILE)
    monkeypatch.setenv("NOTION_TOKEN", "")
    monkeypatch.delenv("NOTION_TOKEN")
    return arquivo


def _credencial() -> dict:
    """O check da credencial, conferindo que nenhum pedaço do token sai no diagnóstico."""

    saida = json.dumps(diagnosticar(), ensure_ascii=False)
    assert SEGREDO[:6] not in saida
    assert SEGREDO[-4:] not in saida
    return _check("Credencial")


def test_credencial_do_ambiente(monkeypatch):
    monkeypatch.setenv("NOTION_TOKEN", f"ntn_{SEGREDO}")

    assert _credencial()["detalhe"] == "NOTION_TOKEN do ambiente"


def test_credencial_do_arquivo_env(monkeypatch, tmp_path):
    arquivo = _usar_env_file(monkeypatch, tmp_path, f"NOTION_TOKEN=ntn_{SEGREDO}\n".encode())
    # Uma chamada só: a primeira já põe o conteúdo do arquivo no ambiente do processo.
    saida = diagnosticar()

    check = next(c for c in saida["checks"] if c["nome"] == "Credencial")
    assert check["estado"] == "ok"
    assert check["detalhe"] == f"NOTION_TOKEN do arquivo {arquivo}"
    assert SEGREDO not in json.dumps(saida)


def test_credencial_do_perfil_ativo_vence_o_ambiente_e_diz_o_que_app_e_mcp_usam(monkeypatch):
    _salvar_perfil()
    monkeypatch.setenv("NOTION_TOKEN", f"ntn_{SEGREDO}")

    check = _credencial()

    assert check["estado"] == "ok"
    assert check["detalhe"].startswith(f"perfil 'pessoal' em {workspaces.caminho_padrao()};")
    assert check["detalhe"].endswith("app e mcp sem --perfil usam: NOTION_TOKEN do ambiente")


def test_credencial_com_notion_sem_perfil_nao_aponta_o_perfil(monkeypatch):
    _salvar_perfil()
    monkeypatch.setenv("NOTION_SEM_PERFIL", "1")

    check = _credencial()

    assert check["estado"] == "aviso"
    assert "nenhum token carregado" in check["detalhe"]


def test_credencial_com_token_colado_em_notion_profile_nao_o_repete(monkeypatch):
    monkeypatch.setenv("NOTION_PROFILE", f"ntn_{SEGREDO}")

    check = _credencial()

    assert check["estado"] == "erro"
    assert "NOTION_PROFILE" in check["detalhe"]


def test_credencial_com_env_ilegivel_aponta_o_arquivo_sem_traceback(monkeypatch, tmp_path):
    conteudo = f"NOTION_TOKEN=ntn_{SEGREDO}".encode() + b"\xff"
    arquivo = _usar_env_file(monkeypatch, tmp_path, conteudo)

    check = _credencial()

    assert check["estado"] == "erro"
    assert check["detalhe"] == f"arquivo {arquivo} ilegível (UnicodeDecodeError)"
