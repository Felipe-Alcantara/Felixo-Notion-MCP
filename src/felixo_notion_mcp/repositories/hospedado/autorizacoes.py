"""Clientes MCP, consentimentos e tokens.

Código e refresh token são de uso único. O segundo uso quer dizer que alguém copiou o primeiro, e
não há como saber quem: a autorização inteira é apagada, e a pessoa consente de novo.

Quem gasta ou apaga trava primeiro a linha da autorização e só depois mexe nos tokens. Com todos na
mesma ordem, dois pedidos ao mesmo tempo esperam um pelo outro em vez de se travarem.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from uuid import UUID

from django.db import transaction
from django.utils import timezone

from felixo_notion_mcp.repositories.hospedado import cifra, contas
from felixo_notion_mcp.repositories.hospedado.models import (
    Autorizacao,
    ClienteOAuth,
    Conexao,
    Conta,
    TokenOAuth,
)

CODIGO_VALE = timedelta(minutes=2)
ACESSO_VALE = timedelta(hours=1)
RENOVACAO_VALE = timedelta(days=60)


@dataclass(frozen=True)
class Par:
    """O texto dos tokens recém-emitidos, que o banco não guarda."""

    acesso: str
    renovacao: str


def _travadas(**filtro: object) -> list[Autorizacao]:
    """As autorizações do filtro, travadas até o fim da transação."""

    return list(Autorizacao.objects.select_for_update(of=("self",)).filter(**filtro))


@transaction.atomic
def _derrubar(**filtro: object) -> None:
    for autorizacao in _travadas(**filtro):
        autorizacao.delete()


def registrar_cliente(client_id: str, *, nome: str, redirects: list[str]) -> None:
    ClienteOAuth.objects.create(client_id=client_id, nome=nome, redirects=redirects)


def cliente(client_id: str) -> ClienteOAuth | None:
    return ClienteOAuth.objects.filter(pk=client_id).first()


def autorizar(
    conta: Conta,
    conexao_id: str | UUID,
    *,
    client_id: str,
    desafio: str,
    redirect_uri: str,
    redirect_informado: bool,
) -> str | None:
    """Grava o consentimento e devolve o código; ``None`` se a conexão não é da conta."""

    conexao = contas.conexao(conta.pk, conexao_id)
    if conexao is None:
        return None
    codigo = cifra.novo_segredo(cifra.PREFIXO_CODIGO)
    Autorizacao.objects.create(
        cliente_id=client_id,
        conexao=conexao,
        codigo_hash=cifra.resumo(codigo),
        codigo_expira_em=timezone.now() + CODIGO_VALE,
        desafio=desafio,
        redirect_uri=redirect_uri,
        redirect_informado=redirect_informado,
    )
    return codigo


def do_codigo(client_id: str, codigo: str) -> Autorizacao | None:
    """O consentimento deste código, se é deste cliente e ainda não foi usado."""

    achada = Autorizacao.objects.filter(
        codigo_hash=cifra.resumo(codigo), cliente_id=client_id
    ).first()
    if achada is not None and achada.codigo_usado:
        _derrubar(pk=achada.pk)
        return None
    return achada


@transaction.atomic
def trocar_codigo(codigo: str) -> Par | None:
    """Gasta o código e emite os tokens; ``None`` se venceu ou se outro pedido o gastou antes."""

    for autorizacao in _travadas(codigo_hash=cifra.resumo(codigo)):
        if autorizacao.codigo_usado:
            autorizacao.delete()
        elif autorizacao.codigo_expira_em > timezone.now():
            autorizacao.codigo_usado = True
            autorizacao.save(update_fields=["codigo_usado"])
            return _emitir(autorizacao.pk)
    return None


def da_renovacao(client_id: str, token: str) -> TokenOAuth | None:
    """O refresh token, se é deste cliente e ainda não foi trocado."""

    achado = (
        TokenOAuth.objects.filter(
            hash=cifra.resumo(token),
            tipo=TokenOAuth.Tipo.RENOVACAO,
            autorizacao__cliente_id=client_id,
        )
        .select_related("autorizacao")
        .first()
    )
    if achado is not None and achado.usado:
        _derrubar(pk=achado.autorizacao_id)
        return None
    return achado


@transaction.atomic
def renovar(token: str) -> Par | None:
    """Troca o refresh token por um par novo; ``None`` se venceu ou se já foi trocado."""

    resumo = cifra.resumo(token)
    for autorizacao in _travadas(tokens__hash=resumo, tokens__tipo=TokenOAuth.Tipo.RENOVACAO):
        # Lido depois da trava: quem esperou vê o que o outro pedido fez.
        achado = autorizacao.tokens.get(hash=resumo)
        if achado.usado:
            autorizacao.delete()
        elif achado.expira_em > timezone.now():
            achado.usado = True
            achado.save(update_fields=["usado"])
            return _emitir(autorizacao.pk)
    return None


def _emitir(autorizacao_id: UUID) -> Par:
    par = Par(
        cifra.novo_segredo(cifra.PREFIXO_ACESSO), cifra.novo_segredo(cifra.PREFIXO_RENOVACAO)
    )
    agora = timezone.now()
    TokenOAuth.objects.bulk_create(
        TokenOAuth(
            hash=cifra.resumo(texto),
            autorizacao_id=autorizacao_id,
            tipo=tipo,
            expira_em=agora + vale,
        )
        for texto, tipo, vale in (
            (par.acesso, TokenOAuth.Tipo.ACESSO, ACESSO_VALE),
            (par.renovacao, TokenOAuth.Tipo.RENOVACAO, RENOVACAO_VALE),
        )
    )
    return par


def do_acesso(token: str) -> TokenOAuth | None:
    """O token de acesso que ainda vale, com a conexão e a conta junto."""

    return (
        TokenOAuth.objects.filter(
            hash=cifra.resumo(token),
            tipo=TokenOAuth.Tipo.ACESSO,
            expira_em__gt=timezone.now(),
        )
        .select_related("autorizacao__conexao__conta")
        .first()
    )


def revogar(client_id: str, token: str) -> None:
    """Apaga a autorização deste token, com todos os outros dela, se é deste cliente."""

    _derrubar(tokens__hash=cifra.resumo(token), cliente_id=client_id)


def da_conexao(conexao: Conexao) -> list[Autorizacao]:
    """Os clientes que a pessoa autorizou nesta conexão e que ainda têm token."""

    return list(
        conexao.autorizacoes.filter(tokens__isnull=False)
        .select_related("cliente")
        .distinct()
        .order_by("criada_em")
    )


def desautorizar(conta: Conta, autorizacao_id: UUID) -> None:
    """Tira o acesso de um cliente MCP, se a autorização é desta conta."""

    Autorizacao.objects.filter(pk=autorizacao_id, conexao__conta=conta).delete()


def limpar_vencidos() -> None:
    """Apaga token vencido, consentimento sem token e cliente que nunca foi autorizado."""

    agora = timezone.now()
    TokenOAuth.objects.filter(expira_em__lt=agora).delete()
    Autorizacao.objects.filter(tokens__isnull=True, codigo_expira_em__lt=agora).delete()
    ClienteOAuth.objects.filter(
        autorizacao__isnull=True, criado_em__lt=agora - timedelta(days=1)
    ).delete()
