"""O Django do servidor hospedado: migração em dia e configuração de produção."""

from __future__ import annotations

from django.core.management import call_command


def test_migracao_acompanha_os_modelos():
    call_command("makemigrations", check=True, dry_run=True, verbosity=0)


def test_check_de_producao_sem_aviso():
    call_command("check", deploy=True, fail_level="WARNING")
