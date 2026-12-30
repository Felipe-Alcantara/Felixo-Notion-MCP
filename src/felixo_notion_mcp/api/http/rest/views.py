"""Views da borda HTTP — finas: cada rota lê a requisição e chama uma operação do registro.

As operações, com os argumentos que aceitam e os campos que devolvem, estão em
``api.operations``. Aqui ficam só o nome das rotas, a leitura do JSON, a credencial da máquina
e o envelope de erro. O contrato das rotas segue ``docs/CONTRATOS.md``:

    GET   /api/tarefas[?status=<nome>&duracao=<nome>&area=<id>] lista (filtros opcionais)
    POST  /api/tarefas                    cria  {nome, status?, prazo?, duracao?, areas?}  -> 201
    PATCH /api/tarefas/<id>               edita {nome?, status?, prazo?, duracao?, areas?} -> 200
    GET   /api/opcoes                     valores para seletores                          -> 200
    GET   /api/database-atual             contexto da database ativa                      -> 200

Saída em JSON. Erros mapeados: 400 (entrada inválida), 404 (tarefa inexistente),
502 (falha na API do Notion), 500 (servidor sem token/database configurado).
"""

from __future__ import annotations

import inspect
import json
import os
from collections.abc import Callable
from typing import Any

from django.core.exceptions import ImproperlyConfigured as DjangoImproperlyConfigured
from django.http import HttpRequest, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from felixo_notion_mcp import NotionAPIError, NotionConfigurationError, NotionHTTPError
from felixo_notion_mcp.api.operations import Contexto
from felixo_notion_mcp.api.operations import databases as op_databases
from felixo_notion_mcp.api.operations import github as op_github
from felixo_notion_mcp.api.operations import tarefas as op_tarefas
from felixo_notion_mcp.core.config import carregar_config
from felixo_notion_mcp.integrations import notion
from felixo_notion_mcp.integrations.notion import ImproperlyConfigured


def health(_request: HttpRequest) -> JsonResponse:
    """Sinaliza que o servidor está de pé. Não toca no Notion."""

    return JsonResponse({"status": "ok", "service": "automacoes-notion"})


def _contexto() -> Contexto:
    """Quem chama o REST local é a própria máquina: a credencial vem do ambiente."""

    return Contexto(
        criar_cliente=notion.criar_cliente,
        criar_tasklist=notion.criar_tasklist,
        database_id=carregar_config().notion_database_id,
    )


def _erro(codigo: str, mensagem: str, status: int) -> JsonResponse:
    """Monta o envelope de erro padrão (``docs/CONTRATOS.md`` §3)."""

    return JsonResponse({"erro": {"codigo": codigo, "mensagem": mensagem}}, status=status)


def _corpo_json(request: HttpRequest) -> dict[str, Any]:
    """Lê o corpo da requisição como objeto JSON (``ValueError`` se inválido).

    Exige ``Content-Type: application/json``. As rotas são ``csrf_exempt`` porque não há cookie
    de sessão para o CSRF do Django proteger; a defesa é esta: uma página de outro site só
    dispara sem preflight um POST "simples" (texto, formulário ou sem corpo), e o servidor não
    responde ao preflight que o JSON exige.
    """

    if request.content_type != "application/json":
        raise ValueError("o Content-Type deve ser application/json")
    dados = json.loads(request.body.decode("utf-8") or "{}")
    if not isinstance(dados, dict):
        raise ValueError("o corpo deve ser um objeto JSON")
    return dados


def _lista_de_strings(valor: Any, campo: str) -> list[str] | None:
    """Valida listas opcionais de IDs recebidas pelo JSON público."""

    if valor is None:
        return None
    if not isinstance(valor, list) or not all(isinstance(item, str) for item in valor):
        raise ValueError(f"'{campo}' deve ser uma lista de strings")
    return valor


def _lista_csv_ou_lista(valor: Any, campo: str) -> list[str] | None:
    """Aceita lista de strings ou CSV em uma string."""

    if valor is None:
        return None
    if isinstance(valor, str):
        itens = [item.strip() for item in valor.split(",") if item.strip()]
        return itens or None
    return _lista_de_strings(valor, campo)


def _texto_opcional(valor: Any, campo: str) -> str | None:
    """Normaliza um texto opcional do JSON; vazio vira ``None``."""

    if valor is None:
        return None
    if not isinstance(valor, str):
        raise ValueError(f"'{campo}' deve ser uma string")
    return valor.strip() or None


def _booleano(valor: Any, campo: str) -> bool:
    """Valida um booleano do JSON público; ``null`` conta como falso."""

    if valor is None:
        return False
    if not isinstance(valor, bool):
        raise ValueError(f"'{campo}' deve ser booleano")
    return valor


#: Tipo que a operação declara -> como ler o valor do JSON.
_LEITORES: dict[Any, Callable[[Any, str], Any]] = {
    str: _texto_opcional,
    str | None: _texto_opcional,
    list[str] | None: _lista_de_strings,
    bool: _booleano,
}


#: Opções de ``criar`` que a rota ignora: ela só cria no database de tarefas.
_SO_FORA_DO_REST = ("database_id", "propriedades", "conteudo", "pular_existente")


def _argumentos(
    operacao: Callable[..., Any], dados: dict[str, Any], *, menos: tuple[str, ...] = ()
) -> dict[str, Any]:
    """Lê do corpo os argumentos que a ``operacao`` declara e ignora qualquer outro campo.

    ``menos`` são os que a própria rota informa. Só voltam os campos presentes no corpo.
    """

    parametros = list(inspect.signature(operacao, eval_str=True).parameters.values())[1:]
    argumentos: dict[str, Any] = {}
    for parametro in parametros:
        campo = parametro.name
        if campo in menos:
            continue
        if campo in dados:
            argumentos[campo] = _LEITORES[parametro.annotation](dados[campo], campo)
        if parametro.default is parametro.empty and not argumentos.get(campo):
            raise ValueError(f"'{campo}' é obrigatório")
    return argumentos


