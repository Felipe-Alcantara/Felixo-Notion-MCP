"""As telas do servidor hospedado: entrar, consentir, conexões, chaves e apagar a conta.

Toda tela com dados lê a conta da sessão e passa essa conta ao repositório. O que muda estado é
``POST`` com a proteção de CSRF do Django.
"""

from __future__ import annotations

import secrets
import time
from collections.abc import Callable
from functools import wraps
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
from uuid import UUID

from django.conf import settings
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from felixo_notion_mcp import NotionAPIError
from felixo_notion_mcp.api.hospedado import credenciais
from felixo_notion_mcp.api.hospedado.oauth import Pedido, aprovar
from felixo_notion_mcp.api.hospedado.registro_de_log import log
from felixo_notion_mcp.core.utils import normalizar_id
from felixo_notion_mcp.repositories.hospedado import autorizacoes, contas
from felixo_notion_mcp.repositories.hospedado.models import Conta

_ENTRADA_VALE_S = 600
_ESTILO = Path(__file__).with_name("estilo.css").read_bytes()

Tela = Callable[..., HttpResponse]


# -- Sessão ------------------------------------------------------------------------------


def _conta(request: HttpRequest) -> Conta | None:
    """A conta desta sessão, se ainda vale e se a pessoa continua na lista de convidados."""

    sessao = request.session
    if "conta" not in sessao:
        return None
    conta = contas.conta_da_sessao(sessao["conta"], sessao["versao"])
    return conta if conta and settings.HOSPEDADO.aceita(conta.email) else None


def exige_conta(tela: Tela) -> Tela:
    """Só para quem entrou. A tela recebe a conta, e é dela que sai todo acesso ao banco."""

    @wraps(tela)
    def conferida(request: HttpRequest, **kwargs: Any) -> HttpResponse:
        conta = _conta(request)
        if conta is None:
            destino = request.get_full_path() if request.method == "GET" else "/conexoes"
            return HttpResponseRedirect(f"/?{urlencode({'proximo': destino})}")
        return tela(request, conta, **kwargs)

    return conferida


def _destino_seguro(destino: str) -> str:
    """O caminho pedido, se é deste site; senão, a tela de conexões."""

    if destino.startswith("/") and url_has_allowed_host_and_scheme(destino, allowed_hosts=None):
        return destino
    return "/conexoes"


def _aviso(request: HttpRequest, titulo: str, texto: str, status: int = 400) -> HttpResponse:
    return render(request, "aviso.html", {"titulo": titulo, "texto": texto}, status=status)


# -- Entrar e sair -----------------------------------------------------------------------


@require_GET
def inicio(request: HttpRequest) -> HttpResponse:
    contexto = {
        "conta": _conta(request),
        "proximo": _destino_seguro(request.GET.get("proximo", "")),
        "url_mcp": settings.HOSPEDADO.url_mcp,
        "repasse": settings.HOSPEDADO.repasse,
        "so_convidados": settings.HOSPEDADO.convidados is not None,
    }
    return render(request, "inicio.html", contexto)


@require_POST
def entrar(request: HttpRequest) -> HttpResponse:
    """Manda a pessoa ao Notion, com um ``state`` que só esta sessão conhece."""

    config = settings.HOSPEDADO
    if not (config.notion_client_id and config.notion_client_secret):
        return _aviso(
            request,
            "Entrada indisponível",
            "A integração com o Notion ainda não foi configurada neste servidor.",
            status=503,
        )
    state = secrets.token_urlsafe(32)
    request.session["entrada"] = {
        "state": state,
        "proximo": _destino_seguro(request.POST.get("proximo", "")),
        "ate": time.time() + _ENTRADA_VALE_S,
    }
    app = credenciais.app_do_notion(config)
    return HttpResponseRedirect(app.url_de_autorizacao(config.retorno_notion, state))


