"""Contrato de saída da CLI: o que o comando pede ao Notion e o que ele devolve.

O ``retrato_cli.json`` prende o que o parser aceita, e ``test_despacho_cli.py``, a função que
cada comando chama. Este teste prende o resto, para os comandos que passam pelo registro de
operações: os argumentos que chegam ao Notion, os dados da resposta e as recusas.
"""

from __future__ import annotations

import json
from unittest.mock import Mock, call

import pytest

from felixo_notion_mcp import NotionClient, Tarefa, TaskList
from felixo_notion_mcp.api.cli import notion_tasks
from felixo_notion_mcp.core.avisos import avisar
from felixo_notion_mcp.services import clonagem

UUID = "3e691f95-497e-816b-b57e-e8ae6be6d500"
LINK = f"https://www.notion.so/espaco/Ler-{UUID.replace('-', '')}?pvs=4"
LINK_SEM_ID = "https://exemplo.com/sem-id"

TAREFA = {
    "id": "t1",
    "nome": "Ler",
    "status": "Entrada",
    "prazo": "2026-07-01",
    "duracao": "Dias",
    "areas": ["a1"],
    "areas_nomes": ["Estudos"],
    "url": "u1",
}
OPCOES = {
    "status": ["Entrada", "Feita"],
    "duracao": ["Dias"],
    "areas": [{"id": "a1", "nome": "Estudos"}],
}
SEM_FILTRO = {"status": None, "duracao": None, "areas": None}
SEM_EDICAO = {"nome": None, "status": None, "prazo": None, "duracao": None, "areas": None}
CAPA_ATUAL = {"type": "external", "external": {"url": "u-capa"}}


@pytest.fixture
def tasklist():
    dupla = Mock(spec=TaskList)
    tarefa = Tarefa(**TAREFA, bruto={"id": "t1"})
    dupla.opcoes.return_value = OPCOES
    dupla.listar.return_value = [tarefa]
    dupla.criar.return_value = tarefa
    dupla.editar.return_value = tarefa
    dupla.atualizar_status.return_value = tarefa
    dupla.concluir.return_value = tarefa
    return dupla


@pytest.fixture
def cliente():
    dupla = Mock(spec=NotionClient)
    dupla.buscar.return_value = [
        {
            "id": "p1",
            "object": "page",
            "url": "u1",
            "properties": {"Nome": {"type": "title", "title": [{"plain_text": "Ler"}]}},
        }
    ]
    dupla.criar_database.return_value = {"id": "db2", "url": "u2"}
    dupla.obter_pagina.return_value = {"icon": None, "cover": CAPA_ATUAL, "properties": {}}
    dupla.enviar_arquivo.return_value = "up1"
    return dupla


def _executar(argv, *, tasklist=None, cliente=None):
    return notion_tasks.executar(
        argv, tasklist_factory=lambda: tasklist, client_factory=lambda: cliente
    )


@pytest.mark.parametrize(
    ("argv", "chamadas", "dados"),
    [
        (["listar"], [call.listar(**SEM_FILTRO)], [TAREFA]),
        (
            "listar --status Entrada --duracao Dias --area a1,a2 --area a3".split(),
            [call.listar(status="Entrada", duracao="Dias", areas=["a1", "a2", "a3"])],
            [TAREFA],
        ),
        (
            ["listar", "--status", " Entrada ", "--duracao", " "],
            [call.listar(status="Entrada", duracao=None, areas=None)],
            [TAREFA],
        ),
        (["ler", "t1"], [call.listar(**SEM_FILTRO)], TAREFA),
        (["opcoes"], [call.opcoes()], OPCOES),
        (
            ["criar", " Ler "],
            [call.criar("Ler", status=None, prazo=None, duracao=None, areas=None)],
            TAREFA,
        ),
        (
            "criar Ler --status Entrada --prazo 2026-07-01 --duracao Dias --area a1".split(),
            [
                call.opcoes(),
                call.criar(
                    "Ler", status="Entrada", prazo="2026-07-01", duracao="Dias", areas=["a1"]
                ),
            ],
            TAREFA,
        ),
        (
            ["editar", LINK, "--nome", " Ler mais ", "--prazo", "2026-07-02", "--duracao", "Dias"],
            [
                call.editar(
                    UUID,
                    nome="Ler mais",
                    status=None,
                    prazo="2026-07-02",
                    duracao="Dias",
                    areas=None,
                )
            ],
            TAREFA,
        ),
        (
            ["editar", "t1", "--status", "Feita"],
            [call.opcoes(), call.editar("t1", **{**SEM_EDICAO, "status": "Feita"})],
            TAREFA,
        ),
        # Área vazia é um pedido: tira as áreas da tarefa.
        (
            ["editar", "t1", "--area", ""],
            [call.editar("t1", **{**SEM_EDICAO, "areas": []})],
            TAREFA,
        ),
        (
            ["mover", LINK, "Feita"],
            [call.opcoes(), call.atualizar_status(UUID, "Feita")],
            TAREFA,
        ),
        (
            ["concluir", "t1", " Feita "],
            [call.opcoes(), call.concluir("t1", "Feita")],
            TAREFA,
        ),
    ],
)
def test_comando_de_tarefa(argv, chamadas, dados, tasklist):
    assert _executar(["--json", *argv], tasklist=tasklist) == (0, {"ok": True, "dados": dados})
    assert tasklist.mock_calls == chamadas


