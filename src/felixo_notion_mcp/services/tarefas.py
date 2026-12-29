"""Casos de uso de tarefas — a regra de negócio fina sobre a ``TaskList``.

Cada função é um caso de uso: recebe dados simples, delega à ``TaskList`` do
``domain.tasks`` e devolve objetos :class:`Tarefa`. Esta camada **não conhece
HTTP** (isso é da camada ``api``) nem o **formato cru do Notion** (isso é do
``domain`` e ``integrations``) — é a fronteira de negócio do servidor.

A ``TaskList`` é resolvida da configuração do servidor por padrão, mas pode ser
**injetada** (testes, ou um database alternativo). Isso mantém estas funções
puras e testáveis sem token nem rede real.
"""

from __future__ import annotations

import re
from typing import Any

from felixo_notion_mcp import NotionClient, Tarefa, TaskList
from felixo_notion_mcp.domain.readers import ler_rich_text, ler_title
from felixo_notion_mcp.services.busca_conteudo import sem_acentos

#: Coluna de texto com a chave de origem da linha, a mesma que a ingestão usa.
COLUNA_ORIGEM = "Origem"


def _titulo_database(database: dict[str, Any]) -> str:
    """Extrai o título legível de um database do Notion."""

    partes = database.get("title", [])
    titulo = "".join(parte.get("plain_text", "") for parte in partes).strip()
    return titulo or "(sem título)"


def _nomes_data_sources(fontes: list[dict[str, Any]]) -> list[str]:
    """Extrai nomes das fontes de dados do modelo novo do Notion."""

    nomes = []
    for fonte in fontes:
        nome = str(fonte.get("name") or "").strip()
        if nome:
            nomes.append(nome)
    return nomes


def _tasklist_padrao() -> TaskList:
    """Resolve a ``TaskList`` a partir da configuração do servidor.

    Import tardio de propósito: evita acoplar a camada de casos de uso ao Django
    no momento do import — a configuração só é tocada quando nenhuma ``TaskList``
    é injetada (uso real), nunca nos testes que injetam a sua própria.
    """

    from felixo_notion_mcp.integrations.notion import criar_tasklist

    return criar_tasklist()


def listar_tarefas(
    status: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
    *,
    tasklist: TaskList | None = None,
) -> list[Tarefa]:
    """Lista as tarefas, opcionalmente filtrando por propriedades do Notion."""

    return (tasklist or _tasklist_padrao()).listar(status=status, duracao=duracao, areas=areas)


def normalizar_titulo(titulo: str) -> str:
    """Forma de comparar títulos: sem caixa, acento, espaço repetido nem tipo de traço."""

    com_hifen = re.sub("[\u2010-\u2015\u2212]", "-", sem_acentos(titulo)[0])
    return " ".join(com_hifen.casefold().split())


class LinhasExistentes:
    """Linhas que o database já tem, para não criar a mesma duas vezes.

    Sem chave, casa pelo título normalizado. Com chave, casa pela coluna ``Origem``; uma
    linha de mesmo título e ``Origem`` vazia também conta, porque pode ser a que uma
    criação interrompida deixou antes de gravar a chave.
    """

    def __init__(self) -> None:
        self._por_titulo: dict[str, str] = {}
        self._por_titulo_sem_chave: dict[str, str] = {}
        self._por_chave: dict[str, str] = {}

    def registrar(self, page_id: str, titulo: str, chave: str | None = None) -> None:
        """Acrescenta uma linha lida do database ou recém-criada."""

        normalizado = normalizar_titulo(titulo)
        self._por_titulo.setdefault(normalizado, page_id)
        if chave:
            self._por_chave.setdefault(chave, page_id)
        else:
            self._por_titulo_sem_chave.setdefault(normalizado, page_id)

    def localizar(self, titulo: str, chave: str | None = None) -> str | None:
        """ID da linha que já existe, ou ``None``."""

        normalizado = normalizar_titulo(titulo)
        if not chave:
            return self._por_titulo.get(normalizado)
        return self._por_chave.get(chave, self._por_titulo_sem_chave.get(normalizado))


