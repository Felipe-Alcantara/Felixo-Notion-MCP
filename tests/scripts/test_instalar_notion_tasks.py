"""O instalador roda na máquina das pessoas: o que não é dele não pode mudar.

O caminho inteiro (clone, venv, pip e ``doctor`` de verdade, duas vezes seguidas) roda no job
``instalador`` da CI. Aqui, sem rede, o git é real e só o venv é de mentira.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
from scripts import instalar_notion_tasks as instalador

from felixo_notion_mcp.core.constants import PYTHON_MINIMO

GIT = shutil.which("git")
precisa_do_git = pytest.mark.skipif(GIT is None, reason="precisa do git")


def _git(pasta: Path, *argumentos: str) -> str:
    comando = ["git", "-C", str(pasta), *argumentos]
    return subprocess.run(
        comando, check=True, capture_output=True, encoding="utf-8"
    ).stdout.strip()


def _commit(pasta: Path, texto: str) -> None:
    (pasta / "arquivo.txt").write_text(texto, encoding="utf-8")
    _git(pasta, "add", ".")
    autor = ["-c", "user.name=x", "-c", "user.email=x@x", "-c", "commit.gpgsign=false"]
    _git(pasta, *autor, "commit", "-q", "-m", texto)


@pytest.fixture
def maquina(monkeypatch, tmp_path):
    """Pasta pessoal vazia, remoto local e um PATH só com o git e a pasta de comandos."""

    remoto, casa = tmp_path / "remoto", tmp_path / "casa"
    remoto.mkdir()
    _git(remoto, "init", "-q", "-b", "main")
    _commit(remoto, "v1")
    comandos = casa / instalador.PASTA_DE_COMANDOS
    comandos.mkdir(parents=True)
    pasta_do_git = str(Path(GIT).parent)
    monkeypatch.setenv("HOME", str(casa))
    monkeypatch.setenv("USERPROFILE", str(casa))
    monkeypatch.setenv("PATH", os.pathsep.join([str(comandos), pasta_do_git]))
    monkeypatch.setattr(instalador, "REPOSITORIO", str(remoto))

    def _venv_de_mentira(_venv: Path, python: Path, clone: Path) -> None:
        python.parent.mkdir(parents=True, exist_ok=True)
        versao = (clone / "arquivo.txt").read_text(encoding="utf-8")
        for nome in instalador.COMANDOS:
            executavel = python.parent / f"{nome}{instalador.EXE}"
            executavel.write_text(f"#!{python}\n{versao}", encoding="utf-8")
            executavel.chmod(0o755)

    rodar = instalador._rodar
    monkeypatch.setattr(instalador, "_preparar_venv", _venv_de_mentira)
    monkeypatch.setattr(
        instalador, "_rodar", lambda *c: None if c[-1] == "doctor" else rodar(*c)
    )
    return SimpleNamespace(
        remoto=remoto,
        pasta=casa / "instalacao",
        clone=casa / "instalacao" / "clone-do-path",
        comandos=[comandos / f"{nome}{instalador.EXE}" for nome in instalador.COMANDOS],
        pasta_do_git=pasta_do_git,
    )


@precisa_do_git
def test_a_segunda_rodada_atualiza_o_que_a_primeira_instalou(maquina, capsys):
    instalador.instalar(maquina.pasta)
    assert all(c.read_text(encoding="utf-8").endswith("v1") for c in maquina.comandos)
    assert "Pronto" in capsys.readouterr().out

    _commit(maquina.remoto, "v2")
    instalador.instalar(maquina.pasta)
    assert all(c.read_text(encoding="utf-8").endswith("v2") for c in maquina.comandos)


@precisa_do_git
def test_pasta_fora_do_path_vira_aviso_e_o_path_fica_como_esta(maquina, monkeypatch, capsys):
    monkeypatch.setenv("PATH", maquina.pasta_do_git)

    instalador.instalar(maquina.pasta)

    assert "não está no PATH" in capsys.readouterr().out
    assert os.environ["PATH"] == maquina.pasta_do_git


@precisa_do_git
@pytest.mark.parametrize("no_path", [True, False])
def test_comando_de_outra_instalacao_fica_como_esta(maquina, monkeypatch, no_path):
    if not no_path:
        monkeypatch.setenv("PATH", maquina.pasta_do_git)
    alheio = maquina.comandos[0]
    alheio.write_text("#!/outro/python", encoding="utf-8")
    alheio.chmod(0o755)

    with pytest.raises(SystemExit, match="outra instalação"):
        instalador.instalar(maquina.pasta)

    assert alheio.read_text(encoding="utf-8") == "#!/outro/python"
    assert not maquina.pasta.exists()


def test_atalho_cmd_e_alheio_mesmo_chamando_o_nosso_venv(tmp_path):
    atalho = tmp_path / "notion-tasks.CMD"
    atalho.write_text(f'@"{tmp_path}\\python.exe" %*', encoding="utf-8")

    assert instalador._e_de_outra_instalacao(atalho, tmp_path)


@precisa_do_git
@pytest.mark.parametrize("trabalho", ["mudança", "branch"])
def test_clone_com_trabalho_da_pessoa_fica_como_esta(maquina, trabalho):
    instalador.instalar(maquina.pasta)
    if trabalho == "mudança":
        (maquina.clone / "arquivo.txt").write_text("meu", encoding="utf-8")
    else:
        _git(maquina.clone, "switch", "-q", "-c", "minha")
    antes = [_git(maquina.clone, *c) for c in (["rev-parse", "HEAD"], ["status", "-sb"])]
    _commit(maquina.remoto, "v2")

    with pytest.raises(SystemExit, match="Nada foi alterado"):
        instalador.instalar(maquina.pasta)

    depois = [_git(maquina.clone, *c) for c in (["rev-parse", "HEAD"], ["status", "-sb"])]
    assert depois == antes
    if trabalho == "mudança":
        assert (maquina.clone / "arquivo.txt").read_text(encoding="utf-8") == "meu"


@pytest.mark.parametrize(
    ("versao", "prefixo", "pasta", "trecho"),
    [
        ((3, 10), "C:/Python", "C:/x", "Python 3.11"),
        ((3, 13), "C:/Program Files/WindowsApps/Python", "C:/x", "Microsoft Store"),
        ((3, 12), "C:/Python", "C:/Users/João", "acento"),
    ],
)
def test_python_que_nao_serve_para_antes_de_comecar(monkeypatch, versao, prefixo, pasta, trecho):
    monkeypatch.setattr(instalador, "WINDOWS", True)
    monkeypatch.setattr(
        instalador, "sys", SimpleNamespace(version_info=versao, base_prefix=prefixo)
    )

    with pytest.raises(SystemExit, match=trecho):
        instalador._conferir_maquina(Path(pasta))


def test_python_minimo_e_o_do_pacote():
    assert instalador.PYTHON_MINIMO == PYTHON_MINIMO
