"""O parser de Markdown gasta tempo e memória proporcionais ao texto, e lê o que já lia.

As regex de antes ficam aqui como gabarito: em linhas curtas, onde o retrocesso não custa nada, a
varredura tem de achar exatamente o mesmo que elas.
"""

from __future__ import annotations

import random
import re
import time

import pytest

from felixo_notion_mcp.core.exceptions import ConteudoInvalidoError
from felixo_notion_mcp.domain import varredura
from felixo_notion_mcp.domain.content import blocos_para_markdown, markdown_para_blocos

ROTULO = re.compile(
    r"(?:[^\]\\`]++|\\.|`(?:(?!\]\()[^`])*`|`(?!(?:(?!\]\()[^`])*`))*\]", re.S
)
IMG_HTML = re.compile(r"<img\b[^>]*?\bsrc\s*=\s*['\"]([^'\"]+)['\"][^>]*>", re.I)
A_HTML = re.compile(
    r"<a\b[^>]*?\bhref\s*=\s*['\"]([^'\"]+)['\"][^>]*>(.*?)</a>", re.I | re.S
)
H_HTML = re.compile(r"<h([1-6])\b[^>]*>(.*?)</h\1>", re.I | re.S)
LITERAL = re.compile(r"\\[!-/:-@\[-`{-~]|(?:(?<!`)|(?<=\\`))(`+)(?!`).+?(?<!`)\1(?!`)")
IMG_MD = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
SELO = re.compile(r"\[!\[([^\]]*)\]\(([^)]+)\)\]\(([^)]+)\)")
IMG_OU_SELO = re.compile(f"{SELO.pattern}|{IMG_MD.pattern}")


def _destino_letra_a_letra(texto: str, inicio: int) -> tuple[str, int] | None:
    if texto.startswith("<", inicio):
        fim = texto.find(">", inicio + 1)
        if fim == -1 or texto[fim + 1 : fim + 2] != ")":
            return None
        return texto[inicio + 1 : fim].strip(), fim + 1
    profundidade = 0
    for k in range(inicio, len(texto)):
        if texto[k] == "(":
            profundidade += 1
        elif texto[k] == ")":
            if not profundidade:
                return texto[inicio:k].strip(), k
            profundidade -= 1
    return None


def _linhas(pedacos: list[str], quantas: int = 4000) -> list[str]:
    sorteio = random.Random(20261230)
    return [
        "".join(sorteio.choice(pedacos) for _ in range(sorteio.randint(1, 16)))
        for _ in range(quantas)
    ]


def test_links_iguais_aos_da_regex():
    for texto in _linhas(["[", "]", "(", ")", "](", "`", "\\", "<", ">", "a", " "]):
        links = varredura.Links(texto)
        for i in range(len(texto) + 1):
            casou = ROTULO.match(texto, i)
            assert links.fim_do_rotulo(i) == (casou.end() - 1 if casou else -1), (texto, i)
            if texto[max(i - 2, 0) : i] == "](":
                assert links.destino(i) == _destino_letra_a_letra(texto, i), (texto, i)


def test_html_igual_ao_da_regex():
    pedacos = [
        "<a", "<a ", "</a>", "</A>", "href=", "HREF = ", "href='u'", 'href="v>w"', "href=''", "x",
        "<img", "<img ", "src=", ' src="i"', "ſrc='k'", "<h1>", "<H1 ", "</h1>", "<h2>", "</h2>",
        "'", '"', ">", "<", " ", "a", "1",
    ]  # fmt: skip
    for linha in _linhas(pedacos, 12_000):
        assert varredura.titulos_html(linha) == H_HTML.sub(
            lambda m: f"{'#' * int(m.group(1))} {m.group(2).strip()}", linha
        ), linha
        assert varredura.ancoras_html(linha) == A_HTML.sub(
            lambda m: f"[{m.group(2).strip()}]({m.group(1).strip()})", linha
        ), linha
        assert varredura.imagens_html(linha) == IMG_HTML.sub(
            lambda m: f"![]({m.group(1).strip()})", linha
        ), linha


