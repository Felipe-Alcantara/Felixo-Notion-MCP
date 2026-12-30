"""Operações sobre o database de tarefas."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp import TaskList
from felixo_notion_mcp.api.operations.entrada import (
    markdown_opcional,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import (
    Contexto,
    Disponibilidade,
    Efeito,
    operacao,
)
from felixo_notion_mcp.core.utils import chave_de_id


def tarefa_dict(tarefa: Any) -> dict[str, Any]:
    """Serializa todos os campos públicos de uma ``Tarefa`` (``bruto`` fica de fora)."""

    return {
        "id": tarefa.id,
        "nome": tarefa.nome,
        "status": tarefa.status,
        "prazo": tarefa.prazo,
        "duracao": tarefa.duracao,
        "areas": tarefa.areas,
        "areas_nomes": tarefa.areas_nomes,
        "url": tarefa.url,
    }


@operacao(Efeito.LEITURA, cli="listar", antigo="notion.list_tasks", essencial=True)
def listar(
    contexto: Contexto,
    status: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
) -> list[dict[str, Any]]:
    """Lista as tarefas do database de tarefas, todas ou só as que passam nos filtros.

    Args:
        status: Nome da etapa (ex.: "Entrada").
        duracao: Nome do esforço (ex.: "Dias").
        areas: IDs das áreas da vida.

    Returns:
        Tarefas com id, nome, status, prazo, duracao, areas (IDs), areas_nomes e url.
    """

    from felixo_notion_mcp.services import tarefas as svc

    tarefas = svc.listar_tarefas(
        status=texto_opcional(status),
        duracao=texto_opcional(duracao),
        areas=areas,
        tasklist=contexto.tasklist,
    )
    return [tarefa_dict(t) for t in tarefas]


@operacao(Efeito.LEITURA, cli="ler")
def ler(contexto: Contexto, task_id: str) -> dict[str, Any]:
    """Lê uma tarefa do database de tarefas pelo ID. Para qualquer outra página, ``conteudo``."""

    procurado = chave_de_id(texto_obrigatorio(task_id, "task_id"))
    for tarefa in listar(contexto):
        if chave_de_id(tarefa["id"]) == procurado:
            return tarefa
    raise ValueError(
        "Tarefa não encontrada no database padrão (NOTION_DATABASE_ID). Se o ID é de "
        "uma linha de outro database ou de uma página solta, leia com 'conteudo <id>'."
    )


@operacao(Efeito.CRIACAO, cli="criar", antigo="notion.create_task", essencial=True)
def criar(
    contexto: Contexto,
    nome: str,
    status: str | None = None,
    prazo: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
    database_id: str | None = None,
    propriedades: dict[str, str] | None = None,
    conteudo: str | None = None,
    pular_existente: bool = False,
    estrito: bool = False,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Cria uma linha no database de tarefas ou em qualquer outro, com colunas e corpo.

    Args:
        nome: Título da linha.
        status: Etapa inicial (ex.: "Entrada").
        prazo: Data no formato AAAA-MM-DD.
        duracao: Esforço (ex.: "Dias").
        areas: IDs das áreas da vida.
        database_id: Database de destino, se não for o de tarefas.
        propriedades: Outras colunas, ``nome -> valor`` (listas em CSV). Confira os nomes em
            ``schema``. Uma URL do GitHub em "URL de referência" resolve "Projeto".
        conteudo: Corpo da linha, em Markdown.
        pular_existente: Se já houver linha com este título, devolve o ID dela e não cria.
        estrito: Recusa URL, projeto ou título fora do padrão antes de gravar.
        dry_run: Só confere e mostra o plano.

    Returns:
        A linha criada, com os campos de ``listar`` e o que foi gravado a mais. Campo que não
        cabe no database é recusado antes de criar. Se algo falhar depois da criação, o erro
        traz o ID: complete a linha, não crie outra.
    """

    from felixo_notion_mcp.services import linhas, preflight
    from felixo_notion_mcp.services import tarefas as svc

    titulo = texto_obrigatorio(nome, "nome")
    destino = texto_opcional(database_id)
    tasklist = TaskList(contexto.cliente, destino) if destino else contexto.tasklist
    destino = destino or contexto.database_id
    if pular_existente:
        existente = svc.ler_linhas_existentes(destino, cliente=contexto.cliente).localizar(titulo)
        if existente is not None:
            return {"id": existente, "nome": titulo, "ja_existia": True}
    valores = dict(propriedades or {})
    plano = None
    if linhas.precisa_de_preflight(valores, estrito=estrito, dry_run=dry_run):
        plano = preflight.preflight_criar(
            titulo, valores, cliente=contexto.cliente, database_id=destino, estrito=estrito
        )
        valores = plano.valores
    campos = {
        "status": texto_opcional(status),
        "prazo": texto_opcional(prazo),
        "duracao": texto_opcional(duracao),
        "areas": areas,
    }
    corpo = markdown_opcional(conteudo)
    if dry_run:
        tasklist.conferir_criacao(titulo, **campos)
        informados = {campo: valor for campo, valor in campos.items() if valor is not None}
        return {**linhas.plano_de_criacao(titulo, destino, valores, corpo, plano), **informados}

    dados = tarefa_dict(svc.criar_tarefa(titulo, **campos, tasklist=tasklist))
    if valores or plano or corpo:
        dados.update(
            linhas.completar_linha_nova(
                dados["id"], valores, corpo, plano, cliente=contexto.cliente
            )
        )
    return dados


