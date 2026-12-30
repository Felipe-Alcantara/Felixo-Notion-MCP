"""Contrato dos comandos que têm um serviço por trás: o que chega nele e o que volta.

Complementa ``test_saida_cli.py``. Lá, o duplo é o cliente do Notion; aqui, a função do serviço,
porque estes comandos fazem várias requisições e já têm testes de comportamento próprios. O que
se prende é a borda: cada opção da linha de comando chega ao serviço com o mesmo valor, e a
resposta tem os mesmos campos.
"""

from __future__ import annotations

import importlib
import inspect
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import ANY, Mock

import pytest

from felixo_notion_mcp import NotionClient
from felixo_notion_mcp.api.cli import notion_tasks
from felixo_notion_mcp.integrations import github as github_mod
from felixo_notion_mcp.services import coleta, conteudo, ingestao, inventario_github

UUID = "3e691f95-497e-816b-b57e-e8ae6be6d500"
LINK = f"https://www.notion.so/espaco/Ler-{UUID.replace('-', '')}?pvs=4"
OUTRO = "1e691f95-497e-816b-b57e-e8ae6be6d511"
CLIENTE = Mock(spec=NotionClient)
CRIADOS = [conteudo.BlocoCriado("b1", "paragraph")]
LIMPEZA = conteudo.ResultadoLimpeza(
    apagados=1,
    preservados=[("i1", "image")],
    apagados_ids=[("p9", "paragraph")],
    motivos={"i1": "imagem"},
)
DADOS_DA_LIMPEZA = {
    "blocos_apagados": 1,
    "blocos_apagados_ids": [{"id": "p9", "tipo": "paragraph"}],
    "blocos_preservados": [{"id": "i1", "tipo": "image", "motivo": "imagem"}],
    "desfazer": "notion-tasks restaurar-bloco p9",
}


@pytest.fixture(autouse=True)
def _ambiente(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "gh-de-teste")
    monkeypatch.delenv("GITHUB_CONTAS", raising=False)


def _executar(argv):
    return notion_tasks.executar(
        ["--json", *argv], tasklist_factory=Mock(), client_factory=lambda: CLIENTE
    )


def _dublar(monkeypatch, servico, retorno):
    """Troca ``modulo.funcao`` por um duplo e devolve a lista das chamadas, já normalizadas."""

    modulo, nome = servico.rsplit(".", 1)
    alvo = importlib.import_module(f"felixo_notion_mcp.{modulo}")
    assinatura = inspect.signature(getattr(alvo, nome))
    chamadas = []

    def duplo(*args, **kwargs):
        chamada = assinatura.bind(*args, **kwargs)
        chamada.apply_defaults()
        chamadas.append(chamada.arguments)
        if isinstance(retorno, Exception):
            raise retorno
        return retorno

    monkeypatch.setattr(alvo, nome, duplo)
    return chamadas


ESCRITA = {
    "page_id": UUID,
    "markdown": "  # A",
    "substituir": False,
    "apagar_nao_recriaveis": False,
    "mesmo_com_database": False,
    "apos_bloco_id": None,
    "inicio": False,
    "cliente": CLIENTE,
}
RESPOSTA_ESCRITA = {
    "id": UUID,
    "blocos_anexados": 1,
    "substituiu": False,
    "posicao": {"tipo": "fim"},
    "blocos_criados": [{"id": "b1", "tipo": "paragraph"}],
}
TROCA = conteudo.ResultadoTroca("b1", "paragraph", 1, "novo", "2026-12-30T10:00:00Z")
BLOCO_EDITADO = {
    "id": "b1",
    "type": "paragraph",
    "paragraph": {"rich_text": [{"type": "text", "text": {"content": "A"}, "plain_text": "A"}]},
    "last_edited_time": "2026-12-30T10:00:00Z",
}
EDITADO = {
    "id": "b1",
    "editado": True,
    "tipo": "paragraph",
    "markdown": "A",
    "editado_em": "2026-12-30T10:00:00Z",
}
EXCLUSAO = SimpleNamespace(id="b1", tipo="paragraph", resumo="A", tem_filhos=False)
MOVIMENTO = SimpleNamespace(
    para_dict=lambda: {"tipo_pai": "page_id", "colunas_acrescentadas_no_destino": []}
)
VIEW = {
    "database_id": UUID,
    "propriedade": "Prazo",
    "direcao": "asc",
    "view_id": None,
    "tipo": "table",
    "nome": None,
    "cliente": CLIENTE,
}
REPOS = {
    "contas": ["a", "b"],
    "database_id": UUID,
    "github_client": ANY,
    "notion_client": CLIENTE,
    "campos": None,
    "sincronizar_readme": True,
    "contas_sem_readme": ANY,
    "ignorar_arquivados": False,
    "apenas_mudancas": False,
}
RESUMO_REPOS = {
    "repos_encontrados": 0,
    "paginas_criadas": 0,
    "paginas_atualizadas": 0,
    "paginas_puladas": 0,
    "readmes_escritos": 0,
    "readmes_atualizados": 0,
    "erros": [],
    "avisos": [],
}

