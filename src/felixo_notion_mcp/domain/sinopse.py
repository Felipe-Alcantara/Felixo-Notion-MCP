"""Regras puras das sinopses da biblioteca: formato, limites e leitura da seção.

Uma sinopse é a seção ``## Sinopse`` do corpo de uma linha da biblioteca: um parágrafo
que diz o que é a obra e a lista **Quando / Autor / Contexto**. O arquivo que o redator
escreve tem um de dois formatos:

- ``A`` — o arquivo inteiro (título ``## Sinopse``, parágrafo e lista). Vai para o
  **início** do corpo, sem tocar no que já existe.
- ``B`` — só a lista, para a página que já tem uma ``## Sinopse`` curta (de outra pessoa
  ou de outro agente): as linhas entram logo **depois** dessa seção, sem apagar nada.

Aqui não há rede nem arquivos: o que entra é texto e blocos do Notion já lidos.
"""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any

TITULO = "Sinopse"

FORMATO_A = "A"
FORMATO_B = "B"
FORMATOS = (FORMATO_A, FORMATO_B)

#: Situação de uma página diante da sinopse.
SEM_SINOPSE = "sem-sinopse"  # nenhum título "Sinopse": vale o formato A
SINOPSE_CURTA = "sinopse-curta"  # tem a seção, mas sem a linha Quando: vale o formato B
COMPLETA = "completa"  # tem a seção e a linha Quando: não há o que fazer

#: O briefing pede 70 a 120 palavras no parágrafo; o portão aceita uma margem em volta,
#: porque contar palavras não é exato e o que importa é não passar de resumo nem de nota.
PALAVRAS_PARAGRAFO = (55, 135)
#: Teto de palavras do arquivo todo, por formato.
MAX_PALAVRAS = {FORMATO_A: 215, FORMATO_B: 140}

#: Blocos que encerram a seção ``## Sinopse``: o próximo título ou um divisor.
_ENCERRAM_A_SECAO = frozenset({"heading_1", "heading_2", "heading_3", "divider"})
_MARCADOR_DE_PENDENCIA = re.compile(r"\bTODO\b|XXX|\[\s*\]")
_TITULO_NO_TEXTO = re.compile(r"^#{1,6} ", re.MULTILINE)


def contar_palavras(texto: str) -> int:
    """Conta palavras (sequências de letras e dígitos, com acentos)."""

    return len(re.findall(r"\w+", texto, flags=re.UNICODE))


def _paragrafo(texto: str) -> str:
    """O primeiro bloco depois do título: o parágrafo da sinopse (vazio se não houver)."""

    partes = re.split(r"\n\s*\n", texto.strip())
    return partes[1] if len(partes) > 1 else ""


def problemas_da_sinopse(
    texto: str,
    *,
    formato: str = FORMATO_A,
    ano: str | None = None,
    autor: str | None = None,
) -> list[str]:
    """Confere um arquivo de sinopse contra o formato; devolve uma frase por problema.

    Args:
        texto: Conteúdo do arquivo escrito pelo redator.
        formato: ``"A"`` (arquivo inteiro) ou ``"B"`` (só a lista, sem título).
        ano: Ano da obra (da coluna de data da linha); precisa aparecer no texto.
        autor: Autor da linha; o sobrenome precisa aparecer no texto. Comitê não tem sobrenome
            ("ISO/IEC JTC1/SC22/WG14 ... working group"): basta uma das siglas.

    Returns:
        Lista vazia quando o arquivo passa no portão.
    """

    if formato not in FORMATOS:
        raise ValueError(f"formato desconhecido: {formato!r} (use {' ou '.join(FORMATOS)})")
    erros: list[str] = []
    if formato == FORMATO_A:
        if not texto.startswith(f"## {TITULO}\n"):
            erros.append(f"não começa com '## {TITULO}'")
        if len(_TITULO_NO_TEXTO.findall(texto)) != 1:
            erros.append("deve ter exatamente um título")
        minimo, maximo = PALAVRAS_PARAGRAFO
        palavras = contar_palavras(_paragrafo(texto))
        if not minimo <= palavras <= maximo:
            erros.append(
                f"parágrafo com {palavras} palavras (esperado 70–120, aceito {minimo}–{maximo})"
            )
    elif _TITULO_NO_TEXTO.search(texto):
        erros.append("o complemento (formato B) não pode ter título")

    total = contar_palavras(texto)
    if total > MAX_PALAVRAS[formato]:
        erros.append(f"arquivo com {total} palavras (máx. {MAX_PALAVRAS[formato]})")
    for rotulo in ("Quando", "Autor"):
        if f"- **{rotulo}:**" not in texto:
            erros.append(f"falta a linha {rotulo}")
    if re.search(r"[<>]", texto) or "```" in texto or "http" in texto:
        erros.append("contém <, >, cerca de código ou link")
    if ano and ano not in texto:
        erros.append(f"o ano {ano} não aparece no texto")
    nome = autor or ""
    sobrenome = nome.split()[-1:]
    # Nome todo em maiúsculas ("ROBERT FISHER") é de pessoa, não uma fila de siglas.
    siglas = set() if nome.isupper() else set(re.findall(r"\b[A-Z][A-Z0-9]{2,}\b", nome))
    citado = bool(siglas & set(re.findall(r"\w+", texto)))
    if sobrenome and sobrenome[0].lower().strip(".") not in texto.lower() and not citado:
        erros.append(f"autor '{autor}' não aparece")
    if _MARCADOR_DE_PENDENCIA.search(texto) or re.search("lorem ipsum", texto, flags=re.IGNORECASE):
        erros.append("marcador de pendência")
    return erros


def _texto_do_bloco(bloco: Mapping[str, Any]) -> str:
    """Texto simples de um bloco do Notion (vazio para o que não tem texto)."""

    dados = bloco.get(str(bloco.get("type", "")))
    itens = dados.get("rich_text", []) if isinstance(dados, Mapping) else []
    return "".join(str(parte.get("plain_text", "")) for parte in itens).strip()


def secao_sinopse(blocos: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Blocos da seção ``## Sinopse``: do título até antes do próximo título ou divisor.

    O título tem de ser exatamente "Sinopse" (um ``## Sinopse da edição`` não conta).
    Devolve lista vazia quando a página não tem a seção.
    """

    inicio = next(
        (
            i
            for i, bloco in enumerate(blocos)
            if bloco.get("type") == "heading_2" and _texto_do_bloco(bloco) == TITULO
        ),
        None,
    )
    if inicio is None:
        return []
    fim = next(
        (j for j in range(inicio + 1, len(blocos)) if blocos[j].get("type") in _ENCERRAM_A_SECAO),
        len(blocos),
    )
    return list(blocos[inicio:fim])


def situacao(blocos: Sequence[Mapping[str, Any]]) -> str:
    """Diz o que falta numa página.

    Devolve :data:`SEM_SINOPSE`, :data:`SINOPSE_CURTA` ou :data:`COMPLETA`.
    """

    secao = secao_sinopse(blocos)
    if not secao:
        return SEM_SINOPSE
    texto = " ".join(_texto_do_bloco(bloco) for bloco in secao)
    return COMPLETA if "Quando:" in texto else SINOPSE_CURTA
