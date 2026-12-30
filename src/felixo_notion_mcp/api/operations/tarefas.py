"""Operações sobre o database de tarefas."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import texto_obrigatorio, texto_opcional
from felixo_notion_mcp.api.operations.registro import Contexto, Efeito, operacao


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


@operacao(Efeito.LEITURA, cli="listar", antigo="notion.list_tasks")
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


@operacao(Efeito.CRIACAO, cli="criar", antigo="notion.create_task")
def criar(
    contexto: Contexto,
    nome: str,
    status: str | None = None,
    prazo: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
) -> dict[str, Any]:
    """Cria uma tarefa no database de tarefas.

    Ferramenta de escrita — requer confirmação do usuário.

    Args:
        nome: Título da tarefa.
        status: Etapa inicial (ex.: "Entrada").
        prazo: Data no formato AAAA-MM-DD.
        duracao: Esforço (ex.: "Dias").
        areas: IDs das áreas da vida.

    Returns:
        A tarefa criada, com os mesmos campos de ``listar``.
    """

    from felixo_notion_mcp.services import tarefas as svc

    tarefa = svc.criar_tarefa(
        texto_obrigatorio(nome, "nome"),
        status=texto_opcional(status),
        prazo=texto_opcional(prazo),
        duracao=texto_opcional(duracao),
        areas=areas,
        tasklist=contexto.tasklist,
    )
    return tarefa_dict(tarefa)


@operacao(Efeito.ALTERACAO, cli="editar", mcp=False)
def editar(
    contexto: Contexto,
    task_id: str,
    nome: str | None = None,
    status: str | None = None,
    prazo: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
) -> dict[str, Any]:
    """Edita um ou mais campos de uma tarefa; mover e concluir são mudar o ``status``."""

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


@operacao(Efeito.LEITURA, cli="opcoes", mcp=False)
def opcoes(contexto: Contexto) -> dict[str, Any]:
    """Valores aceitos em status, duração e áreas do database de tarefas."""

    from felixo_notion_mcp.services import tarefas as svc

    return svc.listar_opcoes(tasklist=contexto.tasklist)


@operacao(Efeito.LEITURA, cli="database-atual", mcp=False)
def database_atual(contexto: Contexto) -> dict[str, Any]:
    """Database de tarefas em uso: id, título, URL e fontes de dados."""

    from felixo_notion_mcp.services import tarefas as svc

    if not contexto.database_id:
        raise ValueError("NOTION_DATABASE_ID não configurado.")
    return svc.obter_database_atual(contexto.database_id, cliente=contexto.cliente)


@operacao(Efeito.ALTERACAO, cli="mover", antigo="notion.move_status")
def mover(contexto: Contexto, task_id: str, status: str) -> dict[str, Any]:
    """Move uma tarefa para outro status no Notion.

    Ferramenta de escrita (write) — requer confirmacao do usuario.

    Args:
        task_id: ID da tarefa no Notion.
        status: Nova etapa (ex.: "Assim que possível").

    Returns:
        A tarefa como ficou, com os mesmos campos de ``listar``.
    """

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
    """Conclui uma tarefa no Notion com o status de conclusao informado.

    Ferramenta de escrita (write) — requer confirmacao do usuario.

    Args:
        task_id: ID da tarefa no Notion.
        status_concluido: Nome da etapa que representa conclusão.
                          (ex.: "Concluída").

    Returns:
        A tarefa como ficou, com os mesmos campos de ``listar``.
    """

    from felixo_notion_mcp.services import tarefas as svc

    task_id_normalizado = texto_obrigatorio(task_id, "task_id")
    status_normalizado = texto_obrigatorio(status_concluido, "status_concluido")
    tarefa = svc.concluir_tarefa(
        task_id_normalizado,
        status_normalizado,
        tasklist=contexto.tasklist,
    )
    return tarefa_dict(tarefa)


@operacao(Efeito.CRIACAO, cli="importar-tarefas", antigo="notion.import_tasks")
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

    Ferramenta de escrita — requer confirmação do usuário (``dry_run`` só valida e
    mostra o plano). ``pasta`` tem ``<chave>.json`` (``chave``, ``titulo``,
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
