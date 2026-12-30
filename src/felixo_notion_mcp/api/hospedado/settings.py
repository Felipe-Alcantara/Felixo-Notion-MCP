"""Settings do Django do servidor hospedado (as do app local são ``api/http/config``)."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import unquote, urlsplit

from felixo_notion_mcp.api.hospedado.config import carregar, esquecer_credenciais_da_maquina

esquecer_credenciais_da_maquina()
HOSPEDADO = carregar()

SECRET_KEY = HOSPEDADO.secret_key
CHAVES_DE_CIFRAGEM = HOSPEDADO.chaves_de_cifragem
DEBUG = False
ALLOWED_HOSTS = [HOSPEDADO.host.split(":")[0]]

INSTALLED_APPS = ["felixo_notion_mcp.repositories.hospedado"]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "felixo_notion_mcp.api.hospedado.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [Path(__file__).with_name("templates")],
        "OPTIONS": {"context_processors": ["django.template.context_processors.csrf"]},
    }
]


def _banco(url: str) -> dict[str, object]:
    """``postgresql://`` no ar; ``sqlite:///caminho`` em desenvolvimento e teste."""

    partes = urlsplit(url)
    if partes.scheme == "sqlite":
        return {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": unquote(partes.path[1:]),
            # A trava de linha não existe no SQLite: a transação já começa com a do banco.
            "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 20},
        }
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(partes.path[1:]),
        "USER": unquote(partes.username or ""),
        "PASSWORD": unquote(partes.password or ""),
        "HOST": partes.hostname or "",
        "PORT": str(partes.port or ""),
        "OPTIONS": {"connect_timeout": 5},
    }


# shortcut: uma conexão por uso, sem pool; com centenas de chamadas por segundo, use o do psycopg.
DATABASES = {"default": _banco(HOSPEDADO.database_url)}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "pt-br"
TIME_ZONE = "America/Sao_Paulo"
USE_TZ = True

# Sessão no cookie assinado: no banco, quem o lesse entraria na conta das pessoas.
SESSION_ENGINE = "django.contrib.sessions.backends.signed_cookies"
SESSION_COOKIE_AGE = 7 * 24 * 3600
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"  # "Strict" perderia a sessão na volta do Notion.
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = HOSPEDADO.https
if HOSPEDADO.https:
    # O navegador só aceita ``__Host-`` deste host, com HTTPS: um subdomínio não o sobrescreve.
    SESSION_COOKIE_NAME = "__Host-sessao"
    CSRF_COOKIE_NAME = "__Host-csrf"
    SECURE_HSTS_SECONDS = 365 * 24 * 3600
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
CSRF_TRUSTED_ORIGINS = [HOSPEDADO.url]
X_FRAME_OPTIONS = "DENY"
DATA_UPLOAD_MAX_MEMORY_SIZE = 64 * 1024
# W005 e W021: HSTS só deste host, porque os outros subdomínios não são deste projeto.
# W008: quem manda o HTTP para o HTTPS é a borda do Railway, antes de chegar aqui.
SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W008", "security.W021"]

# O log é configurado em ``registro_de_log.py``.
LOGGING_CONFIG = None
