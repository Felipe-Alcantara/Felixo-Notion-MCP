"""Camada de alto nível para trabalhar com um database de tarefas do Notion.

Traduz entre o JSON cru do Notion e um objeto :class:`Tarefa` simples — a forma
que um front ou um sistema de IA consome sem precisar conhecer o formato da API.
Fica acima de :class:`NotionClient`: lê, cria e atualiza tarefas, mapeando as
colunas comuns (Tarefa, Etapa, Prazo) de um database de tasklist.

Os nomes das colunas são configuráveis porque variam entre workspaces; os
padrões batem com um database de tarefas típico do Notion. Quando o database não
tem a coluna configurada, título, status e prazo são detectados pelo nome e pelo
tipo (:mod:`felixo_notion_mcp.domain.colunas_de_tarefa`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Any, TypeVar

from felixo_notion_mcp.core.exceptions import NotionAPIError, NotionHTTPError
from felixo_notion_mcp.domain import properties as p
from felixo_notion_mcp.domain.colunas_de_tarefa import (
    Propriedades,
    coluna_de_prazo,
    coluna_de_status,
    coluna_de_titulo,
)
from felixo_notion_mcp.domain.readers import completar_relacoes

if TYPE_CHECKING:
    from felixo_notion_mcp.integrations.notion_client import NotionClient

_T = TypeVar("_T")
_R = TypeVar("_R")

#: Status de um database em que a tarefa só tem um checkbox de concluída.
CONCLUIDA = "Concluída"
NAO_CONCLUIDA = "Não concluída"


@dataclass
class CamposTarefa:
    """Nomes das colunas do database de tarefas (configurável por workspace).

    Permite reaproveitar o módulo em databases que nomeiam as colunas de forma
    diferente, sem mudar a lógica.
    """

    nome: str = "Tarefa"
    status: str = "Etapa"
    prazo: str = "Prazo"
    duracao: str = "Esforço"
    areas: str = "Áreas da vida"


@dataclass
class Tarefa:
    """Uma tarefa lida de um database do Notion, em forma simples.

    Attributes:
        id: ID da página (a tarefa) no Notion.
        nome: Texto do título.
        status: Nome do status atual (ou ``None`` se não definido).
        prazo: Data do prazo em ISO (ou ``None``).
        duracao: Nome do status de duração/esforço (ou ``None``).
        areas: IDs das páginas relacionadas em "Áreas da vida".
        areas_nomes: Nomes das áreas, resolvidos pela ``TaskList`` (vazio até
            o enriquecimento; ``tarefa_de_pagina`` é pura).
        url: Link da tarefa no Notion.
        bruto: O JSON original, para quem precisar de campos não mapeados.
    """

    id: str
    nome: str
    status: str | None = None
    prazo: str | None = None
    duracao: str | None = None
    areas: list[str] = field(default_factory=list)
    areas_nomes: list[str] = field(default_factory=list)
    url: str | None = None
    bruto: dict[str, Any] = field(default_factory=dict, repr=False)


def _texto_title(prop: dict[str, Any]) -> str:
    partes = prop.get("title", [])
    return "".join(t.get("plain_text", t.get("text", {}).get("content", "")) for t in partes)


def _ler_nome_status(prop: dict[str, Any]) -> str | None:
    """Extrai o nome de uma propriedade do tipo ``status`` (ou similar com ``name``)."""
    valor = prop.get(prop.get("type", ""))
    if isinstance(valor, dict):
        return valor.get("name")
    if isinstance(valor, bool):
        return CONCLUIDA if valor else NAO_CONCLUIDA
    return None


def _extrair_opcoes_status(prop_schema: dict[str, Any]) -> list[str]:
    """Extrai os nomes das opções de uma propriedade ``status`` no schema do database."""
    if prop_schema.get("type") == "checkbox":
        return [NAO_CONCLUIDA, CONCLUIDA]
    status_obj = prop_schema.get("status") or prop_schema.get("select") or {}
    opcoes = status_obj.get("options", [])
    return [opt.get("name", "") for opt in opcoes if opt.get("name")]


def _texto_title_de_pagina(pagina: dict[str, Any]) -> str:
    """Extrai o texto do título da primeira propriedade ``title`` de uma página."""
    for prop in (pagina.get("properties") or {}).values():
        if prop.get("type") == "title":
            return _texto_title(prop)
    return ""


def campos_do_database(propriedades: Propriedades, campos: CamposTarefa) -> CamposTarefa:
    """Troca as colunas que o database não tem pelas detectadas nele.

    A coluna configurada que existe, com um tipo que serve, vence sempre. Duração e áreas não são
    detectadas. Serve tanto o schema do database quanto as propriedades de uma página.
    """

    def falta(coluna: str, *tipos: str) -> bool:
        return (propriedades.get(coluna) or {}).get("type") not in tipos

    detectados: dict[str, str | None] = {}
    if falta(campos.nome, "title"):
        detectados["nome"] = coluna_de_titulo(propriedades)
    if falta(campos.status, "status", "select", "checkbox"):
        detectados["status"] = coluna_de_status(propriedades, exceto=campos.duracao)
    if falta(campos.prazo, "date"):
        detectados["prazo"] = coluna_de_prazo(propriedades)
    return replace(campos, **{campo: nome for campo, nome in detectados.items() if nome})


def _valor_de_opcao(definicao: dict[str, Any], nome: str) -> dict[str, Any]:
    """Valor a gravar numa coluna de opção. Sem o schema lido, ela é do tipo ``status``."""

    tipo = definicao.get("type")
    if tipo == "checkbox":
        return p.checkbox(nome == CONCLUIDA)
    return p.select(nome) if tipo == "select" else p.status(nome)


def _filtro_de_opcao(coluna: str, definicao: dict[str, Any], nome: str) -> dict[str, Any]:
    """Filtro por uma coluna de opção, no formato do tipo dela."""

    tipo = definicao.get("type")
    if tipo == "checkbox":
        _exigir_opcao(coluna, definicao, nome)
        return {"property": coluna, "checkbox": {"equals": nome == CONCLUIDA}}
    return {"property": coluna, "select" if tipo == "select" else "status": {"equals": nome}}


def _exigir_opcao(coluna: str, definicao: dict[str, Any], nome: str) -> None:
    opcoes = _extrair_opcoes_status(definicao)
    if nome not in opcoes:
        raise ValueError(f"'{nome}' não é uma opção de '{coluna}'. Opções: {', '.join(opcoes)}.")


def _combinar_filtros(filtros: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Combina filtros do Notion mantendo o caso simples legível."""

    if not filtros:
        return None
    if len(filtros) == 1:
        return filtros[0]
    return {"and": filtros}


