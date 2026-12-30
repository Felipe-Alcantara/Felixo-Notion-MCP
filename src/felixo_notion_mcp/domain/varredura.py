"""Varreduras do Markdown em tempo proporcional ao texto, qualquer que seja ele.

Ler uma linha pede muitas vezes "onde está o próximo X depois daqui". Com ``find`` ou com uma regex
que retrocede, uma linha que repete um começo sem fecho (``[a](``, ``![``, ``<h1>``) faz cada começo
reler a linha inteira: 40 KB custavam 15 segundos. Aqui as posições são lidas uma vez, e cada
pergunta vira uma busca binária.
"""

from __future__ import annotations

import re
from bisect import bisect_left
from collections.abc import Callable, Iterator


class Posicoes:
    """As posições de um padrão no texto."""

    def __init__(self, padrao: str | re.Pattern[str], texto: str) -> None:
        self._em = [m.start() for m in re.finditer(padrao, texto)]

    def proxima(self, inicio: int) -> int:
        """A primeira posição a partir de ``inicio``, ou -1."""

        k = bisect_left(self._em, inicio)
        return self._em[k] if k < len(self._em) else -1


class Links:
    """Onde terminam o rótulo e o destino de cada ``[rótulo](destino)`` de um texto.

    Um ``\\]`` e um ``]`` dentro de crases são texto do rótulo; crases que só se fecham depois de
    um ``](`` não contam como código.
    """

    def __init__(self, texto: str) -> None:
        self._texto = texto
        self._especiais = [m.start() for m in re.finditer(r"[\]\\`]", texto)]
        self._fim = self._fim_a_partir_de_cada_especial()
        self._parentese = self._pares_de_parenteses()
        self._maior = Posicoes(">", texto)

    def _fim_a_partir_de_cada_especial(self) -> list[int]:
        """Para cada ``]``, barra e crase: onde fecha o rótulo se a leitura estiver ali.

        Da direita para a esquerda, cada resposta sai de outra já calculada.
        """

        texto, especiais = self._texto, self._especiais
        total = len(especiais)
        fim = [-1] * (total + 1)
        crase = destino = -1  # a próxima crase (índice em ``especiais``) e o próximo "]("
        for k in range(total - 1, -1, -1):
            posicao = especiais[k]
            caractere = texto[posicao]
            if caractere == "]":
                fim[k] = posicao
                if texto.startswith("(", posicao + 1):
                    destino = posicao
            elif caractere == "\\":
                if posicao + 1 < len(texto):
                    escapa_especial = k + 1 < total and especiais[k + 1] == posicao + 1
                    fim[k] = fim[k + 2] if escapa_especial else fim[k + 1]
            else:
                abre_codigo = crase != -1 and not -1 < destino < especiais[crase]
                fim[k] = fim[crase + 1] if abre_codigo else fim[k + 1]
                crase = k
        return fim

    def _pares_de_parenteses(self) -> dict[int, int]:
        """O ``)`` que fecha o ``(`` de cada ``](``, com os de dentro equilibrados."""

        pares: dict[int, int] = {}
        abertos: list[int] = []
        for m in re.finditer(r"[()]", self._texto):
            if m.group() == "(":
                abertos.append(m.start())
            elif abertos:
                abre = abertos.pop()
                if self._texto.startswith("]", abre - 1) and abre:
                    pares[abre] = m.start()
        return pares

    def fim_do_rotulo(self, inicio: int) -> int:
        """O ``]`` que fecha o rótulo que começa em ``inicio``, ou -1."""

        return self._fim[bisect_left(self._especiais, inicio)]

    def destino(self, inicio: int) -> tuple[str, int] | None:
        """O destino que começa em ``inicio`` (logo depois de ``](``) e o ``)`` que o fecha.

        Aceita ``<destino>``, que pode ter espaço e parêntese, e o destino comum com parênteses
        balanceados (``.../RSA_(sistema)``), como no CommonMark.
        """

        if self._texto.startswith("<", inicio):
            fim = self._maior.proxima(inicio + 1)
            if fim == -1 or not self._texto.startswith(")", fim + 1):
                return None
            return self._texto[inicio + 1 : fim].strip(), fim + 1
        fecha = self._parentese.get(inicio - 1)
        return None if fecha is None else (self._texto[inicio:fecha].strip(), fecha)


