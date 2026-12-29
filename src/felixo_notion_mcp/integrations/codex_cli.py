"""Provedor de IA pelo Codex CLI já logado nesta máquina.

Não pede chave de API: cada chamada gasta a cota da conta do ChatGPT logada no Codex.
"""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from felixo_notion_mcp.integrations.openrouter import ProvedorErro


class ProvedorCodexCLI:
    """Implementa ``ProvedorIA`` com uma execução de ``codex exec`` por pedido."""

    def __init__(self, timeout: float = 300.0) -> None:
        self._timeout = timeout

    def completar(self, prompt: str, *, modelo: str | None = None) -> str:
        """Entrega o prompt ao Codex e devolve a última mensagem dele."""

        executavel = shutil.which("codex")
        if not executavel:
            raise ProvedorErro("o Codex CLI não foi encontrado no PATH; instale-o e faça login.")
        # O texto vem da web: sem o shell, uma instrução escondida nele não lê arquivos daqui.
        comando = [executavel, "exec", "--skip-git-repo-check", "--sandbox", "read-only"]
        comando += ["--disable", "shell_tool", "--output-last-message", "resposta.md"]
        if modelo:
            comando += ["--model", modelo]

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as pasta:
            codigo, erros = self._rodar([*comando, "-"], prompt, pasta)
            resposta = Path(pasta, "resposta.md")
            texto = resposta.read_text(encoding="utf-8") if resposta.exists() else ""
        if codigo == 0 and texto.strip():
            return texto

        login = subprocess.run([executavel, "login", "status"], capture_output=True, check=False)
        if login.returncode:
            raise ProvedorErro("o Codex CLI não está logado; rode `codex login` e tente de novo.")
        linhas = erros.strip().splitlines()
        motivo = linhas[-1] if codigo and linhas else "não devolveu texto"
        raise ProvedorErro(f"o Codex CLI falhou (código {codigo}): {motivo}")

    def _rodar(self, comando: list[str], prompt: str, pasta: str) -> tuple[int, str]:
        try:
            processo = subprocess.Popen(
                comando,
                cwd=pasta,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                start_new_session=True,
            )
        except OSError as exc:
            raise ProvedorErro(f"não foi possível abrir o Codex CLI: {exc}") from exc
        with processo:
            try:
                _, erros = processo.communicate(prompt.encode("utf-8"), timeout=self._timeout)
            except subprocess.TimeoutExpired as exc:
                raise ProvedorErro(f"o Codex CLI não respondeu em {self._timeout:g} s.") from exc
            finally:
                if processo.poll() is None:
                    _encerrar_com_filhos(processo)
        return processo.returncode, erros.decode("utf-8", errors="replace")


def _encerrar_com_filhos(processo: subprocess.Popen) -> None:
    """O ``codex`` do PATH pode ser só um atalho: matar só ele deixaria o Codex gastando cota."""

    if os.name == "nt":
        comando = ["taskkill", "/T", "/F", "/PID", str(processo.pid)]
        subprocess.run(comando, capture_output=True, check=False)
    else:
        os.killpg(processo.pid, signal.SIGKILL)
