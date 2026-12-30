"""Validação da entrada das operações, igual para toda borda."""

from __future__ import annotations

#: Perto de 300 páginas de livro. Acima disso são milhares de requisições ao Notion numa chamada só.
MAXIMO_DE_MARKDOWN = 1_000_000


def texto_obrigatorio(valor: str, campo: str) -> str:
    """Normaliza uma entrada textual obrigatoria de uma operação."""

    normalizado = valor.strip()
    if not normalizado:
        raise ValueError(f"'{campo}' e obrigatorio")
    return normalizado


def markdown_opcional(valor: str | None) -> str | None:
    """Devolve o Markdown sem ``strip()``; ausente ou em branco vira ``None``.

    O recuo da primeira linha e conteudo (o codigo de um bloco de codigo, o nivel
    de uma lista recuada por igual): cortar so ele mudava o que era gravado. As
    quebras chegam como ``\\n``, como na CLI.

    Raises:
        ValueError: Passa de :data:`MAXIMO_DE_MARKDOWN` caracteres.
    """

    if valor is None or not valor.strip():
        return None
    if len(valor) > MAXIMO_DE_MARKDOWN:
        raise ValueError(
            f"o Markdown tem {len(valor)} caracteres, e o maximo por chamada e "
            f"{MAXIMO_DE_MARKDOWN}. Nada foi gravado: divida o texto e grave em partes."
        )
    return valor.replace("\r\n", "\n").replace("\r", "\n")


def markdown_obrigatorio(valor: str, campo: str) -> str:
    """Como :func:`markdown_opcional`, mas recusa o texto em branco."""

    markdown = markdown_opcional(valor)
    if markdown is None:
        raise ValueError(f"'{campo}' e obrigatorio")
    return markdown


def texto_opcional(valor: str | None) -> str | None:
    """Normaliza uma entrada textual opcional; vazio vira ``None``."""

    if valor is None:
        return None
    return valor.strip() or None


def inteiro_nao_negativo(valor: int, campo: str) -> int:
    """Valida uma contagem inteira de uma operação."""

    if valor < 0:
        raise ValueError(f"'{campo}' nao pode ser negativo")
    return valor


def exigir_confirmacao(confirmar: bool, o_que_acontece: str) -> None:
    """Recusa uma operação destrutiva chamada sem ``confirmar``."""

    if not confirmar:
        raise ValueError(
            f"{o_que_acontece} Nada foi apagado: confirme com o usuário e repita com "
            "confirmar=true."
        )