#: Uma troca: onde o trecho termina e o que entra no lugar dele.
Troca = tuple[int, str]


def trocar(
    texto: str, comeco: re.Pattern[str], ler: Callable[[re.Match[str]], Troca | None]
) -> str:
    """Como ``re.sub``, mas quem acha o fim do trecho é ``ler``; ``None`` o deixa como está."""

    partes: list[str] = []
    pos = 0
    for m in comeco.finditer(texto):
        if m.start() < pos:
            continue
        troca = ler(m)
        if troca is not None:
            partes += (texto[pos : m.start()], troca[1])
            pos = troca[0]
    partes.append(texto[pos:])
    return "".join(partes)


# -- HTML --------------------------------------------------------------------------------

_ABRE_TITULO = re.compile(r"<h([1-6])\b", re.I)
_ABRE_ANCORA = re.compile(r"<a\b", re.I)
_ABRE_IMAGEM = re.compile(r"<img\b", re.I)
# Sem consumir: os atributos da linha inteira saem numa passada só.
_HREF = re.compile(r"\b(?=href\s*=\s*['\"]([^'\"]+)['\"])", re.I)
_SRC = re.compile(r"\b(?=src\s*=\s*['\"]([^'\"]+)['\"])", re.I)


class _Atributos:
    """O valor do primeiro atributo pedido de cada tag da linha."""

    def __init__(self, padrao: re.Pattern[str], linha: str, maior: Posicoes) -> None:
        self._achados = [(m.start(), *m.span(1)) for m in padrao.finditer(linha)]
        self._comecos = [achado[0] for achado in self._achados]
        self._linha = linha
        self._maior = maior

    def ler(self, inicio: int) -> tuple[str, int] | None:
        """O valor e o ``>`` que fecha a tag cujo nome terminou em ``inicio``."""

        k = bisect_left(self._comecos, inicio)
        fim_da_tag = self._maior.proxima(inicio)
        if k == len(self._achados) or -1 < fim_da_tag < self._comecos[k]:
            return None
        _, comeca, termina = self._achados[k]
        fecha = self._maior.proxima(termina + 1)
        return None if fecha == -1 else (self._linha[comeca:termina].strip(), fecha)


def titulos_html(linha: str) -> str:
    """``<hN>texto</hN>`` vira ``#``..``######``."""

    if not _ABRE_TITULO.search(linha):
        return linha
    maior = Posicoes(">", linha)
    fechos = {n: Posicoes(re.compile(f"</h{n}>", re.I), linha) for n in "123456"}

    def ler(m: re.Match[str]) -> Troca | None:
        abre = maior.proxima(m.end())
        fecha = fechos[m.group(1)].proxima(abre + 1) if abre != -1 else -1
        if fecha == -1:
            return None
        return fecha + 5, f"{'#' * int(m.group(1))} {linha[abre + 1 : fecha].strip()}"

    return trocar(linha, _ABRE_TITULO, ler)


def ancoras_html(linha: str) -> str:
    """``<a href="url">texto</a>`` vira ``[texto](url)``."""

    if not _ABRE_ANCORA.search(linha):
        return linha
    fechos = Posicoes(re.compile("</a>", re.I), linha)
    href = _Atributos(_HREF, linha, Posicoes(">", linha))

    def ler(m: re.Match[str]) -> Troca | None:
        lido = href.ler(m.end())
        fecha = fechos.proxima(lido[1] + 1) if lido else -1
        if lido is None or fecha == -1:
            return None
        return fecha + 4, f"[{linha[lido[1] + 1 : fecha].strip()}]({lido[0]})"

    return trocar(linha, _ABRE_ANCORA, ler)


def imagens_html(linha: str) -> str:
    """``<img src="url">`` vira ``![](url)``."""

    if not _ABRE_IMAGEM.search(linha):
        return linha
    src = _Atributos(_SRC, linha, Posicoes(">", linha))

    def ler(m: re.Match[str]) -> Troca | None:
        lido = src.ler(m.end())
        return (lido[1] + 1, f"![]({lido[0]})") if lido else None

    return trocar(linha, _ABRE_IMAGEM, ler)


# -- Código e escapes --------------------------------------------------------------------

_ESCAPE_OU_CRASES = re.compile(r"\\[!-/:-@\[-`{-~]|`+")


