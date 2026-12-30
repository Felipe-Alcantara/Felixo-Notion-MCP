"""Contas, conexões e chaves pessoais.

Toda função que recebe um ID também recebe a conta, e a consulta filtra pelas duas: o ID de outra
pessoa se comporta como um que não existe.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from typing import Any
from uuid import UUID

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F, Q, QuerySet
from django.utils import timezone

from felixo_notion_mcp.repositories.hospedado import cifra
from felixo_notion_mcp.repositories.hospedado.models import ChavePessoal, Conexao, Conta

#: Quantas chaves e conexões uma conta pode ter.
MAXIMO_POR_CONTA = 20


class LimiteDaContaError(ValueError):
    """A conta chegou ao máximo de conexões ou de chaves."""


def entrar(notion_user_id: str, *, email: str, nome: str) -> Conta:
    """A conta desta pessoa, criada no primeiro acesso."""

    conta, _ = Conta.objects.update_or_create(
        notion_user_id=notion_user_id, defaults={"email": email[:254], "nome": nome[:200]}
    )
    return conta


def conta_da_sessao(conta_id: str, versao: int) -> Conta | None:
    """A conta da sessão, se ninguém saiu dela desde então."""

    return Conta.objects.filter(pk=conta_id, versao_da_sessao=versao).first()


def encerrar_sessoes(conta: Conta) -> None:
    Conta.objects.filter(pk=conta.pk).update(versao_da_sessao=F("versao_da_sessao") + 1)


def _uma(consulta: QuerySet, pk: str | UUID) -> Any:
    """O registro da consulta com este ID, ou ``None``; ID malformado também é ``None``."""

    try:
        return consulta.filter(pk=pk).first()
    except (ValidationError, ValueError):
        return None


def conexoes(conta: Conta) -> QuerySet[Conexao]:
    return conta.conexoes.order_by("criada_em")


def conexao(conta_id: str | UUID, conexao_id: str | UUID) -> Conexao | None:
    return _uma(Conexao.objects.filter(conta_id=conta_id), conexao_id)


@transaction.atomic
def salvar_conexao(
    conta: Conta, *, tipo: str, bot_id: str, workspace_nome: str, credencial: dict[str, Any]
) -> Conexao:
    """Liga um workspace à conta; ligar de novo o mesmo troca a credencial e o revalida."""

    Conta.objects.select_for_update().get(pk=conta.pk)
    nova = conta.conexoes.filter(bot_id=bot_id).first()
    if nova is None:
        if conta.conexoes.count() >= MAXIMO_POR_CONTA:
            raise LimiteDaContaError(f"Cada conta pode ter até {MAXIMO_POR_CONTA} conexões.")
        nova = Conexao(conta=conta, bot_id=bot_id)
    nova.tipo = tipo
    nova.workspace_nome = workspace_nome[:200]
    nova.credencial = cifra.cifrar(nova.pk, credencial)
    nova.valida = True
    nova.save()
    return nova


@contextmanager
def conexao_travada(conta_id: str | UUID, conexao_id: str | UUID) -> Iterator[Conexao | None]:
    """A conexão, com a linha travada até o fim do bloco: só um renova o token por vez."""

    with transaction.atomic():
        yield _uma(Conexao.objects.select_for_update().filter(conta_id=conta_id), conexao_id)


def escolher_database(conta: Conta, conexao_id: str | UUID, database_id: str) -> None:
    """Qual database as ferramentas de tarefas usam nesta conexão; vazio tira a escolha."""

    Conexao.objects.filter(pk=conexao_id, conta=conta).update(database_tarefas=database_id)


@transaction.atomic
def criar_chave(conta: Conta, conexao_id: str | UUID, nome: str) -> tuple[ChavePessoal, str] | None:
    """Uma chave nova e o texto dela, que só existe aqui; ``None`` se a conexão não é da conta."""

    alvo = conexao(conta.pk, conexao_id)
    if alvo is None:
        return None
    Conta.objects.select_for_update().get(pk=conta.pk)
    if chaves(conta).count() >= MAXIMO_POR_CONTA:
        raise LimiteDaContaError(f"Cada conta pode ter até {MAXIMO_POR_CONTA} chaves.")
    texto = cifra.novo_segredo(cifra.PREFIXO_CHAVE)
    chave = ChavePessoal.objects.create(
        conexao=alvo, nome=nome[:80] or "sem nome", hash=cifra.resumo(texto), final=texto[-4:]
    )
    return chave, texto


def chaves(conta: Conta) -> QuerySet[ChavePessoal]:
    return (
        ChavePessoal.objects.filter(conexao__conta=conta)
        .select_related("conexao")
        .order_by("criada_em")
    )


def revogar_chave(conta: Conta, chave_id: str | UUID) -> bool:
    achada = _uma(chaves(conta), chave_id)
    if achada is None:
        return False
    achada.delete()
    return True


def conexao_da_chave(texto: str) -> Conexao | None:
    """A conexão que esta chave pessoal abre, com a conta junto."""

    achada = (
        ChavePessoal.objects.filter(hash=cifra.resumo(texto))
        .select_related("conexao__conta")
        .first()
    )
    if achada is None:
        return None
    # Uma escrita por hora basta para a pessoa ver se a chave está em uso.
    agora = timezone.now()
    ChavePessoal.objects.filter(
        Q(usada_em__isnull=True) | Q(usada_em__lt=agora - timedelta(hours=1)), pk=achada.pk
    ).update(usada_em=agora)
    return achada.conexao
