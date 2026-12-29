"""Contrato de execução da CLI: cada subcomando chama a mesma função de sempre.

O ``retrato_cli.json`` prova o que o parser **aceita**; este teste prova para onde cada
subcomando **vai**, com que fábricas, e o que o parser acrescenta sozinho (``set_defaults`` e
abreviação de flags). Trocar um ramo do despacho por engano passaria pelo retrato do parser.
"""

from __future__ import annotations

import argparse

import pytest

from felixo_notion_mcp.api.cli import biblioteca, notion_tasks

#: Fábricas que o subcomando recebe quando não é só a do cliente.
_FABRICAS = {
    "guia": [],
    "perfis": [],
    "escolher-database": [],
    "listar": ["tasklist_factory"],
    "ler": ["tasklist_factory"],
    "criar": ["client_factory", "tasklist_factory"],
    "editar": ["tasklist_factory"],
    "mover": ["tasklist_factory"],
    "concluir": ["tasklist_factory"],
    "opcoes": ["tasklist_factory"],
}


def _subparsers() -> dict[str, argparse.ArgumentParser]:
    acao = next(
        a
        for a in notion_tasks.construir_parser()._actions
        if isinstance(a, argparse._SubParsersAction)
    )
    return dict(acao.choices)


@pytest.mark.parametrize("comando", sorted(_subparsers()))
def test_subcomando_chama_a_propria_funcao(comando, monkeypatch):
    chamadas = []

    def _duble(nome):
        return lambda _args, **fabricas: chamadas.append((nome, sorted(fabricas)))

    for nome in [n for n in vars(notion_tasks) if n.startswith("cmd_")]:
        monkeypatch.setattr(notion_tasks, nome, _duble(nome))
    monkeypatch.setattr(biblioteca, "executar", _duble("biblioteca.executar"))

    notion_tasks._despachar(
        argparse.Namespace(comando=comando, perfil=None),
        tasklist_factory=object,
        client_factory=object,
    )

    funcao = "cmd_" + comando.replace("-", "_")
    if comando in biblioteca.COMANDOS:
        funcao = "biblioteca.executar"
    assert chamadas == [(funcao, _FABRICAS.get(comando, ["client_factory"]))]


def test_parser_so_acrescenta_o_que_ja_acrescentava():
    subparsers = _subparsers()

    assert {nome: s._defaults for nome, s in subparsers.items() if s._defaults} == {
        "database-atual": {"alias_comando": "database-atual"}
    }
    assert all(s.allow_abbrev for s in subparsers.values())
