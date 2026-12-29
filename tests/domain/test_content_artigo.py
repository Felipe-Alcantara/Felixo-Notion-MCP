"""Markdown para publicar (``artigo=True``): os casos do conversor do Felixo Editor.

São os casos de ``felixo-blog/app/testes/notion-blocos.teste.ts`` no conversor daqui. Duas saídas
são de propósito diferentes das de lá: o itálico sai com ``*`` (o mesmo que ``_`` em Markdown, e o
que a ida e volta deste conversor usa), e a tabela é convertida em vez de virar comentário.
"""

from __future__ import annotations

from typing import Any

import pytest

from felixo_notion_mcp.domain.content import blocos_para_markdown, imagens_dos_blocos


def _texto(conteudo: str, href: str | None = None, **anotacoes: bool) -> dict[str, Any]:
    return {
        "type": "text",
        "text": {"content": conteudo, "link": None},
        "annotations": anotacoes,
        "plain_text": conteudo,
        "href": href,
    }


def _bloco(tipo: str, *itens: Any, filhos: list | None = None, **extra: Any) -> dict[str, Any]:
    rich_text = [_texto(i) if isinstance(i, str) else i for i in itens]
    bloco = {"type": tipo, tipo: {"rich_text": rich_text, **extra}}
    return {**bloco, "_filhos": filhos} if filhos else bloco


def _imagem(url: str, legenda: str = "", tipo: str = "file") -> dict[str, Any]:
    caption = [_texto(legenda)] if legenda else []
    return {"type": "image", "image": {"type": tipo, tipo: {"url": url}, "caption": caption}}


def _artigo(*blocos: dict[str, Any]) -> str:
    return blocos_para_markdown(list(blocos), artigo=True)


@pytest.mark.parametrize(
    ("item", "esperado"),
    [
        (_texto("negrito", bold=True), "**negrito**"),
        (_texto("itálico", italic=True), "*itálico*"),
        (_texto("código", code=True), "`código`"),
        (_texto("portfólio", href="https://felixo.com.br/"), "[portfólio](https://felixo.com.br/)"),
    ],
)
def test_formatacao_do_texto(item, esperado):
    assert _artigo(_bloco("paragraph", item)) == esperado


def test_segmentos_seguidos_guardam_cada_formatacao():
    assert _artigo(_bloco("paragraph", "normal ", _texto("negrito", bold=True))) == (
        "normal **negrito**"
    )


def test_paragrafo_titulo_lista_e_citacao():
    assert _artigo(
        _bloco("paragraph", "Um parágrafo."),
        _bloco("heading_2", "Um título"),
        _bloco("bulleted_list_item", "Item"),
        _bloco("quote", "Citação"),
    ) == ("Um parágrafo.\n\n## Um título\n\n- Item\n\n> Citação")


def test_itens_seguidos_da_mesma_lista_ficam_juntos():
    itens = [_bloco("bulleted_list_item", t) for t in ("Primeiro", "Segundo", "Terceiro")]
    assert _artigo(*itens) == "- Primeiro\n- Segundo\n- Terceiro"


def test_lista_numerada_usa_os_numeros_reais_e_recomeca_depois_de_um_paragrafo():
    assert _artigo(
        _bloco("numbered_list_item", "A"),
        _bloco("numbered_list_item", "B"),
        _bloco("paragraph", "Separador."),
        _bloco("numbered_list_item", "C"),
    ) == ("1. A\n2. B\n\nSeparador.\n\n1. C")


def test_listas_de_tipos_diferentes_nao_se_juntam():
    assert _artigo(
        _bloco("bulleted_list_item", "Marcador"), _bloco("numbered_list_item", "Numerado")
    ) == ("- Marcador\n\n1. Numerado")


def test_codigo_guarda_a_linguagem():
    assert _artigo(_bloco("code", "const x = 1;", language="javascript")) == (
        "```javascript\nconst x = 1;\n```"
    )


def test_callout_vira_citacao_com_o_emoji():
    icone = {"type": "emoji", "emoji": "💡"}
    assert _artigo(_bloco("callout", "Dica", icon=icone)) == "> 💡 Dica"
    assert _artigo(_bloco("callout", "Dica", icon=None)) == "> Dica"


def test_imagem_guarda_a_url_e_sempre_tem_texto_alternativo():
    com_legenda, sem_legenda = _imagem("https://s3/a.png", "legenda"), _imagem("https://s3/b.png")

    assert _artigo(com_legenda, sem_legenda) == (
        "![legenda](https://s3/a.png)\n\n![imagem](https://s3/b.png)"
    )
    assert imagens_dos_blocos([com_legenda, sem_legenda]) == [
        {"url": "https://s3/a.png", "alt": "legenda"},
        {"url": "https://s3/b.png", "alt": "imagem"},
    ]


def test_bloco_sem_equivalente_vira_comentario_e_nunca_some_calado():
    video = {"type": "video", "video": {"type": "external", "external": {"url": "https://v"}}}
    assert _artigo(video) == (
        '<!-- bloco do Notion sem equivalente em Markdown: "video" -->'
    )


# -- O que este conversor já fazia e o do editor não -----------------------------------------


def test_tabela_e_convertida():
    linha = {"type": "table_row", "table_row": {"cells": [[_texto("a")], [_texto("b")]]}}
    tabela = {"type": "table", "table": {"table_width": 2}, "_filhos": [linha]}
    assert _artigo(tabela) == "| a | b |\n| --- | --- |"


def test_conteudo_aninhado_aparece_e_respeita_o_numero_do_item():
    itens = [_bloco("numbered_list_item", f"item {n}") for n in range(1, 10)]
    decimo = _bloco(
        "numbered_list_item", "item 10", filhos=[_bloco("bulleted_list_item", "dentro")]
    )
    assert _artigo(*itens, decimo).endswith("9. item 9\n10. item 10\n    - dentro")


def test_paragrafo_dentro_de_um_item_nao_gruda_no_texto_dele():
    item = _bloco("bulleted_list_item", "item", filhos=[_bloco("paragraph", "detalhe")])
    assert _artigo(item) == "- item\n\n  detalhe"


def test_colunas_mostram_o_conteudo_sem_comentario():
    cheia = {"type": "column", "column": {}, "_filhos": [_imagem("https://s3/a.png", "a")]}
    vazia = {"type": "column", "column": {}, "_filhos": [_bloco("paragraph")]}
    colunas = {"type": "column_list", "column_list": {}, "_filhos": [cheia, vazia]}

    assert _artigo(colunas) == "![a](https://s3/a.png)"
    assert imagens_dos_blocos([colunas]) == [{"url": "https://s3/a.png", "alt": "a"}]


def test_sem_artigo_nada_muda():
    """O padrão alimenta a leitura da CLI e do MCP, que não pode mudar."""

    blocos = [
        _bloco("numbered_list_item", "a", filhos=[_bloco("paragraph", "x")]),
        _bloco("numbered_list_item", "b"),
        _bloco("callout", "Dica", icon={"type": "emoji", "emoji": "💡"}),
        _imagem("https://s3/b.png"),
        {"type": "video", "video": {}},
    ]
    assert blocos_para_markdown(blocos) == (
        "1. a\n   x\n\n1. b\n\nDica\n\n![](https://s3/b.png)"
    )