@require_GET
def retorno_do_notion(request: HttpRequest) -> HttpResponse:
    """A volta do Notion. Sem o ``state`` desta sessão, a autorização pode ser de outra pessoa."""

    entrada = request.session.pop("entrada", None)
    recebido = request.GET.get("state", "")
    if (
        entrada is None
        or entrada["ate"] < time.time()
        or not secrets.compare_digest(entrada["state"].encode(), recebido.encode())
    ):
        return _aviso(request, "Entrada vencida", "Volte ao início e entre de novo.")
    if "code" not in request.GET:
        return _aviso(request, "Entrada cancelada", "Você não autorizou o acesso no Notion.")
    try:
        conta, _ = credenciais.entrar_com_notion(settings.HOSPEDADO, request.GET["code"])
    except credenciais.NaoConvidadoError as erro:
        log.info("entrada_recusada sem_email=%s", erro.sem_email)
        texto = (
            "O Notion não informou o seu e-mail a este servidor, e por isso não dá para conferir "
            "o convite."
            if erro.sem_email
            else "Este servidor só aceita convidados por enquanto, e o e-mail da sua conta do "
            "Notion não está na lista."
        )
        return _aviso(request, "Acesso por convite", f"{texto} Nada foi guardado.", status=403)
    except contas.LimiteDaContaError as erro:
        return _aviso(request, "Limite de conexões", str(erro))
    except NotionAPIError:
        return _aviso(
            request, "O Notion não confirmou", "Volte ao início e tente de novo.", status=502
        )
    request.session["conta"] = str(conta.pk)
    request.session["versao"] = conta.versao_da_sessao
    log.info("entrada conta=%s", conta.pk)
    return HttpResponseRedirect(entrada["proximo"])


@require_POST
@exige_conta
def sair(request: HttpRequest, conta: Conta) -> HttpResponse:
    """Encerra esta sessão e as abertas em outros aparelhos."""

    contas.encerrar_sessoes(conta)
    request.session.flush()
    return HttpResponseRedirect("/")


# -- Consentimento -----------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
def consentimento(request: HttpRequest) -> HttpResponse:
    """A pessoa decide se este cliente MCP usa uma conexão dela. Nunca é pulada."""

    assinado = request.GET.get("pedido", "")
    pedido = Pedido.ler(assinado)
    cliente = autorizacoes.cliente(pedido.client_id) if pedido else None
    if pedido is None or cliente is None:
        return _aviso(
            request, "Pedido vencido", "Volte ao aplicativo, como o Claude, e conecte de novo."
        )
    conta = _conta(request)
    if request.method == "POST" and conta:
        if request.POST.get("decisao") != "autorizar":
            return _voltar_ao_cliente(pedido.responder(settings.HOSPEDADO, error="access_denied"))
        destino = aprovar(settings.HOSPEDADO, pedido, conta, request.POST.get("conexao", ""))
        if destino:
            return _voltar_ao_cliente(destino)
    contexto = {
        "conta": conta,
        "conexoes": contas.conexoes(conta).filter(valida=True) if conta else [],
        "cliente": cliente.nome or "Um aplicativo sem nome",
        "destino": pedido.destino,
        "local": pedido.local,
        "proximo": request.get_full_path(),
        "faltou_escolher": request.method == "POST" and conta is not None,
    }
    return render(request, "consentimento.html", contexto)


def _voltar_ao_cliente(url: str) -> HttpResponse:
    """303, para que o navegador não reenvie o formulário ao cliente.

    ``HttpResponseRedirect`` recusaria o esquema próprio de um aplicativo (``cursor://``). A URL já
    passou pela lista de destinos.
    """

    return HttpResponse(status=303, headers={"Location": url})


# -- Conexões ----------------------------------------------------------------------------


def _tela_de_conexoes(request: HttpRequest, conta: Conta, erro: str = "") -> HttpResponse:
    lista = [(c, autorizacoes.da_conexao(c)) for c in contas.conexoes(conta)]
    contexto = {
        "conta": conta,
        "conexoes": lista,
        "erro": erro,
        "url_mcp": settings.HOSPEDADO.url_mcp,
    }
    return render(request, "conexoes.html", contexto, status=400 if erro else 200)