#: (linha de comando, serviço, o que ele devolve, o que ele recebe, os dados da resposta)
CASOS = [
    (
        ["linhas", LINK],
        "services.conteudo.listar_linhas",
        [{"id": "l1"}],
        {"database_id": UUID, "propriedades": False, "cliente": CLIENTE},
        {"id": UUID, "linhas": [{"id": "l1"}]},
    ),
    (
        ["linhas", "db1", "--completo"],
        "services.conteudo.listar_linhas",
        [],
        {"database_id": "db1", "propriedades": True, "cliente": CLIENTE},
        {"id": "db1", "linhas": []},
    ),
    (
        ["escrever", LINK, "  # A"],
        "services.conteudo.escrever_conteudo",
        conteudo.ResultadoEscrita(1, criados=CRIADOS),
        ESCRITA,
        RESPOSTA_ESCRITA,
    ),
    (
        ["escrever", LINK, "  # A", "--apos", "b7", "--mesmo-com-database"],
        "services.conteudo.escrever_conteudo",
        conteudo.ResultadoEscrita(1, criados=CRIADOS),
        {**ESCRITA, "apos_bloco_id": "b7", "mesmo_com_database": True},
        {**RESPOSTA_ESCRITA, "posicao": {"tipo": "apos_bloco", "bloco_id": "b7"}},
    ),
    (
        ["escrever", LINK, "  # A", "--inicio"],
        "services.conteudo.escrever_conteudo",
        conteudo.ResultadoEscrita(1, criados=CRIADOS),
        {**ESCRITA, "inicio": True},
        {**RESPOSTA_ESCRITA, "posicao": {"tipo": "inicio"}},
    ),
    (
        ["escrever", LINK, "  # A", "--substituir"],
        "services.conteudo.escrever_conteudo",
        conteudo.ResultadoEscrita(1, limpeza=LIMPEZA, criados=CRIADOS),
        {**ESCRITA, "substituir": True},
        {
            **RESPOSTA_ESCRITA,
            **DADOS_DA_LIMPEZA,
            "substituiu": True,
            "aviso": "Preservados blocos que não se recriam a partir de Markdown (image); o "
            "conteúdo novo entrou depois deles (o motivo de cada um está em "
            "blocos_preservados). Use --apagar-tudo para apagá-los também.",
        },
    ),
    (
        ["escrever", LINK, "  # A", "--substituir", "--apagar-tudo"],
        "services.conteudo.escrever_conteudo",
        conteudo.ResultadoEscrita(1, limpeza=conteudo.ResultadoLimpeza(), criados=CRIADOS),
        {**ESCRITA, "substituir": True, "apagar_nao_recriaveis": True},
        {
            **RESPOSTA_ESCRITA,
            "substituiu": True,
            "blocos_apagados": 0,
            "blocos_apagados_ids": [],
            "blocos_preservados": [],
        },
    ),
    (
        ["editar-bloco", "b1", "  A"],
        "services.conteudo.editar_bloco",
        BLOCO_EDITADO,
        {
            "block_id": "b1",
            "markdown": "  A",
            "conferir_atual": True,
            "aceitar_perda_de_formatacao": False,
            "cliente": CLIENTE,
        },
        EDITADO,
    ),
    (
        ["editar-bloco", "b1", "A", "--aceitar-perda-de-formatacao"],
        "services.conteudo.editar_bloco",
        BLOCO_EDITADO,
        {
            "block_id": "b1",
            "markdown": "A",
            "conferir_atual": True,
            "aceitar_perda_de_formatacao": True,
            "cliente": CLIENTE,
        },
        EDITADO,
    ),
    (
        ["editar-bloco", "b1", "--trocar", " x ", "--por", "", "--todas"],
        "services.conteudo.trocar_trecho",
        TROCA,
        {"block_id": "b1", "antigo": " x ", "novo": "", "todas": True, "cliente": CLIENTE},
        {**EDITADO, "ocorrencias": 1, "markdown": "novo"},
    ),
    (
        ["apagar-bloco", "b1", "--sim"],
        "services.conteudo.apagar_bloco_verificado",
        EXCLUSAO,
        {"block_id": "b1", "forcar_tipos_arriscados": False, "cliente": CLIENTE},
        {
            "id": "b1",
            "apagado": True,
            "tipo": "paragraph",
            "resumo": "A",
            "tem_filhos": False,
            "desfazer": "notion-tasks restaurar-bloco b1",
        },
    ),
    (
        ["mover-pagina", LINK, OUTRO],
        "services.movimentacao.mover_pagina",
        MOVIMENTO,
        {
            "page_id": UUID,
            "novo_pai_id": OUTRO,
            "tipo_pai": "page_id",
            "dry_run": False,
            "aceitar_perdas": False,
            "cliente": CLIENTE,
        },
        {
            "id": UUID,
            "novo_pai": OUTRO,
            "tipo_pai": "page_id",
            "dry_run": False,
            "colunas_acrescentadas_no_destino": [],
            "aviso": "Movimento conferido: o pai relido é o destino pedido.",
        },
    ),
    (
        "mover-pagina p1 d1 --tipo-pai database_id --dry-run --aceitar-perdas".split(),
        "services.movimentacao.mover_pagina",
        SimpleNamespace(
            para_dict=lambda: {
                "tipo_pai": "database_id",
                "colunas_acrescentadas_no_destino": [{"nome": "Nota"}],
            }
        ),
        {
            "page_id": "p1",
            "novo_pai_id": "d1",
            "tipo_pai": "database_id",
            "dry_run": True,
            "aceitar_perdas": True,
            "cliente": CLIENTE,
        },
        {
            "id": "p1",
            "novo_pai": "d1",
            "tipo_pai": "database_id",
            "dry_run": True,
            "colunas_acrescentadas_no_destino": [{"nome": "Nota"}],
            "aviso": "Simulação: nada foi movido.",
        },
    ),
    (
        ["ordenar-view", LINK, " Prazo ", "--direcao", "asc"],
        "services.views.ordenar_view",
        SimpleNamespace(para_dict=lambda: {"view_id": "v1"}),
        VIEW,
        {"view_id": "v1"},
    ),
    (
        ["ordenar-view", LINK, "Prazo", "--view", "v1", "--tipo", "board", "--nome", " Lista "],
        "services.views.ordenar_view",
        SimpleNamespace(para_dict=lambda: {"view_id": "v1"}),
        {**VIEW, "direcao": "desc", "view_id": "v1", "tipo": "board", "nome": "Lista"},
        {"view_id": "v1"},
    ),
    (
        "registro-diario garantir db1 21-10-2026 --set Banho=Sim --conteudo".split() + ["  - a"],
        "services.registro_diario.garantir_dia",
        {"criado": True},
        {
            "database_id": "db1",
            "dia": date(2026, 10, 21),
            "status": "Aberto",
            "valores": {"Banho": "Sim"},
            "conteudo": "  - a",
            "cliente": CLIENTE,
        },
        {"criado": True},
    ),
    (
        "registro-diario pendencias db1 2026-10-21 --origem p20 --dry-run".split()
        + ["--status", "Em andamento", "--conteudo", "  - a"],
        "services.registro_diario.levar_pendencias",
        {"criado": False},
        {
            "database_id": "db1",
            "dia": date(2026, 10, 21),
            "origem_id": "p20",
            "status": "Em andamento",
            "valores": {},
            "fecho": "  - a",
            "dry_run": True,
            "cliente": CLIENTE,
        },
        {"criado": False},
    ),
    (
        "registro-diario estimar db1 --de 20-10-2026 --ate 2026-10-21 --autor eu".split()
        + ["--relatorios", "r1", "--trabalho", "x,y", "--aplicar", "--sobrescrever"],
        "services.registro_diario.estimar_periodo",
        {"dias": []},
        {
            "database_id": "db1",
            "desde": date(2026, 10, 20),
            "ate": date(2026, 10, 21),
            "autor": "eu",
            "github": ANY,
            "relatorios_id": "r1",
            "trabalho": ["x", "y"],
            "aplicar": True,
            "sobrescrever": True,
            "cliente": CLIENTE,
        },
        {"dias": []},
    ),
    (
        ["atualizar-github", "--contas", "a,b", "--database", LINK],
        "services.inventario_github.atualizar_repos",
        inventario_github.ResumoInventario(),
        REPOS,
        RESUMO_REPOS,
    ),
    (
        ["atualizar-github", "--contas", "a,b", "--database", UUID, "--sem-readme"]
        + ["--sem-arquivados", "--apenas-mudancas"],
        "services.inventario_github.atualizar_repos",
        inventario_github.ResumoInventario(),
        {
            **REPOS,
            "sincronizar_readme": False,
            "ignorar_arquivados": True,
            "apenas_mudancas": True,
        },
        RESUMO_REPOS,
    ),
    (
        ["coletar-artigos", "https://b.dev", "--sem-pagina-inicial"],
        "services.coleta.descobrir_artigos",
        coleta.Descoberta(site="https://b.dev", fontes=["feed"], artigos=[]),
        {"site": "https://b.dev", "usar_pagina_inicial": False, "baixar": ANY},
        {"site": "https://b.dev", "fontes": ["feed"], "total": 0, "artigos": []},
    ),
]


