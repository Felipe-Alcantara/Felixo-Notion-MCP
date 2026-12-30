"""Configuração do servidor hospedado, lida do ambiente uma vez, na subida.

O que falta ou está errado derruba a subida com o nome da variável, e nunca com o valor. As
variáveis estão descritas em ``.env.hospedado.example``.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from urllib.parse import urlsplit

from felixo_notion_mcp.core.config import SECRET_KEY_DEV
from felixo_notion_mcp.core.exceptions import NotionConfigurationError

#: Para onde os apps do Claude voltam. O loopback do Claude Code é aceito à parte.
REDIRECTS_PADRAO = (
    "https://claude.ai/api/mcp/auth_callback",
    "https://claude.com/api/mcp/auth_callback",
)
_LOCAIS = ("localhost", "127.0.0.1")

#: Credencial da máquina não tem uso aqui; se existir no ambiente, sai antes de qualquer pedido.
CREDENCIAIS_DA_MAQUINA = (
    "NOTION_TOKEN",
    "NOTION_DATABASE_ID",
    "NOTION_PROFILE",
    "OPENROUTER_API_KEY",
)


@dataclass(frozen=True)
class Config:
    """Tudo que o servidor precisa saber. ``repr`` não mostra segredo."""

    url: str
    secret_key: str = field(repr=False)
    chaves_de_cifragem: tuple[str, ...] = field(repr=False)
    database_url: str = field(repr=False)
    notion_client_id: str = ""
    notion_client_secret: str = field(default="", repr=False)
    #: E-mails que podem usar contas; ``None`` só quando a lista foi desligada de propósito.
    convidados: frozenset[str] | None = field(default=frozenset(), repr=False)
    repasse: bool = False
    redirects: tuple[str, ...] = REDIRECTS_PADRAO

    @property
    def host(self) -> str:
        return urlsplit(self.url).netloc

    @property
    def https(self) -> bool:
        return self.url.startswith("https://")

    @property
    def url_mcp(self) -> str:
        return f"{self.url}/mcp"

    @property
    def retorno_notion(self) -> str:
        """O redirect cadastrado na integração pública do Notion."""

        return f"{self.url}/notion/retorno"

    def aceita(self, email: str) -> bool:
        """Se este e-mail pode ter conta aqui. Sem e-mail, só com a lista desligada."""

        return self.convidados is None or email.strip().casefold() in self.convidados


def _obrigatoria(ambiente: Mapping[str, str], nome: str) -> str:
    valor = ambiente.get(nome, "").strip()
    if not valor:
        raise NotionConfigurationError(f"Defina {nome} para subir o servidor hospedado.")
    return valor


def _lista(texto: str) -> tuple[str, ...]:
    return tuple(item.strip() for item in texto.split(",") if item.strip())


def _desligada(ambiente: Mapping[str, str], nome: str) -> bool:
    """Só ``0``, ``false``, ``nao`` ou ``não`` desligam: erro de digitação mantém a proteção."""

    return ambiente.get(nome, "").strip().lower() in {"0", "false", "nao", "não"}


def _ligada(ambiente: Mapping[str, str], nome: str) -> bool:
    """Só ``1``, ``true`` ou ``sim`` ligam o que abre o servidor."""

    return ambiente.get(nome, "").strip().lower() in {"1", "true", "sim"}


def _previsivel(chave: str) -> bool:
    """A chave tem poucos caracteres diferentes ou é um pedaço repetido."""

    return len(set(chave)) < 12 or chave in (chave + chave)[1:-1]


def _url(ambiente: Mapping[str, str]) -> str:
    url = _obrigatoria(ambiente, "HOSPEDADO_URL").rstrip("/").lower()
    partes = urlsplit(url)
    if partes.scheme != "https" and partes.hostname not in _LOCAIS:
        raise NotionConfigurationError("HOSPEDADO_URL precisa começar com https://.")
    if not partes.hostname or partes.path or partes.query or partes.fragment or partes.username:
        raise NotionConfigurationError(
            "HOSPEDADO_URL é só o endereço, como https://mcp.exemplo.com."
        )
    return url


def carregar(ambiente: Mapping[str, str] | None = None) -> Config:
    """Lê e confere o ambiente.

    Raises:
        NotionConfigurationError: Variável ausente ou inválida.
    """

    from cryptography.fernet import Fernet

    env = os.environ if ambiente is None else ambiente
    secret_key = _obrigatoria(env, "DJANGO_SECRET_KEY")
    if (
        secret_key == SECRET_KEY_DEV
        or secret_key.startswith("django-insecure-")
        or len(secret_key) < 50
        or _previsivel(secret_key)
    ):
        raise NotionConfigurationError(
            "DJANGO_SECRET_KEY precisa ser aleatória, de 50 caracteres ou mais. Gere uma com o "
            "comando de .env.hospedado.example."
        )
    chaves = _lista(_obrigatoria(env, "HOSPEDADO_CHAVE_CIFRAGEM"))
    try:
        for chave in chaves:
            Fernet(chave)
    except ValueError:
        # Sem a causa: a mensagem dela pode trazer a chave.
        raise NotionConfigurationError(
            "HOSPEDADO_CHAVE_CIFRAGEM não é uma chave Fernet (veja .env.hospedado.example)."
        ) from None
    if any(map(_previsivel, chaves)):
        raise NotionConfigurationError("HOSPEDADO_CHAVE_CIFRAGEM precisa ser aleatória.")
    aberto = _desligada(env, "HOSPEDADO_SO_CONVIDADOS")
    convidados = frozenset(e.casefold() for e in _lista(env.get("HOSPEDADO_CONVIDADOS", "")))
    return Config(
        url=_url(env),
        secret_key=secret_key,
        chaves_de_cifragem=chaves,
        database_url=_obrigatoria(env, "DATABASE_URL"),
        notion_client_id=env.get("NOTION_OAUTH_CLIENT_ID", "").strip(),
        notion_client_secret=env.get("NOTION_OAUTH_CLIENT_SECRET", "").strip(),
        convidados=None if aberto else convidados,
        repasse=_ligada(env, "HOSPEDADO_REPASSE"),
        redirects=REDIRECTS_PADRAO + _lista(env.get("HOSPEDADO_REDIRECTS", "")),
    )


def esquecer_credenciais_da_maquina() -> None:
    """Tira do processo toda credencial que não é do servidor.

    O cliente do Notion, o do GitHub e o da OpenRouter caem no ambiente quando ninguém lhes dá
    credencial. Sem a variável, esse caminho termina em erro, e nunca na conta de outra pessoa.
    """

    for nome in list(os.environ):
        if nome in CREDENCIAIS_DA_MAQUINA or nome.startswith("GITHUB_TOKEN"):
            del os.environ[nome]
    # Nem o ``.env`` nem os perfis da máquina: o servidor não os lê.
    os.environ["NOTION_SEM_ENV_FILE"] = "1"
    os.environ["NOTION_SEM_PERFIL"] = "1"
