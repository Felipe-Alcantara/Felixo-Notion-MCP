"""A configuração recusa o que deixaria o servidor inseguro, sem mostrar o valor."""

from __future__ import annotations

import os

import pytest

from felixo_notion_mcp import NotionClient, NotionConfigurationError
from felixo_notion_mcp.api.hospedado.config import carregar

CHAVE = "MDEyMzQ1Njc4OWFiY2RlZjAxMjM0NTY3ODlhYmNkZWY="
BOA = {
    "HOSPEDADO_URL": "https://mcp.exemplo.com/",
    "DJANGO_SECRET_KEY": "x" * 50,
    "HOSPEDADO_CHAVE_CIFRAGEM": CHAVE,
    "DATABASE_URL": "postgresql://u:senha-do-banco@h/b",
}


def test_convidados_e_repasse_vem_ligados():
    config = carregar(BOA)

    assert config.convidados == frozenset()
    assert not config.aceita("qualquer@exemplo.com")
    assert config.repasse
    assert config.url_mcp == "https://mcp.exemplo.com/mcp"


@pytest.mark.parametrize("valor", ["", "1", "sim", "nâo", "of"])
def test_so_desliga_a_lista_quem_escreve_que_nao(valor):
    assert not carregar({**BOA, "HOSPEDADO_SO_CONVIDADOS": valor}).aceita("x@exemplo.com")


def test_lista_desligada_aceita_todos():
    assert carregar({**BOA, "HOSPEDADO_SO_CONVIDADOS": "0"}).aceita("")


def test_convidado_nao_depende_de_maiuscula_nem_de_espaco():
    config = carregar({**BOA, "HOSPEDADO_CONVIDADOS": " Ana@Exemplo.com ,bia@exemplo.com"})

    assert config.aceita("ana@exemplo.com") and config.aceita("BIA@exemplo.com")
    assert not config.aceita("") and not config.aceita("ana@exemplo.com.br")


@pytest.mark.parametrize(
    ("variavel", "valor"),
    [
        ("HOSPEDADO_URL", "http://mcp.exemplo.com"),
        ("HOSPEDADO_URL", "https://mcp.exemplo.com/app"),
        ("DJANGO_SECRET_KEY", "curta-e-secreta"),
        ("HOSPEDADO_CHAVE_CIFRAGEM", "chave-que-nao-serve"),
        ("DATABASE_URL", ""),
    ],
)
def test_valor_ruim_derruba_a_subida_com_o_nome_e_sem_o_valor(variavel, valor):
    with pytest.raises(NotionConfigurationError, match=variavel) as erro:
        carregar({**BOA, variavel: valor})
    assert not valor or valor not in str(erro.value)


def test_repr_nao_mostra_segredo():
    texto = repr(carregar({**BOA, "NOTION_OAUTH_CLIENT_SECRET": "segredo-do-notion"}))

    for segredo in ("x" * 50, CHAVE, "senha-do-banco", "segredo-do-notion"):
        assert segredo not in texto


def test_credencial_da_maquina_sai_do_processo():
    # O conftest pôs todas no ambiente antes de o settings carregar.
    sobras = [n for n in os.environ if n.startswith(("NOTION_TOKEN", "GITHUB_TOKEN", "OPENROUTER"))]

    assert sobras == [] and "NOTION_DATABASE_ID" not in os.environ
    with pytest.raises(NotionConfigurationError):
        NotionClient()
