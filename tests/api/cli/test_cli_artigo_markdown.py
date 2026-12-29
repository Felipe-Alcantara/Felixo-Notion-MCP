"""``artigo-markdown <url> <saida.md>``: do link ao arquivo que o ``artigo-pdf`` lê."""

from __future__ import annotations

from felixo_notion_mcp.api.cli import notion_tasks as cli
from felixo_notion_mcp.integrations import pdf
from felixo_notion_mcp.integrations.web import extrair_artigo
from felixo_notion_mcp.services import coleta

PAGINA = """<title>Gatos | Blog</title><time datetime="2020-01-02"></time>
<article><h1>Gatos</h1><p>Olá, ação.</p><img src="/g.png" alt="gato"></article>"""


def test_grava_o_markdown_que_o_artigo_pdf_le(tmp_path, monkeypatch):
    monkeypatch.setattr(coleta, "coletar_artigo", lambda url: extrair_artigo(PAGINA, url))
    saida = tmp_path / "gatos.md"

    codigo, resposta = cli.executar(
        ["--json", "artigo-markdown", "https://blog.dev/gatos/", str(saida)],
        tasklist_factory=lambda: None,
        client_factory=lambda: None,
    )

    assert codigo == 0, resposta
    artigo = pdf.ler_artigo(saida.read_text(encoding="utf-8"))
    assert (artigo.titulo, artigo.data) == ("Gatos", "2020-01-02")
    assert artigo.corpo == "Olá, ação.\n\n![gato](https://blog.dev/g.png)"