def test_criar_em_lote_devolve_a_tarefa_inteira(tasklist, tmp_path):
    lote = tmp_path / "lote.json"
    lote.write_text(json.dumps([{"nome": " Ler "}]), encoding="utf-8")

    codigo, saida = _executar(["--json", "criar", "--arquivo", str(lote)], tasklist=tasklist)

    assert codigo == 0
    assert saida["dados"]["resultados"] == [
        {
            "indice": 1,
            "estado": "sucesso",
            "ok": True,
            "page_id": "t1",
            "nome": "Ler",
            "dados": TAREFA,
        }
    ]
    assert tasklist.mock_calls == [
        call.criar("Ler", status=None, prazo=None, duracao=None, areas=None)
    ]


def test_tarefa_em_texto_e_uma_tabela(tasklist):
    assert _executar(["listar"], tasklist=tasklist) == (
        0,
        "id  nome  status   duracao  areas_nomes  prazo       url\n"
        "--  ----  -------  -------  -----------  ----------  ---\n"
        "t1  Ler   Entrada  Dias     ['Estudos']  2026-07-01  u1 ",
    )


@pytest.mark.parametrize("comando", ["criar", "editar", "mover", "concluir"])
def test_status_que_o_database_nao_tem_e_recusado_antes_de_gravar(comando, tasklist):
    # O status é conferido antes do ID: com os dois errados, a recusa é a do status.
    argv = {
        "criar": ["Ler", "--status", "Nada"],
        "editar": [LINK_SEM_ID, "--status", "Nada"],
        "mover": [LINK_SEM_ID, "Nada"],
        "concluir": [LINK_SEM_ID, "Nada"],
    }[comando]

    codigo, saida = _executar(["--json", comando, *argv], tasklist=tasklist)

    assert codigo == 2
    assert saida["erro"]["codigo"] == "validacao"
    assert saida["erro"]["mensagem"] == (
        "Status 'Nada' inválido. Opções disponíveis: Entrada, Feita"
    )
    assert tasklist.mock_calls == [call.opcoes()]


