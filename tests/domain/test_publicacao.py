"""Onde gravar que o post saiu: os casos do Felixo Editor e os que ele errava."""

from __future__ import annotations

import pytest

from felixo_notion_mcp.domain.publicacao import coluna_da_url, status_publicado


def _opcoes(*nomes, tipo="select"):
    return {"type": tipo, tipo: {"options": [{"id": n, "name": n} for n in nomes]}}


URL = {"type": "url", "url": {}}


@pytest.mark.parametrize(
    ("colunas", "esperada"),
    [
        ({"Link": URL}, "Link"),
        ({"Arquivo no GitHub": URL, "URL publicada": URL}, "URL publicada"),
        ({"Arquivo no GitHub": URL, "Referência": URL}, None),
        ({"URL publicada": URL, "Publicação no LinkedIn": URL}, None),
        # "Público" não é "publicado".
        ({"Repositório público": URL, "Published URL": URL}, "Published URL"),
        ({"Status": _opcoes("Publicado")}, None),
    ],
)
def test_coluna_da_url(colunas, esperada):
    assert coluna_da_url(colunas) == esperada


@pytest.mark.parametrize(
    ("colunas", "esperado"),
    [
        # A coluna sai das opções, e não da posição.
        (
            {"Formato": _opcoes("Artigo", "Vídeo"), "Etapa": _opcoes("Ideia", "Publicado")},
            ("Etapa", "Publicado"),
        ),
        ({"Status": _opcoes("Draft", "Published", tipo="status")}, ("Status", "Published")),
        ({"Status": _opcoes("✅ Publicado")}, ("Status", "✅ Publicado")),
        # O editor casava qualquer "public": gravaria "A publicar" ou "Não publicado".
        ({"Status": _opcoes("A publicar", "Não publicado", "Publicado")}, ("Status", "Publicado")),
        ({"Status": _opcoes("A publicar", "Não publicado")}, None),
        ({"Status": _opcoes("Publicado no blog", "Publicado")}, ("Status", "Publicado")),
        ({"Status": _opcoes("Publicado no blog", "Publicado no LinkedIn")}, None),
        # Em duas colunas, vale a de status; sem ela, nenhuma.
        (
            {"Etapa": _opcoes("Publicado"), "Vídeo": _opcoes("Publicado")},
            ("Etapa", "Publicado"),
        ),
        ({"Texto": _opcoes("Publicado"), "Vídeo": _opcoes("Publicado")}, None),
        ({}, None),
    ],
)
def test_status_publicado(colunas, esperado):
    assert status_publicado(colunas) == esperado
