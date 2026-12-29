"""HTML de uma página de artigo em Markdown: só o miolo, com as imagens no lugar.

Monta uma árvore tolerante a HTML malformado, escolhe o contêiner do artigo, poda o que não é
texto dele (menus, anúncios, newsletter) e escreve o Markdown, já com o bloco de metadados
que o ``artigo-pdf`` lê. As regras são genéricas (tags e nomes de classe comuns), sem lista
por site.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from html.parser import HTMLParser
from itertools import pairwise
from urllib.parse import quote, urljoin, urlparse

EM_LINHA = frozenset(
    "a abbr b bdi bdo big br cite code data del dfn em font i ins kbd mark q s samp small span "
    "strike strong sub sup time tt u var wbr".split()
)
#: Nunca têm filhos. O ``<p>`` entra aqui de propósito: ele só marca quebra de parágrafo, porque
#: páginas reais abrem ``<blockquote>`` dentro de um ``<p>`` e fecham os dois fora de ordem.
SEM_FILHOS = frozenset(
    "area base br col embed hr img input link meta p param source track wbr".split()
)
FORA = frozenset(
    "script style title nav header footer aside noscript form svg button template select "
    "textarea dialog".split()
)
CAIXAS = frozenset({"div", "section", "ul", "ol", "span"})
LISTAS = ("ul", "ol")
TITULOS = ("h1", "h2", "h3", "h4", "h5", "h6")

PROPAGANDA = re.compile(
    r"(?<![a-z0-9])(ads?|adsense|advert\w*|newsletter\w*|outbrain|partners?|promo(s|tion|ted)?"
    r"|sponsor\w*|subscri\w*|taboola)(?![a-z0-9])",
    re.I,
)
ACESSORIO = re.compile(
    r"(?<![a-z0-9])(aside|author-?(bio|box|info)|bio|breadcrumbs?|comments?|cta|meta|modal"
    r"|pagination|popup|recommend\w*|related\w*|shar(e|ing)\w*|sidebar|signature|signup|social)"
    r"(?![a-z0-9])",
    re.I,
)
CLASSE_DE_CONTEUDO = re.compile(r"(?<![a-z0-9])(article|entry|post)[-_]+(body|content)(?!\w)", re.I)
LEIA_TAMBEM = re.compile(
    r"(further reading|related|read (more|next)|you (may|might)|leia (também|mais)|veja também)",
    re.I,
)
#: Texto mínimo para um contêiner ser o artigo, e não o cartão de um post relacionado.
MINIMO_DO_ARTIGO = 500
#: Aninhamento máximo: além dele os nós ficam planos, para a recursão nunca estourar.
PROFUNDIDADE = 100


@dataclass
class _No:
    tag: str
    attrs: dict[str, str] = field(default_factory=dict)
    filhos: list[_No | str] = field(default_factory=list)


class _Arvore(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.raiz = _No("raiz")
        self.pilha = [self.raiz]

    def handle_starttag(self, tag, attrs):
        if tag == "li":
            self._fechar_item_aberto()
        no = _No(tag, {chave: valor or "" for chave, valor in attrs})
        self.pilha[-1].filhos.append(no)
        if tag not in SEM_FILHOS and len(self.pilha) < PROFUNDIDADE:
            self.pilha.append(no)

    def _fechar_item_aberto(self) -> None:
        """O ``</li>`` é opcional no HTML: um ``<li>`` novo fecha o anterior da mesma lista."""

        for i in range(len(self.pilha) - 1, 0, -1):
            if self.pilha[i].tag in LISTAS:
                return
            if self.pilha[i].tag == "li":
                del self.pilha[i:]
                return

    def handle_endtag(self, tag):
        if tag == "p":
            self.pilha[-1].filhos.append(_No("p"))
            return
        for i in range(len(self.pilha) - 1, 0, -1):
            aberta = self.pilha[i].tag
            if aberta == tag:
                del self.pilha[i:]
                return
            if tag in EM_LINHA and aberta not in EM_LINHA:
                return  # `<a><div></a>`: fechar o link aqui fecharia também o bloco

    def handle_data(self, dados):
        self.pilha[-1].filhos.append(dados)


def _todos(no: _No) -> Iterator[_No]:
    for filho in no.filhos:
        if isinstance(filho, _No):
            yield filho
            yield from _todos(filho)


def _texto_cru(no: _No | str) -> str:
    if isinstance(no, str):
        return no
    return "\n" if no.tag == "br" else "".join(_texto_cru(filho) for filho in no.filhos)


def _texto(no: _No) -> str:
    return " ".join(_texto_cru(no).split())


def _peso(no: _No) -> int:
    """Quanto texto corrido há no nó: não conta links nem o que nunca é artigo."""

    return sum(
        len(filho.strip()) if isinstance(filho, str) else _peso(filho)
        for filho in no.filhos
        if isinstance(filho, str) or (filho.tag != "a" and filho.tag not in FORA)
    )


def _miolo(raiz: _No) -> _No:
    """O contêiner do artigo: em cada critério, o de mais texto; a página toda se nenhum serve."""

    nos = list(_todos(raiz))
    for candidatos in (
        [no for no in nos if no.tag == "article"],
        [no for no in nos if no.attrs.get("itemprop") == "articleBody"],
        [no for no in nos if CLASSE_DE_CONTEUDO.search(no.attrs.get("class", ""))],
        [no for no in nos if no.tag == "main"],
    ):
        melhor = max(candidatos, key=_peso, default=raiz)
        if melhor is not raiz and _peso(melhor) >= MINIMO_DO_ARTIGO:
            return melhor
    return raiz


def _e_alheia(no: _No) -> bool:
    """Caixa com nome de anúncio, newsletter ou acessório da página.

    O ``id`` só vale em ``<div>`` e só para propaganda: em ``<section>`` ele costuma ser o título
    da seção (``id="related-work"``), que é texto do artigo.
    """

    classe = no.attrs.get("class", "")
    nome = f"{classe} {no.attrs.get('id', '')}" if no.tag == "div" else classe
    return no.tag in CAIXAS and bool(PROPAGANDA.search(nome) or ACESSORIO.search(classe))


def _podar(no: _No, *, limite: float, url: str, titulo: str) -> None:
    """Tira do nó, em qualquer nível, o que não é texto do artigo.

    Uma caixa com classe de anúncio só sai se tiver menos texto que ``limite``: há sites que põem
    ``has-sidebar`` ou ``social`` na caixa que envolve o artigo inteiro.
    """

    _descartar_leia_tambem(no, url)
    ficam: list[_No | str] = []
    for filho in no.filhos:
        if isinstance(filho, _No):
            assinatura = filho.tag == "footer" and no.tag == "blockquote"  # autor da citação
            if filho.tag in FORA and not assinatura:
                continue
            if filho.tag == "h1" and _texto(filho) == titulo:  # já está nos metadados
                continue
            if _e_alheia(filho) and _peso(filho) < limite:
                continue
            _podar(filho, limite=limite, url=url, titulo=titulo)
        ficam.append(filho)
    no.filhos = ficam


def _descartar_leia_tambem(no: _No, url: str) -> None:
    """Título "leia também" + lista só de links do próprio site viram ``nav``, que a poda tira.

    Com um link para fora, a lista é bibliografia do artigo e fica.
    """

    blocos = [f for f in no.filhos if (f.strip() if isinstance(f, str) else f.tag != "p")]
    for titulo, lista in pairwise(blocos):
        if isinstance(titulo, str) or isinstance(lista, str) or lista.tag not in LISTAS:
            continue
        if titulo.tag in TITULOS and LEIA_TAMBEM.match(_texto(titulo)):
            links = [n.attrs.get("href", "") for n in _todos(lista) if n.tag == "a"]
            if {urlparse(urljoin(url, link)).netloc for link in links} == {urlparse(url).netloc}:
                titulo.tag = lista.tag = "nav"


def _em_linha(no: _No | str) -> bool:
    return isinstance(no, str) or (no.tag in EM_LINHA and all(map(_em_linha, no.filhos)))


def _escapar(texto: str) -> str:
    """Escapa só o que mudaria o sentido: ``<div>`` escrito no texto sumiria no PDF."""

    texto = re.sub(r"&(?=#?\w+;)", "&amp;", texto)
    texto = re.sub(r"<(?=[a-zA-Z/!?])", "&lt;", texto)
    return re.sub(r"[\\`*]|(?<=\S)_(?![^\W_])", r"\\\g<0>", texto)


def _cercar(texto: str, antes: str, depois: str) -> str:
    """Põe as marcas rente ao texto: ``** x**`` não é negrito em Markdown."""

    limpo = texto.strip()
    if not limpo:
        return texto
    inicio, fim = texto[: len(texto) - len(texto.lstrip())], texto[len(texto.rstrip()) :]
    return f"{inicio}{antes}{limpo}{depois}{fim}"


def _paragrafo(texto: str) -> str:
    """Junta os espaços, e impede que uma linha de texto vire lista, título ou citação."""

    texto = re.sub(r" *\n *", "\n", re.sub(r" {2,}", " ", texto)).strip()
    texto = re.sub(r"\n{2,}", "\n\n", texto)
    texto = re.sub(r"(?m)^(?=[-+]\s|#{1,6}\s|>)", r"\\", texto)
    texto = re.sub(r"(?m)^(\d+)(?=[.)]\s)", r"\1\\", texto)
    return re.sub(r"(?<!\n)\n(?!\n)", "  \n", texto)


# shortcut: célula de tabela vira parágrafo solto; escrever tabela em Markdown quando um artigo
# da biblioteca precisar (blogs antigos usam <table> como layout, e aí converter estragaria).
class _Escritor:
    def __init__(self, url: str) -> None:
        self.url = url

    def _endereco(self, link: str) -> str:
        return re.sub(r"[\s()<>]", lambda m: quote(m[0]), urljoin(self.url, link.strip()))

    def blocos(self, no: _No) -> list[str]:
        """Um texto por bloco; texto solto entre blocos vira parágrafo, nunca some."""

        prontos: list[str] = []
        solto: list[str] = []

        def fechar() -> None:
            if texto := _paragrafo("".join(solto)):
                prontos.append(texto)
            solto.clear()

        for filho in no.filhos:
            if _em_linha(filho):
                solto.append(self._linha(filho))
            else:
                fechar()
                prontos += self._bloco(filho)
        fechar()
        return prontos

    def _linha(self, no: _No | str) -> str:
        if isinstance(no, str):
            return _escapar(re.sub(r"\s+", " ", no))
        if no.tag == "br":
            return "\n"
        if no.tag == "img":
            return self._imagem(no)
        if no.tag == "code":
            texto = _texto(no)
            return _cercar(texto, "`` ", " ``") if "`" in texto else _cercar(texto, "`", "`")
        texto = "".join(self._linha(filho) for filho in no.filhos)
        if no.tag in ("em", "i"):
            return _cercar(texto, "*", "*")
        if no.tag in ("strong", "b"):
            return _cercar(texto, "**", "**")
        link = no.attrs.get("href", "").strip() if no.tag == "a" else ""
        if link.startswith("#") and texto.strip() in ("#", "¶", "§"):  # âncora do título
            return ""
        if not link or link.startswith(("#", "javascript:")):
            return texto
        return _cercar(texto, "[", f"]({self._endereco(link)})")

    def _imagem(self, no: _No) -> str:
        """``data-src`` antes de ``src``: com carregamento adiado, o ``src`` é um substituto."""

        a = no.attrs
        opcoes = (a.get("data-src"), a.get("src"), *a.get("srcset", "").split()[:1])
        link = next((o for o in opcoes if o and not o.startswith("data:")), "")
        texto = re.sub(r"[\[\]\s]+", " ", a.get("alt", "")).strip()
        return f"![{texto}]({self._endereco(link)})" if link else ""

    def _bloco(self, no: _No) -> list[str]:
        if no.tag in TITULOS:
            texto = " ".join("".join(self._linha(filho) for filho in no.filhos).split())
            return [f"{'#' * int(no.tag[1])} {texto}"] if texto else []
        if no.tag == "hr":
            return ["---"]
        if no.tag == "img":
            return [imagem] if (imagem := self._imagem(no)) else []
        if no.tag in ("iframe", "video", "audio"):
            return self._incorporado(no)
        if no.tag == "pre":
            return self._codigo(no)
        if no.tag in LISTAS:
            return self._lista(no)
        blocos = self.blocos(no)
        if no.tag == "blockquote" and blocos:
            linhas = "\n\n".join(blocos).split("\n")
            return ["\n".join(f"> {linha}" if linha else ">" for linha in linhas)]
        if no.tag == "figcaption" and len(blocos) == 1 and not re.search(r"^#|\*", blocos[0]):
            return [f"*{blocos[0]}*"]
        return blocos

    def _incorporado(self, no: _No) -> list[str]:
        """Vídeo e página incorporada não cabem em Markdown: viram um link."""

        fontes = [n.attrs.get("src") for n in (no, *_todos(no))] + [no.attrs.get("data-src")]
        link = next((f for f in fontes if f and not f.startswith(("about:", "data:"))), "")
        texto = _escapar(no.attrs.get("title", "").strip() or "Conteúdo incorporado")
        return [f"[{texto}]({self._endereco(link)})"] if link else []

    def _codigo(self, no: _No) -> list[str]:
        codigo = _texto_cru(no).strip("\r\n")
        classes = " ".join(n.attrs.get("class", "") for n in (no, *_todos(no)))
        linguagem = re.search(r"\blang(?:uage)?-([\w+#-]+)", classes)
        cerca = "```"
        while cerca in codigo:
            cerca += "`"
        abertura = cerca + (linguagem[1] if linguagem else "")
        return [f"{abertura}\n{codigo}\n{cerca}"] if codigo.strip() else []

    def _lista(self, no: _No) -> list[str]:
        inicio = no.attrs.get("start", "")
        numero = int(inicio) if inicio.isdecimal() else 1
        itens: list[str] = []
        for filho in no.filhos:
            item = filho if isinstance(filho, _No) else _No("li", filhos=[filho])
            blocos = self.blocos(item) if item.tag == "li" else self._bloco(item)
            if not blocos:
                continue
            texto = blocos[0]
            for bloco in blocos[1:]:
                texto += ("\n" if re.match(r"- |\d+\. ", bloco) else "\n\n") + bloco
            marca = f"{numero + len(itens)}. " if no.tag == "ol" else "- "
            itens.append(marca + re.sub(r"\n(?=[^\n])", "\n    ", texto))
        return ["\n".join(itens)] if itens else []


def _metadado(chave: str, valor: str) -> str:
    valor = " ".join(valor.split()).replace('"', '\\"')
    return f'{chave}: "{valor}"'


def converter_artigo(html: str, url: str, *, titulo: str, data: str) -> str:
    """O artigo em Markdown com o bloco de metadados que :func:`integrations.pdf.ler_artigo` lê.

    ``titulo`` é o da aba do navegador; se um ``<h1>`` da página estiver contido nele, vale o
    ``<h1>``, que vem sem o nome do site. Sem data na página, ``data`` sai vazia para preencher.
    """

    arvore = _Arvore()
    arvore.feed(html)
    arvore.close()
    nos = list(_todos(arvore.raiz))
    da_pagina = (_texto(no) for no in nos if no.tag == "h1")
    titulo = max((t for t in da_pagina if t in titulo), key=len, default="") or titulo
    descricoes = (
        no.attrs.get("content", "")
        for no in nos
        if no.tag == "meta"
        and "description" in (no.attrs.get("name"), no.attrs.get("property", "")[3:])
    )
    miolo = _miolo(arvore.raiz)
    _podar(miolo, limite=_peso(miolo) / 2, url=url, titulo=titulo)
    metadados = (
        _metadado("titulo", titulo),
        _metadado("titulo_original", titulo),
        _metadado("data", data[:10] if re.match(r"\d{4}-\d\d-\d\d", data) else ""),
        _metadado("descricao", next(filter(None, descricoes), "")),
    )
    corpo = "\n\n".join(_Escritor(url).blocos(miolo))
    return "---\n" + "\n".join(metadados) + f"\n---\n\n{corpo}\n"