@pytest.mark.parametrize(
    ("argv", "chamadas", "dados"),
    [
        (
            [
                *["criar-database", "p1", " Cadastro ", "--prop", "Nota=numero", "--inline"],
                *["--icone", " 📇 ", "--descricao", " ", "--prefixo-id", "CAD"],
            ],
            [
                call.criar_database(
                    "p1",
                    "Cadastro",
                    {"Nota": {"number": {}}, "Nome": {"title": {}}},
                    is_inline=True,
                    icone="📇",
                    descricao=None,
                    prefixo_id="CAD",
                )
            ],
            {"id": "db2", "titulo": "Cadastro", "url": "u2", "propriedades": ["Nome", "Nota"]},
        ),
        (
            ["criar-database", LINK, "Livros", "--prop", "T=titulo", "--prop", "Lido=select:Sim"],
            [
                call.criar_database(
                    UUID,
                    "Livros",
                    {"T": {"title": {}}, "Lido": {"select": {"options": [{"name": "Sim"}]}}},
                    is_inline=False,
                    icone=None,
                    descricao=None,
                    prefixo_id=None,
                )
            ],
            {"id": "db2", "titulo": "Livros", "url": "u2", "propriedades": ["Lido", "T"]},
        ),
        (
            ["mover-database", LINK, "p2"],
            [call.mover_database(UUID, "p2")],
            {"id": UUID, "novo_pai": "p2"},
        ),
        (
            ["buscar", " Ler "],
            [call.buscar(query="Ler", buscar_todos=True)],
            [{"id": "p1", "tipo": "page", "titulo": "Ler", "url": "u1"}],
        ),
        (
            ["buscar"],
            [call.buscar(query=None, buscar_todos=True)],
            [{"id": "p1", "tipo": "page", "titulo": "Ler", "url": "u1"}],
        ),
        (
            ["aparencia", LINK, "--icone", " 📘 ", "--capa", "https://x/c.jpg"],
            [
                call.obter_pagina(UUID),
                call.atualizar_aparencia(
                    UUID, icone={"type": "emoji", "emoji": "📘"}, capa=None
                ),
            ],
            {
                "page_id": UUID,
                "icone": "gravado",
                "icone_anterior": None,
                "capa": "mantido",
                "capa_anterior": "u-capa",
            },
        ),
        (
            ["aparencia", "p1", "--capa", "https://x/c.jpg", "--substituir"],
            [
                call.obter_pagina("p1"),
                call.atualizar_aparencia(
                    "p1",
                    icone=None,
                    capa={"type": "external", "external": {"url": "https://x/c.jpg"}},
                ),
            ],
            {
                "page_id": "p1",
                "icone": None,
                "icone_anterior": None,
                "capa": "gravado",
                "capa_anterior": "u-capa",
            },
        ),
    ],
)
def test_comando_de_pagina_ou_database(argv, chamadas, dados, cliente):
    assert _executar(["--json", *argv], cliente=cliente) == (0, {"ok": True, "dados": dados})
    assert cliente.mock_calls == chamadas


@pytest.mark.parametrize(
    ("opcoes", "propriedade", "le_antes"),
    [
        ([], "Arquivos e mídia", True),
        (["--propriedade", " Anexos ", "--substituir"], "Anexos", False),
    ],
)
def test_anexar_arquivo(opcoes, propriedade, le_antes, cliente, tmp_path):
    arquivo = tmp_path / "nota.md"
    arquivo.write_bytes(b"oi")

    resposta = _executar(
        ["--json", "anexar-arquivo", LINK, str(arquivo), *opcoes], cliente=cliente
    )

    anexo = {"type": "file_upload", "file_upload": {"id": "up1"}, "name": "nota.md"}
    assert resposta == (
        0,
        {
            "ok": True,
            "dados": {
                "page_id": UUID,
                "propriedade": propriedade,
                "arquivo": "nota.md",
                "upload_id": "up1",
                "total_anexos": 1,
            },
        },
    )
    assert cliente.mock_calls == [
        call.enviar_arquivo(b"oi", "nota.md", "text/markdown"),
        *([call.obter_pagina(UUID)] if le_antes else []),
        call.atualizar_pagina(UUID, {propriedade: {"files": [anexo]}}),
    ]


@pytest.mark.parametrize(
    ("opcoes", "esperadas"),
    [
        (
            [],
            {
                "titulo": None,
                "pagina_destino": None,
                "com_linhas": False,
                "relacoes": "auto-novo",
            },
        ),
        (
            ["--titulo", " Cópia ", "--pagina", LINK, "--com-linhas", "--relacoes", "texto"],
            {
                "titulo": "Cópia",
                "pagina_destino": UUID,
                "com_linhas": True,
                "relacoes": "texto",
            },
        ),
    ],
)
def test_clonar_database_entrega_as_opcoes(opcoes, esperadas, cliente, monkeypatch):
    clone = {"id": "db2", "titulo": "Cópia", "propriedades": ["Nome"], "linhas_copiadas": 0}
    clonar = Mock(return_value=clone)
    monkeypatch.setattr(clonagem, "clonar_database", clonar)

    resposta = _executar(["--json", "clonar-database", LINK, *opcoes], cliente=cliente)

    assert resposta == (0, {"ok": True, "dados": clone})
    assert clonar.mock_calls == [call(UUID, **esperadas, cliente=cliente)]


