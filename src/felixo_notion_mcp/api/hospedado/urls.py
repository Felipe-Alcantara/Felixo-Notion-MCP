"""Rotas do Django no servidor hospedado."""

from __future__ import annotations

from django.urls import path

from felixo_notion_mcp.api.hospedado import views

urlpatterns = [
    path("", views.inicio),
    path("entrar", views.entrar),
    path("notion/retorno", views.retorno_do_notion),
    path("sair", views.sair),
    path("consentimento", views.consentimento),
    path("conexoes", views.conexoes),
    path("conexoes/chave", views.conectar_com_chave),
    path("conexoes/<uuid:conexao_id>/database", views.escolher_database),
    path("conexoes/<uuid:conexao_id>/desconectar", views.desconectar),
    path("autorizacoes/<uuid:autorizacao_id>/revogar", views.desautorizar),
    path("chaves", views.chaves),
    path("chaves/<uuid:chave_id>/revogar", views.revogar_chave),
    path("conta/apagar", views.apagar_conta),
    path("privacidade", views.privacidade),
    path("termos", views.termos),
    path("estilo.css", views.estilo),
]
