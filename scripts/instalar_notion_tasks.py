"""Instala, ou atualiza, o ``notion-tasks`` do PATH a partir de um clone usado só para isso.

Uso: ``python instalar_notion_tasks.py [--pasta PASTA]``, com Git e Python 3.11+. Pode repetir:
a segunda rodada só atualiza.

Clona o ``main``, instala num venv ao lado (o pacote exige ``mcp>=2.3``, que no Python da pessoa
trocaria o de outras ferramentas), copia os comandos para uma pasta do PATH e roda o ``doctor``.
O que não é desta instalação não muda: diante de um clone com mudanças ou de um comando de outra
origem, o script para e diz o que fazer. O PATH ele só confere.

Só biblioteca padrão e nada do projeto: o arquivo roda baixado sozinho, antes de existir clone.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPOSITORIO = "https://github.com/Felipe-Alcantara/Felixo-Notion-MCP.git"
COMANDOS = ("notion-tasks", "notion-automacoes", "felixo-notion-mcp")
#: O mesmo de ``core.constants``, que ainda não existe quando este arquivo roda (um teste compara).
PYTHON_MINIMO = (3, 11)

WINDOWS = os.name == "nt"
EXE = ".exe" if WINDOWS else ""
#: Relativas à pasta da pessoa. A de comandos já vem no PATH da conta no Windows 10 e 11; nos
#: outros sistemas é a mesma que o pipx e o uv usam.
PASTA_DE_DADOS = "AppData/Local" if WINDOWS else ".local/share"
PASTA_DE_COMANDOS = "AppData/Local/Microsoft/WindowsApps" if WINDOWS else ".local/bin"


def _rodar(*comando: str | Path) -> None:
    subprocess.run([str(parte) for parte in comando], check=True)


def _git(clone: Path, *argumentos: str) -> str:
    comando = ["git", "-C", str(clone), *argumentos]
    saida = subprocess.run(comando, stdout=subprocess.PIPE, encoding="utf-8", check=True)
    return saida.stdout.strip()


def _conferir_maquina(pasta: Path) -> None:
    if sys.version_info < PYTHON_MINIMO:
        minimo = ".".join(map(str, PYTHON_MINIMO))
        raise SystemExit(f"É preciso Python {minimo} ou mais novo.")
    if "WindowsApps" in sys.base_prefix:
        raise SystemExit(
            "O Python da Microsoft Store grava numa área isolada, que os outros programas não "
            "enxergam. Rode com o Python de python.org."
        )
    if WINDOWS and sys.version_info < (3, 13) and not str(pasta).isascii():
        # Antes do 3.13, o Python lê o caminho do clone na codificação do Windows e não o acha.
        raise SystemExit(
            f"O caminho {pasta} tem acento, e isso no Windows pede Python 3.13 ou mais novo. "
            "Use um deles, ou passe --pasta com um caminho sem acento."
        )
    if shutil.which("git") is None:
        raise SystemExit("É preciso ter o Git instalado e no PATH.")


def _e_de_outra_instalacao(comando: Path, venv: Path) -> bool:
    """O executável que o pip gera guarda o caminho do Python dele; o nosso aponta para o venv.

    Um ``.cmd`` nunca é nosso, mesmo que chame o venv: a cópia gravaria um ``.exe`` com esse nome.
    """

    return comando.is_symlink() or (
        comando.exists()
        and (comando.suffix.lower() != EXE or str(venv).encode() not in comando.read_bytes())
    )


def _preparar_clone(clone: Path) -> None:
    if not (clone / ".git").exists():
        # Se a pasta já tem arquivos, o próprio git recusa.
        _rodar("git", "clone", "--branch", "main", REPOSITORIO, clone)
        return
    if _git(clone, "status", "--porcelain") or _git(clone, "branch", "--show-current") != "main":
        raise SystemExit(
            f"O clone {clone} tem mudanças não commitadas ou não está na branch main. Nada foi "
            "alterado. Guarde o que for seu, volte para a main e rode de novo."
        )
    _rodar("git", "-C", clone, "pull", "--ff-only", "origin", "main")


def _preparar_venv(venv: Path, python: Path, clone: Path) -> None:
    # A pergunta é pelo pip, e não pela pasta: um venv interrompido existe, mas sem pip.
    pip = [str(python), "-m", "pip"]
    if (
        not python.exists()
        or subprocess.run([*pip, "--version"], stdout=subprocess.DEVNULL).returncode
    ):
        _rodar(sys.executable, "-m", "venv", venv)
    opcoes = ["--quiet", "--disable-pip-version-check"]
    _rodar(*pip, "install", *opcoes, "-e", f"{clone}[app,planilha]")


def instalar(pasta: Path) -> None:
    """Deixa os comandos do PATH rodando o ``main`` de ``pasta``, ou para sem mexer no alheio."""

    _conferir_maquina(pasta)
    clone, venv = pasta / "clone-do-path", pasta / "venv-do-path"
    bin_do_venv = venv / ("Scripts" if WINDOWS else "bin")
    # O comando que já responde no PATH é atualizado onde está.
    destinos = {
        nome: Path(shutil.which(nome) or Path.home() / PASTA_DE_COMANDOS / f"{nome}{EXE}")
        for nome in COMANDOS
    }
    alheios = [str(d) for d in destinos.values() if _e_de_outra_instalacao(d, venv)]
    if alheios:
        raise SystemExit(
            "Já existe comando de outra instalação. Nada foi alterado:\n  "
            + "\n  ".join(alheios)
            + "\nSe for antigo, desinstale-o e rode de novo. Com pip: python -m pip uninstall "
            "notion-automacoes notion-tasks-cli notion-starter. Com pipx: pipx uninstall "
            "notion-automacoes. Se for um atalho .cmd ou .bat, que corta texto na quebra de "
            "linha, apague o arquivo. Se veio deste script com outra --pasta, repita a mesma "
            "--pasta."
        )

    _preparar_clone(clone)
    _preparar_venv(venv, bin_do_venv / f"python{EXE}", clone)
    for nome, destino in destinos.items():
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(bin_do_venv / f"{nome}{EXE}", destino)
    _rodar(destinos["felixo-notion-mcp"], "doctor")

    pasta_dos_comandos = destinos["notion-tasks"].parent
    if shutil.which("notion-tasks") is None:
        print(
            f"Falta um passo: {pasta_dos_comandos} não está no PATH deste terminal. Saia da conta "
            "e entre de novo; se ainda faltar, acrescente essa pasta ao PATH da sua conta."
        )
    else:
        print(f"Pronto: notion-tasks em {pasta_dos_comandos}, rodando o clone {clone}.")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Instala ou atualiza o notion-tasks do PATH, com um clone e um venv só dele."
    )
    parser.add_argument(
        "--pasta",
        type=Path,
        default=Path.home() / PASTA_DE_DADOS / "felixo-notion-mcp",
        help="onde ficam o clone e o venv (padrão: %(default)s)",
    )
    pasta = parser.parse_args().pasta.expanduser().resolve()
    try:
        instalar(pasta)
    except subprocess.CalledProcessError as exc:
        raise SystemExit(
            f"Não terminou. Falhou: {subprocess.list2cmdline(exc.cmd)}\n"
            "O motivo está acima. Repetir o script é seguro."
        ) from exc
    except OSError as exc:
        raise SystemExit(
            f"Não terminou: {exc}\nSe o comando estiver em uso, feche-o e rode de novo."
        ) from exc


if __name__ == "__main__":
    main()