ID_INVALIDO = (
    f"'{LINK_SEM_ID}' não contém um ID do Notion (32 hexadecimais). Copie o link "
    "da página ou use 'buscar <termo>' para achar o ID."
)
SEM_DATABASE = "NOTION_DATABASE_ID não configurado."
SEM_TOKEN = "NOTION_TOKEN não configurado."


@pytest.mark.parametrize(
    ("argv", "codigo", "mensagem"),
    [
        (["editar", "t1"], "validacao", "Informe ao menos um campo para editar."),
        (["editar", LINK_SEM_ID, "--nome", "A"], "id_invalido", ID_INVALIDO),
        (["criar", " "], "validacao", "O campo 'nome' é obrigatório."),
        (["mover", "t1", " "], "validacao", "O campo 'status' é obrigatório."),
        (["concluir", "t1", " "], "validacao", "O campo 'status' é obrigatório."),
        (["listar"], "validacao", SEM_DATABASE),
        (["ler", "t1"], "validacao", SEM_DATABASE),
        (["opcoes"], "validacao", SEM_DATABASE),
        (["criar", "Ler"], "validacao", SEM_DATABASE),
        (["editar", "t1", "--nome", "A"], "validacao", SEM_DATABASE),
        (["criar-database", "p1", " "], "validacao", "O campo 'titulo' é obrigatório."),
        (
            ["criar-database", "p1", "A", "--prop", "Valor"],
            "validacao",
            "Use o formato \"Nome=valor\" em --prop (recebido: 'Valor').",
        ),
        (
            ["criar-database", "p1", "A", "--prop", "Valor=numero:1"],
            "validacao",
            "Opções só se aplicam a multi_select, select, não a 'numero'.",
        ),
        (["criar-database", "p1", "A"], "validacao", SEM_TOKEN),
        (["mover-database", "db1", " "], "validacao", "O campo 'novo_pai_id' é obrigatório."),
        (["mover-database", LINK_SEM_ID, "p1"], "id_invalido", ID_INVALIDO),
        (["mover-database", "db1", "p1"], "validacao", SEM_TOKEN),
        (["clonar-database", "db1", "--pagina", LINK_SEM_ID], "id_invalido", ID_INVALIDO),
        (["clonar-database", "db1"], "validacao", SEM_TOKEN),
        (["buscar"], "validacao", SEM_TOKEN),
        (["anexar-arquivo", "p1", " "], "validacao", "O campo 'caminho' é obrigatório."),
        (["anexar-arquivo", "p1", "nao-existe.md"], "validacao", SEM_TOKEN),
        (["aparencia", LINK_SEM_ID], "id_invalido", ID_INVALIDO),
        (["aparencia", "p1"], "validacao", SEM_TOKEN),
    ],
)
def test_recusa_sem_credencial_diz_o_motivo(argv, codigo, mensagem):
    """Com as fábricas de verdade e sem token: entrada errada é recusada antes da credencial."""

    saida, resposta = notion_tasks.executar(["--json", *argv])

    assert saida == 2
    assert (resposta["erro"]["codigo"], resposta["erro"]["mensagem"]) == (codigo, mensagem)


def test_recusa_do_servico_chega_igual(cliente):
    recusas = {
        "Informe --icone, --capa ou os dois.": ["aparencia", "p1"],
        "Arquivo não encontrado: nao-existe.md": ["anexar-arquivo", "p1", "nao-existe.md"],
    }
    for mensagem, argv in recusas.items():
        codigo, saida = _executar(["--json", *argv], cliente=cliente)
        assert (codigo, saida["erro"]["mensagem"]) == (2, mensagem)
    assert cliente.mock_calls == []


@pytest.mark.parametrize("em_json", [True, False])
def test_consulta_cortada_vira_aviso_fora_dos_dados(em_json, tasklist, capsys):
    def listar(**_filtros):
        avisar("a consulta parou no limite")
        return []

    tasklist.listar.side_effect = listar

    codigo, saida = _executar([*(["--json"] if em_json else []), "listar"], tasklist=tasklist)

    assert codigo == 0
    if em_json:
        assert saida == {"ok": True, "dados": [], "avisos": ["a consulta parou no limite"]}
    else:
        # A saída em texto pode ir para outro programa: o aviso vai para o stderr.
        assert "limite" not in saida
        assert "Aviso: a consulta parou no limite" in capsys.readouterr().err
