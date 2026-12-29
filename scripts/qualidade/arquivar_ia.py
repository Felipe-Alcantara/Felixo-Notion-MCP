"""Move os registros antigos do `IA.md` para um archive em `docs/ia-archive/`, sem perder nada.

O template de contexto do Felixo System Design manda mover (nunca apagar nem editar) o histórico
antigo quando o `IA.md` cresce demais, deixando um ponteiro datado no lugar. Este script faz isso
em bytes: o bloco sai como estava, com as quebras de linha do arquivo. Depois de gravar, ele relê os
dois arquivos e confere que juntos refazem o original; se não refizerem, desfaz e falha.

Só a linha do tempo sai: vai da primeira entrada `[AAAA-MM-DD]` ou `## [AAAA-MM-DD]` depois de
"RESUMOS DE DECISÃO" até a primeira com data igual ou posterior a `--antes-de`. O Estado atual, que
é reescrevível, não é tocado: decisões vigentes e pendências do que saiu se resumem ali, à mão.

Uso: `python -m scripts.qualidade.arquivar_ia --antes-de 2026-10-26 --archive
docs/ia-archive/IA-ARCHIVE-2026-07-a-10.md`. Rode com o `IA.md` sem alteração de outra pessoa.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date
from pathlib import Path

SECAO = "RESUMOS DE DECISÃO"
RE_ENTRADA = re.compile(rb"(?:## )?\[(\d{4}-\d{2}-\d{2})[a-z]?\]")
RE_CERCA = re.compile(rb" {0,3}(?:```|~~~)")


class ArquivamentoError(ValueError):
    """O arquivamento não pode ser feito sem risco de perda."""


def separar(conteudo: bytes, antes_de: str) -> tuple[bytes, bytes, bytes, list[str]]:
    """Devolve o que fica antes, o bloco a arquivar, o que fica depois e as datas do bloco."""
    entradas: list[tuple[int, str]] = []
    posicao, na_secao, na_cerca = 0, False, False
    for linha in conteudo.splitlines(keepends=True):
        if RE_CERCA.match(linha):
            na_cerca = not na_cerca
        elif not na_cerca:
            if linha.startswith(b"## ") and SECAO.encode() in linha:
                na_secao = True
            elif na_secao and (achado := RE_ENTRADA.match(linha)):
                entradas.append((posicao, achado[1].decode()))
        posicao += len(linha)

    antigas = [data for _, data in entradas if data < antes_de]
    if not antigas:
        raise ArquivamentoError(f"nenhuma entrada anterior a {antes_de} em '{SECAO}'")
    if any(data >= antes_de for _, data in entradas[: len(antigas)]):
        raise ArquivamentoError(f"há entrada anterior a {antes_de} depois de uma mais nova")
    inicio = entradas[0][0]
    fim = entradas[len(antigas)][0] if len(entradas) > len(antigas) else len(conteudo)
    return conteudo[:inicio], conteudo[inicio:fim], conteudo[fim:], antigas


def arquivar(ia: Path, archive: Path, antes_de: str, hoje: str) -> int:
    """Move as entradas anteriores a `antes_de` e devolve quantas saíram."""
    if archive.exists():
        raise ArquivamentoError(f"{archive} já existe; escolha outro nome")
    original = ia.read_bytes()
    antes, bloco, depois, datas = separar(original, antes_de)
    quebra = "\r\n" if b"\r\n" in original else "\n"
    periodo = f"{min(datas)} a {max(datas)}"
    caminho = archive.relative_to(ia.parent).as_posix()
    cabecalho = (
        f"# 🗄️ IA-ARCHIVE — {periodo}\n\n"
        f"> Registros movidos **na íntegra e sem edição** do `IA.md` em {hoje}\n"
        "> (`scripts/qualidade/arquivar_ia.py`). A linha do tempo completa é o `IA.md` mais os\n"
        "> archives. Caminhos, hashes e pendências são os da época: o que ainda vale está no\n"
        "> Estado atual do `IA.md`.\n\n---\n\n"
    ).replace("\n", quebra).encode()
    ponteiro = (
        f"[{hoje}] Registros de {periodo} movidos na íntegra para\n[`{caminho}`]({caminho}).\n\n"
    ).replace("\n", quebra).encode()

    archive.parent.mkdir(parents=True, exist_ok=True)
    archive.write_bytes(cabecalho + bloco)
    ia.write_bytes(antes + ponteiro + depois)

    movido = archive.read_bytes().removeprefix(cabecalho)
    ficou = ia.read_bytes()
    corte = len(antes) + len(ponteiro)
    if ficou[: len(antes)] + movido + ficou[corte:] != original:
        ia.write_bytes(original)
        archive.unlink()
        raise ArquivamentoError("IA.md + archive não refazem o original; nada foi mudado")
    return len(datas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Move o histórico antigo do IA.md sem perda.")
    parser.add_argument("--antes-de", required=True, type=date.fromisoformat, metavar="AAAA-MM-DD")
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--ia", type=Path, default=Path("IA.md"))
    args = parser.parse_args(argv)
    try:
        total = arquivar(
            args.ia.resolve(),
            args.archive.resolve(),
            args.antes_de.isoformat(),
            date.today().isoformat(),
        )
    except ArquivamentoError as erro:
        print(f"Erro: {erro}", file=sys.stderr)
        return 1
    print(f"{total} entrada(s) em {args.archive}; IA.md + archive refazem o original.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