@operacao(Efeito.ALTERACAO, cli="editar", essencial=True)
def editar(
    contexto: Contexto,
    task_id: str,
    nome: str | None = None,
    status: str | None = None,
    prazo: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
) -> dict[str, Any]:
    """Edita um ou mais campos de uma tarefa; mover e concluir são mudar o ``status``.

    Os valores aceitos em ``status`` e ``duracao`` estão em ``opcoes``. ``areas`` são IDs, e a
    lista vazia tira todas. Para outra coluna, use ``editar_linha``.
    """

    from felixo_notion_mcp.services import tarefas as svc

    tarefa = svc.editar_tarefa(
        texto_obrigatorio(task_id, "task_id"),
        nome=texto_opcional(nome),
        status=texto_opcional(status),
        prazo=texto_opcional(prazo),
        duracao=texto_opcional(duracao),
        areas=areas,
        tasklist=contexto.tasklist,
    )
    return tarefa_dict(tarefa)


@operacao(Efeito.LEITURA, cli="opcoes", essencial=True)
def opcoes(contexto: Contexto) -> dict[str, Any]:
    """Valores aceitos em status, duração e áreas do database de tarefas."""

    from felixo_notion_mcp.services import tarefas as svc

    return svc.listar_opcoes(tasklist=contexto.tasklist)


@operacao(Efeito.LEITURA, cli="database-atual")
def database_atual(contexto: Contexto) -> dict[str, Any]:
    """Database de tarefas em uso: id, título, URL e fontes de dados."""

    from felixo_notion_mcp.services import tarefas as svc

    if not contexto.database_id:
        raise ValueError("NOTION_DATABASE_ID não configurado.")
    return svc.obter_database_atual(contexto.database_id, cliente=contexto.cliente)


@operacao(Efeito.ALTERACAO, cli="mover", antigo="notion.move_status")
def mover(contexto: Contexto, task_id: str, status: str) -> dict[str, Any]:
    """Move uma tarefa para outro status (o nome da etapa, como em ``opcoes``)."""

    from felixo_notion_mcp.services import tarefas as svc

    task_id_normalizado = texto_obrigatorio(task_id, "task_id")
    status_normalizado = texto_obrigatorio(status, "status")
    tarefa = svc.mover_status(
        task_id_normalizado,
        status_normalizado,
        tasklist=contexto.tasklist,
    )
    return tarefa_dict(tarefa)


@operacao(Efeito.ALTERACAO, cli="concluir", antigo="notion.conclude_task")
def concluir(contexto: Contexto, task_id: str, status_concluido: str) -> dict[str, Any]:
    """Conclui uma tarefa. ``status_concluido`` é a etapa de conclusão (ex.: "Concluída")."""

    from felixo_notion_mcp.services import tarefas as svc

    task_id_normalizado = texto_obrigatorio(task_id, "task_id")
    status_normalizado = texto_obrigatorio(status_concluido, "status_concluido")
    tarefa = svc.concluir_tarefa(
        task_id_normalizado,
        status_normalizado,
        tasklist=contexto.tasklist,
    )
    return tarefa_dict(tarefa)


@operacao(
    Efeito.CRIACAO, cli="importar-tarefas", antigo="notion.import_tasks",
    disponibilidade=Disponibilidade.LOCAL,
)
def importar_tarefas(
    contexto: Contexto,
    pasta: str,
    database_id: str,
    so: list[str] | None = None,
    paralelo: int = 4,
    dry_run: bool = False,
    conferir: bool = False,
) -> dict[str, Any]:
    """Grava um lote de rascunhos como tarefas num database, sem duplicar.

    ``dry_run`` só valida e mostra o plano. ``pasta`` tem ``<chave>.json`` (``chave``, ``titulo``,
    ``propriedades``, ``relacoes`` com ``alvo``/``coluna``/``motivo``) e ``<chave>.md``
    (o corpo); ``lote.json`` opcional traz as ``propriedades`` comuns e ``simetricas``
    (relações de mão única do próprio database que são simétricas, como "Subtarefas
    relacionadas"; sem a declaração, elas são recusadas, porque podem ser hierarquia).
    Valida tudo pelo schema antes de escrever, pula títulos que já existem, escreve
    corpo só em página vazia, liga as relações nos dois sentidos e escreve "Tarefas
    relacionadas" nas duas pontas. ``conferir`` relê tudo ao fim e devolve ``problemas``.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import importacao_tarefas as svc

    return svc.importar_tarefas(
        svc.carregar_lote(Path(texto_obrigatorio(pasta, "pasta")), so=so),
        texto_obrigatorio(database_id, "database_id"),
        paralelo=paralelo,
        dry_run=dry_run,
        conferir=conferir,
        cliente=contexto.cliente,
    )