@pytest.mark.parametrize(
    ("argv", "servico", "retorno", "recebe", "dados"),
    CASOS,
    ids=[" ".join(caso[0])[:60].replace(LINK, "<link>") for caso in CASOS],
)
def test_opcoes_chegam_ao_servico(argv, servico, retorno, recebe, dados, monkeypatch):
    chamadas = _dublar(monkeypatch, servico, retorno)

    assert _executar(argv) == (0, {"ok": True, "dados": dados})
    assert [dict(c) for c in chamadas] == [recebe]


def test_sem_readme_por_conta(monkeypatch):
    chamadas = _dublar(
        monkeypatch,
        "services.inventario_github.atualizar_repos",
        inventario_github.ResumoInventario(),
    )

    _executar(["atualizar-github", "--contas", "a,b", "--database", "d", "--sem-readme", "b"])

    assert chamadas[0]["sincronizar_readme"] is True
    assert list(chamadas[0]["contas_sem_readme"]) == ["b"]


def test_estimar_usa_o_token_do_gh_quando_o_ambiente_nao_tem(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN")
    monkeypatch.setattr(notion_tasks, "_token_github", lambda: "do-gh")
    tokens = []
    original = github_mod.GitHubClient.__init__

    def anotar(self, token=None, *args, **kwargs):
        tokens.append(token)
        original(self, token, *args, **kwargs)

    monkeypatch.setattr(github_mod.GitHubClient, "__init__", anotar)
    _dublar(monkeypatch, "services.registro_diario.estimar_periodo", {})

    _executar("registro-diario estimar db1 --de 2026-10-20 --ate 2026-10-21 --autor eu".split())

    assert tokens == ["do-gh"]


PAGINA = {"id": UUID, "tipo": "page", "propriedades": {"Nome": "Ler"}, "markdown": "oi"}


def test_conteudo_de_pagina_comum(monkeypatch):
    _dublar(monkeypatch, "services.conteudo.ler_pagina_ou_database", dict(PAGINA))
    chamadas = _dublar(monkeypatch, "services.conteudo.databases_da_pagina", [])

    assert _executar(["conteudo", LINK]) == (0, {"ok": True, "dados": PAGINA})
    assert [dict(c) for c in chamadas] == [
        {"page_id": UUID, "profundo": False, "cliente": CLIENTE}
    ]


def test_conteudo_avisa_que_a_pagina_contem_database(monkeypatch):
    _dublar(monkeypatch, "services.conteudo.ler_pagina_ou_database", dict(PAGINA))
    _dublar(monkeypatch, "services.conteudo.databases_da_pagina", [("d1", "Livros"), ("d2", "")])

    assert _executar(["conteudo", UUID])[1]["dados"] == {
        **PAGINA,
        "databases_dentro": [
            {"id": "d1", "titulo": "Livros"},
            {"id": "d2", "titulo": "(sem título)"},
        ],
        "aviso": "ATENÇÃO: esta página CONTÉM database(s) — Livros (d1); (sem título) (d2). O "
        "conteúdo de verdade são as LINHAS delas, não o corpo desta página. Use 'linhas "
        "<database_id>' para listar e trabalhe na linha certa. 'escrever' aqui é recusado por "
        "padrão, porque criaria um bloco solto abaixo da tabela.",
    }


def test_conteudo_de_database_traz_as_linhas(monkeypatch):
    database = {"id": "d1", "tipo": "database", "markdown": "", "linhas": [{"id": "l1"}]}
    _dublar(monkeypatch, "services.conteudo.ler_pagina_ou_database", dict(database))
    chamadas = _dublar(monkeypatch, "services.conteudo.databases_da_pagina", [])

    assert _executar(["conteudo", "d1"])[1]["dados"] == {
        **database,
        "aviso": "Isto é um database: o conteúdo são as linhas, não blocos. Use 'linhas' para "
        "listá-las (já incluídas em 'linhas' abaixo).",
    }
    assert chamadas == []


DATABASES = [
    {"id": "d2", "title": [{"plain_text": "Zeta"}], "url": "u2"},
    {"id": "d1", "title": [], "url": None},
]


def test_databases_mantem_a_ordem_do_notion(monkeypatch):
    monkeypatch.setattr(CLIENTE, "buscar", Mock(return_value=DATABASES))

    assert _executar(["databases", "--query", " Z "])[1]["dados"] == [
        {"id": "d2", "titulo": "Zeta", "url": "u2"},
        {"id": "d1", "titulo": "(sem título)", "url": None},
    ]
    CLIENTE.buscar.assert_called_once_with(
        query="Z", buscar_todos=True, filtro={"property": "object", "value": "database"}
    )


def test_database_atual(monkeypatch):
    vazio = {"database_id": "", "titulo": "", "url": "", "data_sources": []}
    assert _executar(["database-atual"]) == (0, {"ok": True, "dados": vazio})

    monkeypatch.setenv("NOTION_DATABASE_ID", "d2")
    monkeypatch.setattr(CLIENTE, "get_database", Mock(return_value=DATABASES[0]))
    monkeypatch.setattr(
        CLIENTE, "listar_data_sources", Mock(return_value=[{"name": "Fonte"}, {"id": "x"}])
    )
    assert _executar(["database-atual"])[1]["dados"] == {
        "database_id": "d2",
        "titulo": "Zeta",
        "url": "u2",
        "data_sources": ["Fonte"],
    }


def test_importar_planilha(monkeypatch, tmp_path):
    planilha = tmp_path / "p.csv"
    planilha.write_text("Nome,Nota\nA,1\n", encoding="utf-8")
    chamadas = _dublar(
        monkeypatch, "services.ingestao.ingerir", ingestao.ResultadoIngestao(criados=1)
    )

    _codigo, saida = _executar(
        ["importar-planilha", LINK, str(planilha), "--tipo", "Nota=numero", "--dry-run"]
        + ["--coluna-titulo", "Nome", "--renomear", "Nota=Valor", "--chave", " Nome "]
    )

    assert saida["dados"] == {
        "database_id": UUID,
        "arquivo": str(planilha),
        "criados": 1,
        "atualizados": 0,
        "erros": 0,
        "itens_processados": ANY,
        "falhas": [],
        "conflitos": [],
        "simulado": False,
    }
    (chamada,) = chamadas
    assert (chamada["database_id"], chamada["simular"], chamada["client"]) == (UUID, True, CLIENTE)
    esperada = ingestao.FontePlanilha(
        str(planilha),
        coluna_titulo="Nome",
        tipos={"Nota": "numero"},
        renomear={"Nota": "Valor"},
        chave="Nome",
    )
    assert vars(chamada["fonte"]) == vars(esperada)


@pytest.mark.parametrize("pasta", ["", "lote"])
def test_importar_tarefas(pasta, monkeypatch):
    lidas = _dublar(monkeypatch, "services.importacao_tarefas.carregar_lote", ["r"])
    chamadas = _dublar(monkeypatch, "services.importacao_tarefas.importar_tarefas", {"ok": 1})

    saida = _executar(
        ["importar-tarefas", pasta, "--database", LINK, "--so", "a", "--conferir"]
        + ["--paralelo", "2", "--dry-run"]
    )

    assert saida == (0, {"ok": True, "dados": {"ok": 1}})
    # Pasta vazia vale como a pasta atual.
    assert (Path(lidas[0]["pasta"]), lidas[0]["so"]) == (Path(pasta), ["a"])
    assert [dict(c) for c in chamadas] == [
        {
            "lote": ["r"],
            "database_id": UUID,
            "paralelo": 2,
            "dry_run": True,
            "conferir": True,
            "cliente": CLIENTE,
        }
    ]


def test_importar_artigos(monkeypatch, tmp_path):
    lidas = _dublar(monkeypatch, "services.biblioteca.carregar_rascunhos", ["a"])
    chamadas = _dublar(monkeypatch, "services.biblioteca.importar_artigos", {"criados": 0})

    saida = _executar(
        ["importar-artigos", str(tmp_path), "--database", "db1", "--opcao-nova", "Tema=IA"]
        + ["--opcoes-livres", "Autor", "--nao-completar", "Status=Lido", "--paralelo", "2"]
    )

    assert saida == (0, {"ok": True, "dados": {"criados": 0}})
    assert [Path(c["pasta"]) for c in lidas] == [tmp_path]
    (chamada,) = chamadas
    assert chamada["progresso"] is not None
    assert {k: v for k, v in chamada.items() if k not in {"progresso", "nao_completar"}} == {
        "artigos": ["a"],
        "database": "db1",
        "cliente": CLIENTE,
        "opcoes_novas": {"Tema": {"IA"}},
        "opcoes_livres": ["Autor"],
        "paralelo": 2,
        "dry_run": False,
    }
    assert list(chamada["nao_completar"]) == [("Status", "Lido")]


def test_coletar_artigos_com_extracao(monkeypatch):
    achado = SimpleNamespace(url="https://b.dev/a", titulo="A")
    _dublar(
        monkeypatch,
        "services.coleta.descobrir_artigos",
        coleta.Descoberta(site="https://b.dev", fontes=["feed"], artigos=[achado]),
    )
    _dublar(
        monkeypatch,
        "services.coleta.coletar_artigo",
        SimpleNamespace(url="https://b.dev/a", texto="um dois três"),
    )

    assert _executar(["coletar-artigos", "https://b.dev", "--extrair"])[1]["dados"] == {
        "site": "https://b.dev",
        "fontes": ["feed"],
        "total": 1,
        "artigos": [{"url": "https://b.dev/a", "texto": "um dois três", "palavras": 3}],
    }


def test_artigo_pdf(monkeypatch, tmp_path):
    artigo, saida = tmp_path / "a.md", tmp_path / "a.pdf"
    artigo.write_text("# A", encoding="utf-8")
    saida.write_bytes(b"pdf")
    chamadas = _dublar(monkeypatch, "integrations.pdf.gerar_pdf", saida)

    resposta = _executar(
        ["artigo-pdf", str(artigo), str(saida), "--url-original", "u", "--autor", "eu"]
        + ["--licenca", "MIT", "--titular", "T", "--reduzir-imagens", str(tmp_path)]
        + ["--largura-imagens", "900", "--qualidade-imagens", "70", "--tempo-limite-s", "10"]
    )

    assert resposta == (0, {"ok": True, "dados": {"pdf": str(saida), "bytes": 3}})
    (chamada,) = chamadas
    assert {k: chamada[k] for k in list(chamada)[:6]} == {
        "texto": "# A",
        "saida": saida,
        "url_original": "u",
        "autor": "eu",
        "licenca": "MIT",
        "titular": "T",
    }
    assert chamada["cache_imagens"] == tmp_path
    assert (chamada["largura_imagens"], chamada["qualidade_imagens"]) == (900, 70)
    assert chamada["tempo_limite_s"] == 10


def test_gerar_capa(monkeypatch, tmp_path):
    destino = tmp_path / "c.png"
    destino.write_bytes(b"png!")
    chamadas = _dublar(monkeypatch, "integrations.imagens.gerar_capa", destino)

    resposta = _executar(["gerar-capa", "T", "S", str(destino), "--estilo", "escuro"])

    assert resposta == (0, {"ok": True, "dados": {"capa": str(destino), "bytes": 4}})
    assert [dict(c) for c in chamadas] == [
        {"titulo": "T", "subtitulo": "S", "destino": destino, "estilo": "escuro", "semente": None}
    ]