def _lista_query(request: HttpRequest, campo: str) -> list[str] | None:
    """Lê parâmetros repetidos ou CSV da query string."""

    valores: list[str] = []
    for bruto in request.GET.getlist(campo):
        valores.extend(item.strip() for item in bruto.split(",") if item.strip())
    return valores or None


def _responder(acao: Callable[[], JsonResponse]) -> JsonResponse:
    """Executa um caso de uso e mapeia exceções para o envelope de erro do contrato.

    Mensagens são genéricas de propósito: nunca vazam token, ID interno ou caminho
    local (guarda-corpo de ``docs/CONTRATOS.md`` §3).
    """

    try:
        return acao()
    except (json.JSONDecodeError, ValueError) as exc:
        return _erro("validacao", f"Requisição inválida: {exc}", 400)
    except NotionHTTPError as exc:
        if exc.status_code == 404:
            return _erro("nao_encontrado", "Tarefa não encontrada.", 404)
        return _erro("erro_upstream", "Falha ao falar com o Notion.", 502)
    except NotionAPIError:
        return _erro("erro_upstream", "Falha ao falar com o Notion.", 502)
    # Duas classes de "configuração ausente": a do Django (settings, testes) e a da
    # biblioteca (`integrations.notion`, que não depende do Django). A fábrica do cliente
    # levanta a da biblioteca; as duas viram o mesmo 500 que o front já sabe mostrar.
    except (NotionConfigurationError, ImproperlyConfigured, DjangoImproperlyConfigured):
        return _erro(
            "erro_interno",
            "Notion ainda não configurado. Execute “Iniciar tudo” novamente.",
            500,
        )
    except Exception:  # noqa: BLE001 - contrato: qualquer outra falha vira 500 erro_interno
        return _erro("erro_interno", "Erro interno inesperado.", 500)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def tarefas(request: HttpRequest) -> JsonResponse:
    """Lista (``GET``) ou cria (``POST``) tarefas."""

    if request.method == "GET":

        def _listar() -> JsonResponse:
            itens = op_tarefas.listar(
                _contexto(),
                status=request.GET.get("status") or None,
                duracao=request.GET.get("duracao") or None,
                areas=_lista_query(request, "area"),
            )
            return JsonResponse({"tarefas": itens})

        return _responder(_listar)

    def _criar() -> JsonResponse:
        argumentos = _argumentos(
            op_tarefas.criar, _corpo_json(request), menos=_SO_FORA_DO_REST
        )
        return JsonResponse(op_tarefas.criar(_contexto(), **argumentos), status=201)

    return _responder(_criar)


@csrf_exempt
@require_http_methods(["PATCH"])
def tarefa_detalhe(request: HttpRequest, task_id: str) -> JsonResponse:
    """Edita uma tarefa existente (``PATCH`` amplo, retrocompatível com status)."""

    def _editar() -> JsonResponse:
        argumentos = _argumentos(op_tarefas.editar, _corpo_json(request), menos=("task_id",))
        if not argumentos:
            raise ValueError("ao menos um campo deve ser informado")
        return JsonResponse(op_tarefas.editar(_contexto(), task_id, **argumentos))

    return _responder(_editar)


@require_http_methods(["GET"])
def opcoes(_request: HttpRequest) -> JsonResponse:
    """Devolve opções de status, duração e áreas para seletores."""

    return _responder(lambda: JsonResponse(op_tarefas.opcoes(_contexto())))


@require_http_methods(["GET"])
def database_atual(_request: HttpRequest) -> JsonResponse:
    """Devolve a database de tarefas ativa, com título e URL do Notion."""

    return _responder(lambda: JsonResponse(op_tarefas.database_atual(_contexto())))


@require_http_methods(["GET"])
def databases(request: HttpRequest) -> JsonResponse:
    """Lista os databases visíveis à integração (modo exploração, read-only)."""

    def _listar() -> JsonResponse:
        itens = op_databases.databases(_contexto(), request.GET.get("query") or None)
        em_ordem = sorted(itens, key=lambda d: d["titulo"].lower())
        return JsonResponse({"databases": [{**d, "url": d["url"] or ""} for d in em_ordem]})

    return _responder(_listar)


@require_http_methods(["GET"])
def database_detalhe(_request: HttpRequest, database_id: str) -> JsonResponse:
    """Descreve um database genérico: colunas + linhas como texto (read-only)."""

    def _descrever() -> JsonResponse:
        if not database_id.strip():
            raise ValueError("database_id é obrigatório")
        return JsonResponse(op_databases.explorar(_contexto(), database_id))

    return _responder(_descrever)


@csrf_exempt
@require_http_methods(["POST"])
def atualizar_github(request: HttpRequest) -> JsonResponse:
    """Re-sincroniza o inventário GitHub com as mesmas flags do CLI."""

    def _atualizar() -> JsonResponse:
        dados = _corpo_json(request)
        contas = _lista_csv_ou_lista(dados.get("contas"), "contas")
        if not contas:
            contas = _lista_csv_ou_lista(os.environ.get("GITHUB_CONTAS", ""), "contas")
        if not contas:
            raise ValueError("'contas' é obrigatório")

        contexto = _contexto()
        database_id = _texto_opcional(dados.get("database"), "database") or contexto.database_id
        if not database_id:
            raise ValueError("'database' é obrigatório")

        flags = _argumentos(op_github.atualizar_github, dados, menos=("contas", "database_id"))
        return JsonResponse(op_github.atualizar_github(contexto, contas, database_id, **flags))

    return _responder(_atualizar)
