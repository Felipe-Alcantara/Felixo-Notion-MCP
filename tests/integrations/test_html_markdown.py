"""Testes do artigo em Markdown (HTML sintético, escrito para o teste)."""
# ruff: noqa: E501 — HTML de exemplo fica numa linha, como chega da web

from __future__ import annotations

from felixo_notion_mcp.integrations import pdf, web

URL = "https://revista.dev/2020/01/gatos/"
LONGO = "Este parágrafo do artigo é comprido o bastante para pesar. " * 6

#: Imita uma revista: tudo na mesma caixa, anúncio entre os parágrafos, `<blockquote>` dentro de
#: `<p>` com o texto solto, atributos sem aspas e chamadas da casa no fim.
REVISTA = f"""<html><head><title>Gatos &mdash; Revista</title>
<meta name=description content='Um "guia" de gatos'><meta property="article:published_time" content="2020-01-02 19:10:15 +0000 UTC"></head>
<body class=has-sidebar><nav><a href=/>Início</a></nav><article class=block><div class=article__content>
<header><h1 class=main-heading>Gatos</h1><time datetime=2020-01-02>2 jan</time></header>
<ul class="meta-box meta-box--article"><li>15 min de leitura</li></ul>
<div class=l-author-bio><img src=/eu.jpg><h4>Sobre quem escreveu</h4><p>Bio longa.</p></div>
<div class="box box--ad partners"><img src=/anuncio.png><p>Compre o curso</p></div>
<p>Abertura&mldr; {LONGO}</p>
<h2>Further Reading on Revista</h2><ul><li><a href=/outro/>Outro post da casa</a></li></ul>
<aside><p>Assine a newsletter</p></aside>
<p>Alguém disse:<blockquote>Texto solto da citação.</p><p>— Ana, em conversa</blockquote></p>
<p><img src=/img/gato.jpg alt="um gato">Depois da foto. {LONGO}</p>
<h3 id=further-resources>Further Resources</h3><ul><li><a href=https://fora.dev/livro>Um livro</a> sobre gatos</li></ul>
<div class=signature><img src=/logo.png></div>
<div id="promo-article-end hidden"><figure><img src=/livro.png><figcaption><h4>Livro da casa</h4></figcaption></figure></div>
</div></article><footer>rodapé</footer></body></html>"""


def _corpo(html: str) -> str:
    return web.extrair_artigo(html, URL).markdown.split("\n---\n", 1)[1].strip()


def test_revista_com_anuncios_vira_so_o_artigo_com_imagem_e_citacao_no_lugar():
    corpo = _corpo(REVISTA)

    assert corpo.split("\n\n") == [
        f"Abertura… {LONGO.strip()}",
        "Alguém disse:",
        "> Texto solto da citação.\n>\n> — Ana, em conversa",
        "![um gato](https://revista.dev/img/gato.jpg)",
        f"Depois da foto. {LONGO.strip()}",
        "### Further Resources",
        "- [Um livro](https://fora.dev/livro) sobre gatos",
    ]


def test_metadados_servem_ao_artigo_pdf():
    artigo = pdf.ler_artigo(web.extrair_artigo(REVISTA, URL).markdown)

    assert (artigo.titulo, artigo.titulo_original) == ("Gatos", "Gatos")
    assert (artigo.data, artigo.descricao) == ("2020-01-02", 'Um "guia" de gatos')


def test_pagina_limpa_converte_cada_bloco():
    corpo = _corpo("""<main><h1>Outro título</h1><p>Um <strong>forte </strong>e <em>leve</em>, com <a href="/x (1)">link</a><br>e <code>a_b</code>.</p>
<ul><li>um<ul><li>dentro</ul><li>dois</ul><ol start=3><li>três</li></ol>
<figure><img src="data:image/gif;base64,R0" data-src="/f.png" alt=""><figcaption>A legenda</figcaption></figure>
<pre><code class="language-python">if a &lt; b:
    pass</code></pre><iframe src="//video.dev/1" title="Vídeo"></iframe><hr>
<blockquote><p>Frase.</p><footer>— Bia</footer></blockquote></main>""")

    assert corpo.split("\n\n") == [
        "# Outro título",
        "Um **forte** e *leve*, com [link](https://revista.dev/x%20%281%29)  \ne `a_b`.",
        "- um\n    - dentro\n- dois",
        "3. três",
        "![](https://revista.dev/f.png)",
        "*A legenda*",
        "```python\nif a < b:\n    pass\n```",
        "[Vídeo](https://video.dev/1)",
        "---",
        "> Frase.\n>\n> — Bia",
    ]


def test_texto_que_parece_marcacao_continua_texto():
    corpo = _corpo(
        "<p>Use &lt;div&gt; e 2 * 3, _Why e a_b</p><p>1. não é lista</p><p># nem título</p>"
    )

    assert corpo.split("\n\n") == [
        r"Use &lt;div> e 2 \* 3, _Why e a_b",
        r"1\. não é lista",
        r"\# nem título",
    ]


def test_caixa_com_nome_suspeito_que_envolve_o_artigo_fica():
    corpo = _corpo(f'<article><div class="social sidebar"><p>{LONGO * 2}</p></div></article>')

    assert corpo == (LONGO * 2).strip()


def test_secao_do_artigo_com_id_de_acessorio_ou_bibliografia_externa_fica():
    corpo = _corpo(
        '<section id="related-work"><h2>Related work</h2><p>Texto.</p></section>'
        '<h2>Further reading</h2><ul><li><a href="https://fora.dev/a">Artigo citado</a></li></ul>'
    )

    assert corpo.startswith("## Related work\n\nTexto.\n\n## Further reading\n\n- [Artigo citado]")


def test_cartao_de_post_relacionado_nao_passa_por_artigo():
    corpo = _corpo(f"<main><p>{LONGO * 2}</p></main><article><p>Cartão curto</p></article>")

    assert corpo == (LONGO * 2).strip()


def test_html_aninhado_demais_nao_estoura_a_recursao():
    assert _corpo("<div>" * 5000 + "fundo") == "fundo"
