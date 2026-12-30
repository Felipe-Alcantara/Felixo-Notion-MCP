"""O que o servidor hospedado guarda. Conteúdo do Notion nunca entra aqui.

Token do Notion só existe cifrado (``Conexao.credencial``). Os tokens e chaves que este servidor
emite só existem como hash: nem quem lê o banco consegue usá-los.
"""

from __future__ import annotations

import uuid

from django.db import models


class Conta(models.Model):
    """Uma pessoa, identificada pelo usuário do Notion que autorizou."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    notion_user_id = models.CharField(max_length=64, unique=True)
    email = models.EmailField(blank=True)
    nome = models.CharField(max_length=200, blank=True)
    #: Muda ao sair: as sessões abertas com a versão antiga deixam de valer.
    versao_da_sessao = models.PositiveIntegerField(default=1)
    criada_em = models.DateTimeField(auto_now_add=True)


class Conexao(models.Model):
    """Um workspace do Notion que a pessoa ligou à conta."""

    class Tipo(models.TextChoices):
        OAUTH = "oauth"
        CHAVE = "chave"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conta = models.ForeignKey(Conta, on_delete=models.CASCADE, related_name="conexoes")
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    bot_id = models.CharField(max_length=64)
    workspace_nome = models.CharField(max_length=200, blank=True)
    credencial = models.TextField()
    database_tarefas = models.CharField(max_length=64, blank=True)
    #: Falso quando o Notion recusou a renovação: só a pessoa resolve, conectando de novo.
    valida = models.BooleanField(default=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["conta", "bot_id"], name="conexao_unica_por_conta")
        ]


class ChavePessoal(models.Model):
    """Chave para o cabeçalho ``Authorization``, presa a uma conexão."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    conexao = models.ForeignKey(Conexao, on_delete=models.CASCADE, related_name="chaves")
    nome = models.CharField(max_length=80)
    hash = models.CharField(max_length=64, unique=True)
    #: Os últimos caracteres, para a pessoa reconhecer qual é.
    final = models.CharField(max_length=4)
    criada_em = models.DateTimeField(auto_now_add=True)
    usada_em = models.DateTimeField(null=True)


class ClienteOAuth(models.Model):
    """Um cliente MCP que se registrou (RFC 7591). É público: não há segredo a guardar."""

    client_id = models.CharField(max_length=64, primary_key=True)
    nome = models.CharField(max_length=100, blank=True)
    redirects = models.JSONField()
    criado_em = models.DateTimeField(auto_now_add=True, db_index=True)


class Autorizacao(models.Model):
    """O consentimento de uma pessoa: este cliente usa esta conexão.

    Nasce com um código de uso único e dá origem aos tokens. Apagá-la revoga todos.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cliente = models.ForeignKey(ClienteOAuth, on_delete=models.CASCADE)
    conexao = models.ForeignKey(Conexao, on_delete=models.CASCADE, related_name="autorizacoes")
    codigo_hash = models.CharField(max_length=64, unique=True)
    codigo_expira_em = models.DateTimeField()
    codigo_usado = models.BooleanField(default=False)
    desafio = models.CharField(max_length=128)
    redirect_uri = models.TextField()
    redirect_informado = models.BooleanField()
    criada_em = models.DateTimeField(auto_now_add=True)


class TokenOAuth(models.Model):
    """Token emitido para um cliente MCP."""

    class Tipo(models.TextChoices):
        ACESSO = "acesso"
        RENOVACAO = "renovacao"

    hash = models.CharField(max_length=64, primary_key=True)
    autorizacao = models.ForeignKey(Autorizacao, on_delete=models.CASCADE, related_name="tokens")
    tipo = models.CharField(max_length=10, choices=Tipo.choices)
    expira_em = models.DateTimeField(db_index=True)
    #: Refresh já trocado. Fica até vencer, para que o segundo uso seja reconhecido.
    usado = models.BooleanField(default=False)
