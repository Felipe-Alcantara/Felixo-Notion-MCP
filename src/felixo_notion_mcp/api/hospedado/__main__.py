"""Sobe o servidor hospedado: ``python -m felixo_notion_mcp.api.hospedado``.

Aplica as migrações antes de atender. É um processo só, com uma réplica (veja ``limites.py``).
"""

from __future__ import annotations

import os

import uvicorn
from django.conf import settings
from django.core.management import call_command

from felixo_notion_mcp.api.hospedado.asgi import app
from felixo_notion_mcp.api.hospedado.registro_de_log import log


def main() -> None:
    call_command("migrate", interactive=False, verbosity=0)
    config = settings.HOSPEDADO
    log.info(
        "servidor_no_ar url=%s convidados=%s repasse=%s oauth_do_notion=%s",
        config.url,
        "desligado" if config.convidados is None else len(config.convidados),
        config.repasse,
        bool(config.notion_client_id),
    )
    uvicorn.run(
        app,
        host="0.0.0.0",  # noqa: S104 - quem expõe a porta é o contêiner
        port=int(os.environ.get("PORT", "8000")),
        log_config=None,
        access_log=False,
        server_header=False,
        # O IP de quem chamou vem de ``X-Real-IP``, conferido em ``portao.py``.
        proxy_headers=False,
        limit_concurrency=200,
        timeout_graceful_shutdown=30,
    )


if __name__ == "__main__":
    main()