def trocar_literais(linha: str, guardar: Callable[[str], str]) -> str:
    """Troca cada escape com barra e cada código inline pelo que ``guardar`` devolver.

    Código é o que há entre duas corridas de crases do mesmo tamanho. A que abre pode vir colada
    numa crase escapada.
    """

    por_tamanho: dict[int, list[int]] = {}
    for m in re.finditer("`+", linha):
        por_tamanho.setdefault(m.end() - m.start(), []).append(m.start())

    def fim_do_codigo(abre: int, fim: int) -> int:
        iguais = por_tamanho.get(fim - abre, [])
        k = bisect_left(iguais, fim)
        return iguais[k] + fim - abre if k < len(iguais) else -1

    partes: list[str] = []
    pos = busca = 0
    while m := _ESCAPE_OU_CRASES.search(linha, busca):
        comeca, busca = m.span()
        termina = busca
        if linha[comeca] == "`":
            termina = fim_do_codigo(comeca, busca)
            if termina == -1 and linha[comeca - 1 : comeca] == "\\" and busca - comeca > 1:
                # Depois de uma barra escapada, a primeira crase pode ficar de fora.
                comeca += 1
                termina = fim_do_codigo(comeca, busca)
            if termina == -1:
                continue
        partes += (linha[pos:comeca], guardar(linha[comeca:termina]))
        pos = busca = termina
    partes.append(linha[pos:])
    return "".join(partes)


# -- Imagens do Markdown -----------------------------------------------------------------

_ABRE_IMAGEM_MD = re.compile(r"!(?=\[)")
_ABRE_SELO = re.compile(r"\[(?=!\[)")
_ABRE_IMAGEM_OU_SELO = re.compile(r"\[(?=!\[)|!(?=\[)")


class Imagens:
    """As imagens ``![alt](url)`` e os selos ``[![alt](url)](href)`` de uma linha."""

    def __init__(self, linha: str) -> None:
        self._linha = linha
        self._colchete = Posicoes(r"\]", linha)
        self._parentese = Posicoes(r"\)", linha)

    def _destino(self, inicio: int) -> int:
        """O ``)`` do destino que começa em ``inicio``, ou -1 se ele não fecha ou é vazio."""

        fecha = self._parentese.proxima(inicio)
        return fecha if fecha > inicio else -1

    def _imagem(self, inicio: int) -> tuple[int, int] | None:
        """Começo e fim da URL da imagem que começa em ``inicio``."""

        fecha = self._colchete.proxima(inicio + 2)
        if fecha == -1 or not self._linha.startswith("(", fecha + 1):
            return None
        fim = self._destino(fecha + 2)
        return None if fim == -1 else (fecha + 2, fim)

    def _selo(self, inicio: int) -> tuple[int, int, int] | None:
        """Começo e fim da URL da imagem e fim do selo que começa em ``inicio``."""

        imagem = self._imagem(inicio + 1)
        if imagem is None or not self._linha.startswith("](", imagem[1] + 1):
            return None
        fim = self._destino(imagem[1] + 3)
        return None if fim == -1 else (*imagem, fim + 1)

    def so_selos_trocados(self) -> str:
        """A linha com um espaço no lugar de cada selo."""

        def ler(m: re.Match[str]) -> Troca | None:
            selo = self._selo(m.start())
            return (selo[2], " ") if selo else None

        return trocar(self._linha, _ABRE_SELO, ler)

    def so_imagens_trocadas(self) -> str:
        """A linha com um espaço no lugar de cada imagem."""

        def ler(m: re.Match[str]) -> Troca | None:
            imagem = self._imagem(m.start())
            return (imagem[1] + 1, " ") if imagem else None

        return trocar(self._linha, _ABRE_IMAGEM_MD, ler)

    def urls(self) -> Iterator[str]:
        """A URL de cada imagem, com selo ou solta, da esquerda para a direita."""

        pos = 0
        for m in _ABRE_IMAGEM_OU_SELO.finditer(self._linha):
            if m.start() < pos:
                continue
            if m.group() == "[":
                selo = self._selo(m.start())
                if selo is None:
                    continue
                comeca, termina, pos = selo
            else:
                imagem = self._imagem(m.start())
                if imagem is None:
                    continue
                comeca, termina = imagem
                pos = termina + 1
            yield self._linha[comeca:termina]