def test_codigo_e_escape_iguais_aos_da_regex():
    for linha in _linhas(["`", "``", "```", "\\", "\\`", "\\\\", "a", " ", "<b>"], 12_000):
        assert varredura.trocar_literais(linha, lambda literal: f"«{literal}»") == LITERAL.sub(
            lambda m: f"«{m.group(0)}»", linha
        ), linha


def test_imagens_iguais_as_da_regex():
    for linha in _linhas(["[", "!", "![", "[![", "]", "](", ")", ")](", "a", " ", "u)"], 12_000):
        imagens = varredura.Imagens(linha)
        assert imagens.so_selos_trocados() == SELO.sub(" ", linha), linha
        assert imagens.so_imagens_trocadas() == IMG_MD.sub(" ", linha), linha
        assert list(imagens.urls()) == [
            m.group(2) or m.group(5) for m in IMG_OU_SELO.finditer(linha)
        ], linha


# -- Tempo e memória ---------------------------------------------------------------------


def _crases_de_tamanhos_diferentes(n: int) -> str:
    return "a".join("`" * k for k in range(1, int((2 * n) ** 0.5)))


#: Cada uma repete um começo que não fecha. Com a releitura, 60 KB levavam de 8 s a 2 min.
HOSTIS = {
    trecho: trecho * (60_000 // len(trecho))
    for trecho in (
        "[a](", "![", "[![", "![a](", "[![a](", "[a](<", "[a]((", "[`](", "[a](x)", "[a](http://x)",
        "<img", "<img src='", "<h1>", "<h1 ", "<a href=", '<a href="', "<a href='x'>", '<a b="',
        "<a a ", "<!--", "&a", "<http:a", "`a``b", "\\\\``a", "a* ", "*a ", "**a* ", "a*_b", "~~a",
        "a\n", "- a\n", "a|b\n-|-\n",
    )
}  # fmt: skip
HOSTIS["[[[...]("] = "[" * 60_000 + "]("
HOSTIS["crases"] = _crases_de_tamanhos_diferentes(60_000)
HOSTIS["uso privado"] = "a" * 50_000 + "<" + "".join(map(chr, range(0xE000, 0xF800)))


@pytest.mark.parametrize("nome", HOSTIS)
def test_linha_hostil_se_le_em_pouco_tempo(nome):
    inicio = time.perf_counter()
    markdown_para_blocos(HOSTIS[nome])

    assert time.perf_counter() - inicio < 5


@pytest.mark.parametrize("nome", HOSTIS)
def test_bloco_hostil_vira_markdown_em_pouco_tempo(nome):
    texto = HOSTIS[nome]
    itens = [{"type": "text", "plain_text": texto[i : i + 2000]} for i in range(0, 60_000, 2000)]
    inicio = time.perf_counter()
    blocos_para_markdown([{"type": "paragraph", "paragraph": {"rich_text": itens}}])

    assert time.perf_counter() - inicio < 5


def test_tabela_larga_e_comprida_e_recusada_antes_de_encher_a_memoria():
    # Cada linha é completada até a largura do cabeçalho: 8 KB assim ocupavam 183 MB, e o dobro
    # do texto, o quádruplo. Aqui são 1 milhão de células em 5 KB.
    hostil = "a|" * 1_000 + "\n-|-\n" + "b|\n" * 1_000

    with pytest.raises(ConteudoInvalidoError, match="células"):
        markdown_para_blocos(hostil)


def test_tabela_grande_de_verdade_continua_passando():
    linhas = ["|" + "a|" * 20] + ["|" + "-|" * 20] + ["|" + "b|" * 20] * 1_000

    (tabela,) = markdown_para_blocos("\n".join(linhas))
    assert len(tabela["table"]["children"]) == 1_001