def tarefa_de_pagina(pagina: dict[str, Any], campos: CamposTarefa) -> Tarefa:
    """Converte o JSON cru de uma página do Notion em :class:`Tarefa`.

    Args:
        pagina: Item retornado por :meth:`NotionClient.consultar_database`.
        campos: Nomes das colunas a ler; as que a página não tem são detectadas.

    Returns:
        A tarefa normalizada.
    """

    props = pagina.get("properties", {})
    campos = campos_do_database(props, campos)

    nome = ""
    if campos.nome in props:
        nome = _texto_title(props[campos.nome])

    status = _ler_nome_status(props.get(campos.status, {}))
    duracao = _ler_nome_status(props.get(campos.duracao, {}))

    prazo = None
    prop_prazo = props.get(campos.prazo, {})
    if prop_prazo.get("type") == "date" and isinstance(prop_prazo.get("date"), dict):
        prazo = prop_prazo["date"].get("start")

    areas: list[str] = []
    prop_areas = props.get(campos.areas, {})
    if isinstance(prop_areas.get("relation"), list):
        areas = [r.get("id", "") for r in prop_areas["relation"]]

    return Tarefa(
        id=pagina.get("id", ""),
        nome=nome,
        status=status,
        prazo=prazo,
        duracao=duracao,
        areas=areas,
        url=pagina.get("url"),
        bruto=pagina,
    )


