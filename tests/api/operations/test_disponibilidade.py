"""O que o servidor hospedado oferece: nada que toque disco, rede livre ou credencial da máquina."""

from __future__ import annotations

import inspect
from unittest.mock import Mock

import pytest

from felixo_notion_mcp.api.operations import OPERACOES, Contexto, Disponibilidade

#: Operação nova só entra no hospedado por aqui. Antes de acrescentar, confira que ela não abre
#: arquivo, não busca link informado por quem chama e não lê credencial do ambiente.
HOSPEDADAS = {
    "aparencia",
    "apagar_bloco",
    "atualizar_pagina_projeto",
    "blocos",
    "buscar",
    "clonar_database",
    "clonar_estrutura",
    "concluir",
    "conteudo",
    "copiar_corpo",
    "criar",
    "criar_database",
    "criar_subpagina",
    "database_atual",
    "databases",
    "editar",
    "editar_bloco",
    "editar_linha",
    "escrever",
    "exemplo",
    "garantir_coluna",
    "importar_artigo",
    "inspecionar_estrutura",
    "ler",
    "ler_bloco",
    "limpar",
    "linhas",
    "listar",
    "mapear",
    "modelos_listar",
    "montar_estrutura_projeto",
    "mover",
    "mover_database",
    "mover_pagina",
    "normalizar_nomes",
    "opcoes",
    "ordenar_view",
    "registrar_publicacao",
    "registro_diario_garantir",
    "registro_diario_pendencias",
    "relacionar",
    "relatorio_do_dia",
    "remover_coluna",
    "renomear_coluna",
    "renomear_database",
    "restaurar_bloco",
    "schema",
    "substituir_conteudo",
    "trocar_trecho",
}

#: Nome de argumento que costuma ser caminho de arquivo ou endereço que o servidor buscaria.
SUSPEITOS = ("caminho", "arquivo", "pasta", "saida", "dir", "repo", "site", "log", "manifesto")


def _oferecidas():
    return [
        op.hospedada()
        for op in OPERACOES
        if op.mcp and op.disponibilidade is Disponibilidade.AMBOS
    ]


def test_lista_do_hospedado_so_muda_de_proposito():
    assert {op.nome for op in _oferecidas()} == HOSPEDADAS


@pytest.mark.parametrize("operacao", _oferecidas(), ids=lambda op: op.nome)
def test_hospedada_nao_recebe_caminho(operacao):
    suspeitos = [
        nome
        for nome in operacao.assinatura.parameters
        if any(parte in SUSPEITOS for parte in nome.split("_"))
    ]
    assert suspeitos == []


def test_argumento_local_sai_da_assinatura_e_a_descricao_avisa():
    operacao = next(op for op in OPERACOES if op.nome == "importar_artigo")
    hospedada = operacao.hospedada()

    assert "pasta_imagens" in operacao.assinatura.parameters
    assert list(hospedada.assinatura.parameters) == ["page_id"]
    assert "não tem: pasta_imagens" in inspect.getdoc(hospedada.executar)


@pytest.mark.parametrize("valor", ["/etc/segredo.png", "C:\\Users\\x\\foto.jpg", "../capa.webp"])
def test_aparencia_sem_disco_recusa_caminho_antes_de_qualquer_coisa(valor):
    cliente = Mock()
    contexto = Contexto(criar_cliente=lambda: cliente, criar_tasklist=Mock(), disco=False)
    aparencia = next(op for op in OPERACOES if op.nome == "aparencia").executar

    with pytest.raises(ValueError, match="não lê arquivos"):
        aparencia(contexto, "p1", capa=valor)

    assert cliente.mock_calls == []
