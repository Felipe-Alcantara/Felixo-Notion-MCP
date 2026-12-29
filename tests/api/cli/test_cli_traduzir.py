"""``traduzir --provedor codex --titulo``: sem chave, do Markdown ao que o ``artigo-pdf`` lê."""

from __future__ import annotations

import pytest

from felixo_notion_mcp.api.cli import notion_tasks as cli
from felixo_notion_mcp.integrations import codex_cli, pdf

ARTIGO = '---\ntitulo: "Cats"\ntitulo_original: "Cats"\ndata: "2020-01-02"\n---\n\nHello, cat.\n'


@pytest.fixture
def traduzir(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(
        codex_cli.ProvedorCodexCLI, "completar", lambda self, prompt, *, modelo=None: "Olá, gato."
    )
    entrada, saida = tmp_path / "a.md", tmp_path / "b.md"
    entrada.write_text(ARTIGO, encoding="utf-8")

    def rodar(*opcoes: str):
        codigo, resposta = cli.executar(
            ["--json", "traduzir", str(entrada), str(saida), *opcoes],
            tasklist_factory=lambda: None,
            client_factory=lambda: None,
        )
        return codigo, resposta, saida

    return rodar


def test_codex_traduz_sem_chave_e_o_artigo_pdf_le_os_metadados(traduzir):
    codigo, resposta, saida = traduzir("--provedor", "codex", "--titulo", "Gatos")

    assert codigo == 0, resposta
    assert "aviso" not in resposta["dados"]
    artigo = pdf.ler_artigo(saida.read_text(encoding="utf-8"))
    assert (artigo.titulo, artigo.titulo_original) == ("Gatos", "Cats")
    assert (artigo.data, artigo.corpo) == ("2020-01-02", "Olá, gato.")


def test_sem_titulo_a_saida_avisa_que_ele_ficou_no_idioma_de_origem(traduzir):
    codigo, resposta, _ = traduzir("--provedor", "codex")
    assert codigo == 0, resposta
    assert "sem --titulo" in resposta["dados"]["aviso"]


def test_o_padrao_continua_sendo_o_openrouter(traduzir):
    codigo, resposta, saida = traduzir()
    assert codigo != 0 and "OPENROUTER_API_KEY" in resposta["erro"]["mensagem"]
    assert not saida.exists()
