"""``sinopses-pendentes`` → ``sinopses-validar`` → ``sinopses-gravar``, pela borda da CLI.

A regra mora em ``services/sinopses.py`` (testada à parte); aqui ficam os argumentos, o
envelope JSON, o código de saída de cada caminho e o progresso no stderr.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from felixo_notion_mcp.api.cli import notion_tasks as cli
from felixo_notion_mcp.services import conteudo

DB = "30296e2d-cd39-4cf3-8bbd-3fb2f53c0195"
LIVRO = "11111111-1111-1111-1111-111111111111"
FALHA = "22222222-2222-2222-2222-222222222222"


def _bloco(tipo: str, texto: str, id_: str) -> dict[str, Any]:
    return {"id": id_, "type": tipo, tipo: {"rich_text": [{"plain_text": texto}]}}


LINHA_DO_LIVRO = {
    "id": LIVRO,
    "titulo": "A Obra",
    "url": "",
    "propriedades": {"Data de lançamento": "2013-03-11", "Author": "Fabio Akita"},
}


class Cliente:
    """Páginas sem sinopse; a de ``FALHA`` existe mas não pode ser lida."""

    def __init__(self) -> None:
        self.paginas = {
            LIVRO: [_bloco("paragraph", "Corpo antigo.", "l1")],
            FALHA: [_bloco("paragraph", "Outro corpo.", "f1")],
        }
        self.linhas: list[dict[str, Any]] = [LINHA_DO_LIVRO]

    def ler_blocos(self, block_id, page_size=100, buscar_todos=False, recursivo=False):
        if block_id == FALHA:
            raise RuntimeError("leitura recusada")
        return [dict(b) for b in self.paginas[block_id][:page_size]]


LINHA_ILEGIVEL = {"id": FALHA, "titulo": "Ilegível", "url": "", "propriedades": {}}

PARAGRAFO = "Obra de Fabio Akita publicada em 2013. " + " ".join(["texto"] * 70)
ARQUIVO_BOM = (
    f"## Sinopse\n\n{PARAGRAFO}\n\n"
    "- **Quando:** 11 de março de 2013.\n- **Autor:** Fabio Akita é programador.\n"
)


@pytest.fixture
def cliente(monkeypatch) -> Cliente:
    cli_falso = Cliente()
    monkeypatch.setattr(conteudo, "listar_linhas", lambda *a, **k: cli_falso.linhas)

    def escrever(page_id, markdown, *, inicio=False, cliente=None, **_):
        cli_falso.paginas[page_id][0:0] = [
            _bloco("heading_2", "Sinopse", "novo-h"),
            _bloco("bulleted_list_item", "Quando: 2013", "novo-q"),
        ]

    monkeypatch.setattr(conteudo, "escrever_conteudo", escrever)
    return cli_falso


def _executar(args: list[str], cliente: Cliente) -> tuple[int, Any]:
    return cli.executar(
        ["--json", *args], tasklist_factory=lambda: None, client_factory=lambda: cliente
    )


def test_parser_aceita_os_tres_comandos_com_os_padroes_documentados(tmp_path):
    parser = cli.construir_parser()

    pendentes = parser.parse_args(["sinopses-pendentes", DB, "--saida", str(tmp_path)])
    assert (pendentes.lote, pendentes.paralelo) == (25, 3)
    assert (pendentes.coluna_url, pendentes.coluna_data) == ("URL da fonte", "Data de lançamento")
    assert pendentes.repo_blog is None

    validar = parser.parse_args(["sinopses-validar", DB, str(tmp_path), "--complemento"])
    assert validar.complemento is True and validar.coluna_autor == "Author"

    gravar = parser.parse_args(["sinopses-gravar", str(tmp_path), "--dry-run", "--log", "l.json"])
    assert (gravar.dry_run, gravar.complemento, gravar.paralelo) == (True, False, 3)


def test_pendentes_avisa_da_linha_ilegivel_mas_grava_as_outras(tmp_path, cliente):
    cliente.linhas.append(LINHA_ILEGIVEL)  # a leitura dela falha: avisa, mas grava o resto

    codigo, saida = _executar(["sinopses-pendentes", DB, "--saida", str(tmp_path)], cliente)

    assert codigo != 0
    assert "ler corpos" in json.dumps(saida, ensure_ascii=False)
    assert LIVRO in (tmp_path / "dossies" / "A_lote_01.md").read_text(encoding="utf-8")


def test_pendentes_com_tudo_legivel_devolve_o_resumo(tmp_path, cliente):
    codigo, saida = _executar(["sinopses-pendentes", DB, "--saida", str(tmp_path)], cliente)

    assert codigo == 0, saida
    assert saida["dados"]["sem-sinopse"] == 1
    assert saida["dados"]["lotes"] == ["A_lote_01.md"]
    indice = json.loads((tmp_path / "indice.json").read_text(encoding="utf-8"))
    assert indice == [{"lote": "A_lote_01.md", "formato": "A", "ids": [LIVRO]}]


def test_pendentes_recusa_repo_sem_base_url(tmp_path, cliente):
    codigo, saida = _executar(
        ["sinopses-pendentes", DB, "--saida", str(tmp_path), "--repo-blog", str(tmp_path)], cliente
    )

    assert (codigo, saida["erro"]["codigo"]) == (2, "validacao")
    assert "--base-url" in saida["erro"]["mensagem"]


def test_validar_aprova_o_arquivo_bom_e_recusa_o_ruim_dizendo_qual(tmp_path, cliente):
    (tmp_path / f"{LIVRO}.md").write_text(ARQUIVO_BOM, encoding="utf-8")
    codigo, saida = _executar(["sinopses-validar", DB, str(tmp_path)], cliente)
    assert codigo == 0, saida
    assert saida["dados"] == {"arquivos": 1, "com_problema": 0, "faltando": 0}

    (tmp_path / f"{LIVRO}.md").write_text("## Sinopse\n\ncurto demais\n", encoding="utf-8")
    codigo, saida = _executar(["sinopses-validar", DB, str(tmp_path)], cliente)
    assert (codigo, saida["erro"]["codigo"]) == (2, "validacao")
    mensagem = saida["erro"]["mensagem"]
    assert LIVRO in mensagem and "A Obra" in mensagem and "parágrafo com" in mensagem


def test_validar_avisa_do_arquivo_que_falta_pelo_ids_esperados(tmp_path, cliente):
    (tmp_path / f"{LIVRO}.md").write_text(ARQUIVO_BOM, encoding="utf-8")
    esperados = tmp_path / "esperados.json"
    esperados.write_text(json.dumps([LIVRO, FALHA]), encoding="utf-8")

    codigo, saida = _executar(
        ["sinopses-validar", DB, str(tmp_path), "--ids-esperados", str(esperados)], cliente
    )

    assert codigo == 2
    assert f"faltando: {FALHA}" in saida["erro"]["mensagem"]


def test_gravar_dry_run_nao_escreve_e_a_gravacao_real_registra_no_log(tmp_path, cliente, capsys):
    pasta = tmp_path / "sinopses"
    pasta.mkdir()
    (pasta / f"{LIVRO}.md").write_text(ARQUIVO_BOM, encoding="utf-8")
    log = tmp_path / "log.json"

    codigo, saida = _executar(
        ["sinopses-gravar", str(pasta), "--dry-run", "--log", str(log)], cliente
    )
    assert codigo == 0, saida
    assert saida["dados"]["resultados"] == {"dry-run": 1}
    assert len(cliente.paginas[LIVRO]) == 1 and not log.exists()

    codigo, saida = _executar(["sinopses-gravar", str(pasta), "--log", str(log)], cliente)
    assert codigo == 0, saida
    assert saida["dados"] == {
        "arquivos": 1,
        "formato": "A",
        "dry_run": False,
        "resultados": {"ok": 1},
    }
    assert json.loads(log.read_text(encoding="utf-8")) == {LIVRO: "ok"}
    assert "1/1" in capsys.readouterr().err


def test_gravar_com_falha_sai_com_erro_mas_grava_as_outras(tmp_path, cliente):
    pasta = tmp_path / "sinopses"
    pasta.mkdir()
    for id_ in (LIVRO, FALHA):
        (pasta / f"{id_}.md").write_text(ARQUIVO_BOM, encoding="utf-8")

    codigo, saida = _executar(["sinopses-gravar", str(pasta)], cliente)

    assert codigo != 0
    assert FALHA in saida["erro"]["mensagem"] and "rodar de novo" in saida["erro"]["mensagem"]
    assert cliente.paginas[LIVRO][0]["id"] == "novo-h"  # a página boa foi gravada