@require_GET
@exige_conta
def conexoes(request: HttpRequest, conta: Conta) -> HttpResponse:
    return _tela_de_conexoes(request, conta)


@require_POST
@exige_conta
def conectar_com_chave(request: HttpRequest, conta: Conta) -> HttpResponse:
    try:
        credenciais.conectar_com_chave(conta, request.POST.get("chave", ""))
    except ValueError as erro:
        return _tela_de_conexoes(request, conta, str(erro))
    except NotionAPIError:
        return _tela_de_conexoes(request, conta, "O Notion não respondeu. Tente de novo.")
    return HttpResponseRedirect("/conexoes")


@require_POST
@exige_conta
def escolher_database(request: HttpRequest, conta: Conta, conexao_id: UUID) -> HttpResponse:
    link = request.POST.get("database", "").strip()
    try:
        contas.escolher_database(conta, conexao_id, normalizar_id(link) if link else "")
    except ValueError:
        return _tela_de_conexoes(request, conta, "Não há um ID de database nesse link.")
    return HttpResponseRedirect("/conexoes")


@require_POST
@exige_conta
def desconectar(request: HttpRequest, conta: Conta, conexao_id: UUID) -> HttpResponse:
    credenciais.desconectar(settings.HOSPEDADO, conta, conexao_id)
    return HttpResponseRedirect("/conexoes")


@require_POST
@exige_conta
def desautorizar(request: HttpRequest, conta: Conta, autorizacao_id: UUID) -> HttpResponse:
    autorizacoes.desautorizar(conta, autorizacao_id)
    return HttpResponseRedirect("/conexoes")


# -- Chaves ------------------------------------------------------------------------------


@require_http_methods(["GET", "POST"])
@exige_conta
def chaves(request: HttpRequest, conta: Conta) -> HttpResponse:
    """Lista e cria. O texto da chave nova só existe nesta resposta."""

    nova, erro = "", ""
    if request.method == "POST":
        try:
            criada = contas.criar_chave(
                conta, request.POST.get("conexao", ""), request.POST.get("nome", "").strip()
            )
        except contas.LimiteDaContaError as limite:
            criada, erro = None, str(limite)
        nova = criada[1] if criada else ""
        erro = erro or ("" if criada else "Escolha uma das suas conexões.")
    contexto = {
        "conta": conta,
        "chaves": contas.chaves(conta),
        "conexoes": contas.conexoes(conta),
        "nova": nova,
        "erro": erro,
        "url_mcp": settings.HOSPEDADO.url_mcp,
    }
    return render(request, "chaves.html", contexto, status=400 if erro else 200)


@require_POST
@exige_conta
def revogar_chave(request: HttpRequest, conta: Conta, chave_id: UUID) -> HttpResponse:
    contas.revogar_chave(conta, chave_id)
    return HttpResponseRedirect("/chaves")


# -- Conta e textos ----------------------------------------------------------------------


@require_POST
@exige_conta
def apagar_conta(request: HttpRequest, conta: Conta) -> HttpResponse:
    if request.POST.get("confirmo") != "sim":
        return _tela_de_conexoes(request, conta, "Marque a caixa para apagar a conta.")
    log.info("conta_apagada conta=%s", conta.pk)
    credenciais.apagar_conta(settings.HOSPEDADO, conta)
    request.session.flush()
    return _aviso(request, "Conta apagada", "Nada seu ficou neste servidor.", status=200)


@require_GET
def privacidade(request: HttpRequest) -> HttpResponse:
    return render(request, "privacidade.html", {"repasse": settings.HOSPEDADO.repasse})


@require_GET
def termos(request: HttpRequest) -> HttpResponse:
    return render(request, "termos.html", {"repasse": settings.HOSPEDADO.repasse})


@require_GET
def estilo(_request: HttpRequest) -> HttpResponse:
    resposta = HttpResponse(_ESTILO, content_type="text/css; charset=utf-8")
    resposta["Cache-Control"] = "public, max-age=3600"
    return resposta