class TaskList:
    """Operações de tasklist sobre um database de tarefas do Notion.

    Args:
        client: Um :class:`NotionClient` já configurado.
        database_id: ID do database de tarefas.
        campos: Nomes das colunas (use o padrão ou ajuste ao seu database).
    """

    def __init__(
        self,
        client: NotionClient,
        database_id: str,
        campos: CamposTarefa | None = None,
    ) -> None:
        self._client = client
        self._database_id = database_id
        self._campos = campos or CamposTarefa()
        self._cache_areas: dict[str, str] = {}  # {area_id: nome}

    # -- Leitura ---------------------------------------------------------------

    def listar(
        self,
        status: str | None = None,
        duracao: str | None = None,
        areas: list[str] | None = None,
        buscar_todos: bool = True,
    ) -> list[Tarefa]:
        """Lista as tarefas, opcionalmente filtrando por propriedades.

        Enriquece cada tarefa com os nomes das áreas relacionadas
        (``areas_nomes``), resolvidos via cache em memória.

        Args:
            status: Quando informado, retorna só as tarefas nesse status.
            duracao: Quando informado, filtra pela coluna de duração/esforço.
            areas: IDs de áreas relacionadas; todas devem estar presentes.
            buscar_todos: Percorre toda a paginação (padrão).

        Returns:
            As tarefas normalizadas e enriquecidas.
        """

        def montar_filtro(campos: CamposTarefa, schema: dict[str, Any]) -> dict[str, Any] | None:
            filtros = [
                _filtro_de_opcao(coluna, schema.get(coluna) or {}, valor)
                for coluna, valor in ((campos.status, status), (campos.duracao, duracao))
                if valor is not None
            ]
            for area_id in areas or []:
                filtros.append({"property": campos.areas, "relation": {"contains": area_id}})
            return _combinar_filtros(filtros)

        paginas = self._com_as_colunas_do_database(
            montar_filtro,
            lambda filtro: self._client.consultar_database(
                self._database_id, buscar_todos=buscar_todos, filtro=filtro
            ),
        )
        tarefas = [self._tarefa(pg, self._campos) for pg in paginas]
        self._enriquecer_areas(tarefas)
        return tarefas

    def opcoes(self) -> dict[str, Any]:
        """Lê os valores possíveis para seletores (status, duração, áreas).

        Usa o schema do database para status/duração e consulta o database
        relacionado para áreas.

        Returns:
            ``{"status": [...], "duracao": [...], "areas": [{"id": ..., "nome": ...}]}``.
        """

        schema = self._client.get_database(self._database_id)
        props = schema.get("properties", {})

        campos = campos_do_database(props, self._campos)
        status_opcoes = _extrair_opcoes_status(props.get(campos.status, {}))
        duracao_opcoes = _extrair_opcoes_status(props.get(self._campos.duracao, {}))

        areas: list[dict[str, str]] = []
        areas_prop = props.get(self._campos.areas, {})
        areas_db_id = (areas_prop.get("relation") or {}).get("database_id")
        if areas_db_id:
            paginas = self._client.consultar_database(areas_db_id, buscar_todos=True)
            for pg in paginas:
                nome = _texto_title_de_pagina(pg)
                if nome:
                    areas.append({"id": pg["id"], "nome": nome})
                    self._cache_areas[pg["id"]] = nome

        return {"status": status_opcoes, "duracao": duracao_opcoes, "areas": areas}

    # -- Escrita ---------------------------------------------------------------

    def criar(
        self,
        nome: str,
        status: str | None = None,
        prazo: str | None = None,
        duracao: str | None = None,
        areas: list[str] | None = None,
    ) -> Tarefa:
        """Cria uma linha nova, preservando os atalhos do modelo de tarefas.

        A coluna de título é descoberta no schema real, e as de status e prazo,
        detectadas. Assim, o mesmo comando também cria linhas em databases
        genéricos (relatórios, livros, finanças…). Campo informado que não cabe
        no database é recusado **antes** de criar: gravar a linha sem ele e
        responder sucesso esconderia a perda.

        Args:
            nome: Título da tarefa.
            status: Etapa inicial (deve existir no database).
            prazo: Data do prazo (ISO, ex.: ``"2026-07-01"``).
            duracao: Nome da duração/esforço (deve existir no database).
            areas: IDs das páginas de "Áreas da vida" a relacionar.

        Returns:
            A tarefa criada.

        Raises:
            ValueError: O database não tem coluna de título, ou não tem onde gravar
                um dos campos (coluna que falta, opção que não existe).
        """

        propriedades, campos = self._montar_criacao(nome, status, prazo, duracao, areas)
        pagina = self._client.criar_pagina(self._database_id, propriedades)
        tarefa = self._tarefa(pagina, campos)
        self._enriquecer_areas([tarefa])
        return tarefa

    def conferir_criacao(
        self,
        nome: str,
        status: str | None = None,
        prazo: str | None = None,
        duracao: str | None = None,
        areas: list[str] | None = None,
    ) -> None:
        """Recusa o que :meth:`criar` recusaria, sem criar nada."""

        self._montar_criacao(nome, status, prazo, duracao, areas)

    def _montar_criacao(
        self,
        nome: str,
        status: str | None,
        prazo: str | None,
        duracao: str | None,
        areas: list[str] | None,
    ) -> tuple[dict[str, Any], CamposTarefa]:
        """As propriedades da linha nova e as colunas em que cada campo ficou."""

        schema = self._client.get_database(self._database_id).get("properties") or {}
        if coluna_de_titulo(schema) is None:
            raise ValueError(
                f"O database {self._database_id} não possui uma coluna de título."
            )
        campos = campos_do_database(schema, self._campos)
        propriedades: dict[str, Any] = {campos.nome: p.title(nome)}
        problemas: list[str] = []

        def gravar(
            campo: str, coluna: str, valor: Any, tipos: set[str], montar: Callable[..., Any]
        ) -> None:
            if valor is None or valor == []:  # nenhuma área, numa linha nova, é nada a gravar
                return
            definicao = schema.get(coluna) or {}
            if definicao.get("type") not in tipos:
                problemas.append(f"não há coluna para '{campo}' ({' ou '.join(sorted(tipos))})")
                return
            try:
                propriedades[coluna] = montar(coluna, definicao, valor)
            except ValueError as erro:
                problemas.append(str(erro).rstrip("."))

        def opcao(coluna: str, definicao: dict[str, Any], valor: str) -> dict[str, Any]:
            _exigir_opcao(coluna, definicao, valor)
            return _valor_de_opcao(definicao, valor)

        opcoes = {"status", "select"}
        gravar("status", campos.status, status, opcoes | {"checkbox"}, opcao)
        gravar("prazo", campos.prazo, prazo, {"date"}, lambda _c, _d, valor: p.date(valor))
        gravar("duracao", campos.duracao, duracao, opcoes, opcao)
        gravar("areas", campos.areas, areas, {"relation"}, lambda _c, _d, ids: p.relation(ids))
        if problemas:
            raise ValueError(
                f"Nada foi criado. Neste database: {'; '.join(problemas)}. Para outra coluna, "
                "informe-a pelo nome (na CLI, --set)."
            )
        return propriedades, campos

    def editar(
        self,
        task_id: str,
        *,
        nome: str | None = None,
        status: str | None = None,
        prazo: str | None = None,
        duracao: str | None = None,
        areas: list[str] | None = None,
    ) -> Tarefa:
        """Edita uma tarefa existente (um ou mais campos).

        Aceita qualquer subconjunto dos campos; ao menos um deve ser informado.
        Mover/concluir continua sendo mudar ``status``.

        Args:
            task_id: ID da página (a tarefa).
            nome: Novo título.
            status: Novo status.
            prazo: Nova data de prazo (ISO).
            duracao: Nova duração/esforço.
            areas: Novos IDs de áreas relacionadas.

        Returns:
            A tarefa atualizada.

        Raises:
            ValueError: Se nenhum campo for informado, ou se a opção não existir numa coluna
                ``select`` (o Notion a criaria) ou de checkbox.
        """

        if all(valor is None for valor in (nome, status, prazo, duracao, areas)):
            raise ValueError("Ao menos um campo deve ser informado para editar.")

        def montar_propriedades(campos: CamposTarefa, schema: dict[str, Any]) -> dict[str, Any]:
            propriedades: dict[str, Any] = {}
            if nome is not None:
                propriedades[campos.nome] = p.title(nome)
            if prazo is not None:
                propriedades[campos.prazo] = p.date(prazo)
            for coluna, valor in ((campos.status, status), (campos.duracao, duracao)):
                if valor is None:
                    continue
                definicao = schema.get(coluna) or {}
                if definicao.get("type") in {"select", "checkbox"}:
                    _exigir_opcao(coluna, definicao, valor)
                propriedades[coluna] = _valor_de_opcao(definicao, valor)
            if areas is not None:
                propriedades[campos.areas] = p.relation(areas)
            return propriedades

        pagina = self._com_as_colunas_do_database(
            montar_propriedades,
            lambda propriedades: self._client.atualizar_pagina(task_id, propriedades),
        )
        tarefa = self._tarefa(pagina, self._campos)
        self._enriquecer_areas([tarefa])
        return tarefa

    def atualizar_status(self, task_id: str, status: str) -> Tarefa:
        """Muda o status de uma tarefa existente.

        Atalho para ``editar(task_id, status=status)``.
        """

        return self.editar(task_id, status=status)

    def concluir(self, task_id: str, status_concluido: str) -> Tarefa:
        """Marca uma tarefa como concluída usando o status de conclusão do workspace."""

        return self.atualizar_status(task_id, status_concluido)

    # -- Internos --------------------------------------------------------------

    def _com_as_colunas_do_database(
        self, montar: Callable[[CamposTarefa, dict[str, Any]], _T], enviar: Callable[[_T], _R]
    ) -> _R:
        """Envia com as colunas configuradas e, se o Notion recusar, com as que o database tem.

        O schema só é lido depois da recusa: quem usa as colunas padrão não paga uma requisição
        a mais. Reenviar é seguro, porque um 400 não grava nada.
        """

        corpo = montar(self._campos, {})
        try:
            return enviar(corpo)
        except NotionHTTPError as erro:
            if erro.status_code != 400:
                raise
            try:
                schema = self._client.get_database(self._database_id).get("properties") or {}
            except NotionAPIError:
                raise erro from None
            corrigido = montar(campos_do_database(schema, self._campos), schema)
            if corrigido == corpo:
                raise
        return enviar(corrigido)

    def _tarefa(self, pagina: dict[str, Any], campos: CamposTarefa) -> Tarefa:
        """Normaliza a página com as áreas inteiras: o front regrava a lista que recebe."""

        return tarefa_de_pagina(
            completar_relacoes(self._client, pagina, {campos.areas}), campos
        )

    def _enriquecer_areas(self, tarefas: list[Tarefa]) -> None:
        """Preenche ``areas_nomes`` das tarefas usando o cache de áreas.

        IDs que não estão no cache são consultados no Notion em lote.
        """

        ids_desconhecidos: set[str] = set()
        for t in tarefas:
            for aid in t.areas:
                if aid and aid not in self._cache_areas:
                    ids_desconhecidos.add(aid)

        if ids_desconhecidos:
            self._popular_cache_areas(ids_desconhecidos)

        for t in tarefas:
            t.areas_nomes = [self._cache_areas.get(aid, "") for aid in t.areas]

    def _popular_cache_areas(self, ids: set[str]) -> None:
        """Consulta o database de áreas e popula o cache.

        Busca o database relacionado (via schema) e carrega todas as páginas
        de uma vez — mais eficiente do que consultar página a página.
        """

        schema = self._client.get_database(self._database_id)
        props = schema.get("properties", {})
        areas_prop = props.get(self._campos.areas, {})
        areas_db_id = (areas_prop.get("relation") or {}).get("database_id")
        if not areas_db_id:
            return
        paginas = self._client.consultar_database(areas_db_id, buscar_todos=True)
        for pg in paginas:
            pid = pg.get("id", "")
            nome = _texto_title_de_pagina(pg)
            if pid:
                self._cache_areas[pid] = nome