def ler_linhas_existentes(
    database_id: str | None, *, cliente: NotionClient, com_chave: bool = False
) -> LinhasExistentes:
    """Lê o database inteiro uma vez e indexa as linhas por título e chave de origem.

    Raises:
        ValueError: ``com_chave`` num database sem a coluna de texto ``Origem``.
    """

    if com_chave:
        colunas = cliente.get_database(database_id).get("properties") or {}
        if (colunas.get(COLUNA_ORIGEM) or {}).get("type") != "rich_text":
            raise ValueError(
                f"A 'chave' é gravada na coluna de texto '{COLUNA_ORIGEM}', que este database "
                f"não tem. Crie com 'garantir-coluna {database_id} {COLUNA_ORIGEM} texto' ou "
                "tire a chave para comparar pelo título. Nada foi criado."
            )
    existentes = LinhasExistentes()
    for pagina in cliente.consultar_database(database_id, buscar_todos=True):
        propriedades = pagina.get("properties") or {}
        titulo = next((p for p in propriedades.values() if p.get("type") == "title"), None)
        origem = ler_rich_text(propriedades.get(COLUNA_ORIGEM)).strip()
        existentes.registrar(str(pagina["id"]), ler_title(titulo), origem)
    return existentes


def criar_tarefa(
    nome: str,
    status: str | None = None,
    prazo: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
    *,
    tasklist: TaskList | None = None,
) -> Tarefa:
    """Cria uma tarefa nova (todos os campos exceto ``nome`` são opcionais)."""

    return (tasklist or _tasklist_padrao()).criar(
        nome, status=status, prazo=prazo, duracao=duracao, areas=areas
    )


def editar_tarefa(
    task_id: str,
    *,
    nome: str | None = None,
    status: str | None = None,
    prazo: str | None = None,
    duracao: str | None = None,
    areas: list[str] | None = None,
    tasklist: TaskList | None = None,
) -> Tarefa:
    """Edita uma tarefa existente (um ou mais campos).

    Retrocompatível: ``editar_tarefa(id, status=...)`` faz o mesmo que o antigo
    ``mover_status``.
    """

    return (tasklist or _tasklist_padrao()).editar(
        task_id, nome=nome, status=status, prazo=prazo, duracao=duracao, areas=areas
    )


def listar_opcoes(
    *,
    tasklist: TaskList | None = None,
) -> dict[str, Any]:
    """Retorna os valores possíveis para seletores (status, duração, áreas)."""

    return (tasklist or _tasklist_padrao()).opcoes()


def obter_database_atual() -> dict[str, Any]:
    """Retorna o contexto da database de tarefas ativa no servidor."""

    from felixo_notion_mcp.core.config import carregar_config
    from felixo_notion_mcp.integrations.notion import criar_cliente

    cfg = carregar_config()
    if not cfg.notion_database_id:
        raise ValueError("NOTION_DATABASE_ID não configurado.")

    cliente = criar_cliente()
    database = cliente.get_database(cfg.notion_database_id)
    fontes = cliente.listar_data_sources(cfg.notion_database_id)
    return {
        "id": cfg.notion_database_id,
        "titulo": _titulo_database(database),
        "url": database.get("url", ""),
        "data_sources": _nomes_data_sources(fontes),
    }


def mover_status(
    task_id: str,
    status: str,
    *,
    tasklist: TaskList | None = None,
) -> Tarefa:
    """Move uma tarefa existente para outro ``status``."""

    return (tasklist or _tasklist_padrao()).atualizar_status(task_id, status)


def concluir_tarefa(
    task_id: str,
    status_concluido: str,
    *,
    tasklist: TaskList | None = None,
) -> Tarefa:
    """Conclui uma tarefa usando o status de "feito" do workspace.

    Helper de negócio para quem conhece o status de conclusão (IA/MCP); a borda
    HTTP conclui movendo o status pela rota ``PATCH`` comum.
    """

    return (tasklist or _tasklist_padrao()).concluir(task_id, status_concluido)
