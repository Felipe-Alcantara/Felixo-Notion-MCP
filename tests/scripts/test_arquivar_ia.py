"""O arquivamento do `IA.md` move as entradas antigas sem perder nem alterar um byte."""

from __future__ import annotations

from pathlib import Path

import pytest
from scripts.qualidade.arquivar_ia import ArquivamentoError, arquivar, main

TOPO = (
    "# IA\n\n## ESTADO ATUAL\n\n[2026-07-01] fica no topo\n\n"
    "## 🧠 RESUMOS DE DECISÃO\n\n_nota_\n\n"
)
ANTIGAS = (
    "[2026-07-06b] parágrafo com `código`  \ncontinua\n\n---\n\n"
    "## [2026-08-10] Título\n\n### [2026-11-01] subtítulo não corta\n\n"
    "```\n## [2026-12-01] dentro de cerca não corta\n```\n\n"
)
NOVAS = "## [2026-10-26] Fica\n\ntexto\n"


@pytest.mark.parametrize("quebra", ["\n", "\r\n"])
def test_move_as_antigas_byte_a_byte_e_deixa_ponteiro(tmp_path: Path, quebra: str):
    ia, archive = tmp_path / "IA.md", tmp_path / "docs/ia-archive/A.md"
    topo, antigas, novas = (t.replace("\n", quebra).encode() for t in (TOPO, ANTIGAS, NOVAS))
    ia.write_bytes(topo + antigas + novas)

    assert arquivar(ia, archive, "2026-10-26", "2026-12-29") == 2

    assert archive.read_bytes().endswith(b"---" + quebra.encode() * 2 + antigas)
    vivo = ia.read_bytes()
    assert vivo.startswith(topo + b"[2026-12-29] Registros de 2026-07-06 a 2026-08-10")
    assert b"](docs/ia-archive/A.md)" in vivo
    assert vivo.endswith(novas)
    if quebra == "\r\n":
        assert b"\n" not in (vivo + archive.read_bytes()).replace(b"\r\n", b"")


@pytest.mark.parametrize(
    ("corpo", "archive_existe"),
    [
        (TOPO + NOVAS, False),  # nada antigo na linha do tempo; a do topo não conta
        (TOPO + NOVAS + ANTIGAS, False),  # antiga depois de nova ficaria para trás
        (TOPO + ANTIGAS + NOVAS, True),  # não sobrescreve um archive
    ],
)
def test_recusa_sem_tocar_nos_arquivos(tmp_path: Path, corpo: str, archive_existe: bool):
    ia, archive = tmp_path / "IA.md", tmp_path / "A.md"
    ia.write_bytes(corpo.encode())
    if archive_existe:
        archive.write_bytes(b"antigo")

    with pytest.raises(ArquivamentoError):
        arquivar(ia, archive, "2026-10-26", "2026-12-29")

    assert ia.read_bytes() == corpo.encode()
    assert (archive.read_bytes() == b"antigo") if archive_existe else not archive.exists()


def test_cli_devolve_1_quando_nao_ha_o_que_mover(tmp_path: Path, capsys):
    ia = tmp_path / "IA.md"
    ia.write_bytes((TOPO + NOVAS).encode())
    argumentos = ["--antes-de", "2026-10-26", "--ia", str(ia), "--archive", str(tmp_path / "A.md")]

    assert main(argumentos) == 1
    assert "nenhuma entrada" in capsys.readouterr().err
