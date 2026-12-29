"""De onde o pacote ``felixo_notion_mcp`` está sendo carregado.

É a pergunta que o antigo ``check-dev.py`` fazia: "o código que roda é o que eu edito?".
Com o código em três pacotes, uma cópia antiga em ``site-packages`` podia mascarar as
edições locais sem nenhum aviso. No pacote único a pergunta ficou mais simples: o Python
está lendo o checkout (``src/`` com ``pyproject.toml`` dois níveis acima) ou uma instalação?

O ``doctor`` e o Status do menu usam esta mesma resposta. Só biblioteca padrão: o menu a
consulta antes de qualquer dependência estar instalada.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from felixo_notion_mcp.core.instalacao import raiz_e_checkout

PACOTE = "felixo_notion_mcp"

#: Teto de cada chamada ao git: sem rede, o diagnóstico segue com o que o clone já sabe.
TIMEOUT_GIT_SEGUNDOS = 10


@dataclass(frozen=True)
class OrigemDoPacote:
    """Onde o pacote está e que tipo de instalação isso indica."""

    pasta: Path
    checkout_editavel: bool
    binario_nativo: bool

    def descricao(self) -> str:
        """Texto curto para o ``doctor`` e o Status: a pasta e, se houver, o tipo."""

        if self.binario_nativo:
            return f"{self.pasta} · binário nativo"
        if self.checkout_editavel:
            return f"{self.pasta} · checkout editável"
        return str(self.pasta)


def origem_do_pacote() -> OrigemDoPacote | None:
    """Localiza o pacote sem importá-lo; ``None`` quando o Python não o enxerga."""

    try:
        spec = importlib.util.find_spec(PACOTE)
    except (ImportError, ValueError):
        return None
    if spec is None or not spec.origin:
        return None

    pasta = Path(spec.origin).resolve().parent
    # No binário congelado o pacote vive numa pasta temporária de extração; um
    # ``pyproject.toml`` solto ao lado dela não faz daquilo um checkout.
    binario = bool(getattr(sys, "frozen", False))
    return OrigemDoPacote(
        pasta=pasta,
        # ``<checkout>/src/felixo_notion_mcp``: a raiz fica dois níveis acima, se houver.
        checkout_editavel=(
            not binario and len(pasta.parents) > 1 and raiz_e_checkout(pasta.parents[1])
        ),
        binario_nativo=binario,
    )


def commits_atras(raiz: Path) -> tuple[int | None, bool]:
    """Quantos commits do ``origin/main`` faltam no clone, e se o remoto respondeu agora.

    Atualiza só a referência ``origin/main``; arquivos e branches ficam como estão. Sem resposta
    do remoto, conta pela última consulta. ``None``: não há como contar (sem git, sem ``.git`` na
    raiz ou sem ``origin/main``).
    """

    # ``--git-dir`` explícito: um ZIP extraído dentro de outro repositório não consulta o de cima.
    git = ["git", "--git-dir", str(raiz / ".git")]
    ref = "refs/remotes/origin/main"
    try:
        # Sem pipes: no Windows, o timeout ficaria preso ao processo de rede que o git abre. A
        # saída também é descartada porque o erro do git pode trazer a URL com credencial.
        busca = subprocess.run(
            [*git, "fetch", "--quiet", "--no-tags", "origin", f"+refs/heads/main:{ref}"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GCM_INTERACTIVE": "never"},
            timeout=TIMEOUT_GIT_SEGUNDOS,
            check=False,
        )
        atualizado = busca.returncode == 0
    except (OSError, subprocess.SubprocessError):
        atualizado = False
    try:
        contagem = subprocess.run(
            [*git, "rev-list", "--count", f"HEAD..{ref}"],
            capture_output=True,
            encoding="utf-8",
            timeout=TIMEOUT_GIT_SEGUNDOS,
            check=True,
        )
        return int(contagem.stdout), atualizado
    except (OSError, subprocess.SubprocessError, ValueError):
        return None, atualizado
