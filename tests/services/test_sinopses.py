"""Sinopses da biblioteca: dossiês, portão de qualidade e gravação idempotente (sem rede)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from felixo_notion_mcp.core.exceptions import LoteIncompletoError
from felixo_notion_mcp.domain import sinopse as dom
from felixo_notion_mcp.services import sinopses as svc

A = "11111111-1111-1111-1111-111111111111"  # sem sinopse
B = "22222222-2222-2222-2222-222222222222"  # sinopse curta
C = "33333333-3333-3333-3333-333333333333"  # já completa


def bloco(tipo: str, texto: str, id_: str) -> dict[str, Any]:
    return {"id": id_, "type": tipo, tipo: {"rich_text": [{"plain_text": texto}]}}


def pagina_sem_sinopse() -> list[dict[str, Any]]:
    return [bloco("paragraph", "Corpo antigo da página.", "a1"), bloco("heading_2", "Notas", "a2")]


def pagina_com_sinopse_curta() -> list[dict[str, Any]]:
    return [
        bloco("heading_2", "Sinopse", "b1"),
        bloco("paragraph", "Resumo curto de outra pessoa.", "b2"),
        bloco("heading_2", "Notas", "b3"),
        bloco("paragraph", "Anotações do dono.", "b4"),
    ]


def pagina_completa() -> list[dict[str, Any]]:
    return [
        bloco("heading_2", "Sinopse", "c1"),
        bloco("paragraph", "Resumo.", "c2"),
        bloco("bulleted_list_item", "Quando: 2013", "c3"),
    ]


ARQUIVO_A = (
    "## Sinopse\n\nTexto novo da sinopse.\n\n"
    "- **Quando:** 2013.\n- **Autor:** Fabio Akita é programador.\n"
)
ARQUIVO_B = "- **Quando:** 2013.\n- **Autor:** Fabio Akita é programador.\n"


class Cliente:
    """Guarda os blocos de cada página e conta as escritas."""

    def __init__(self, paginas: dict[str, list[dict[str, Any]]]) -> None:
        self.paginas = paginas
        self.escritas: list[str] = []
        self.com_erro: set[str] = set()

    def ler_blocos(self, block_id, page_size=100, buscar_todos=False, recursivo=False):
        if block_id in self.com_erro:
            raise RuntimeError("falha de leitura simulada")
        blocos = self.paginas[block_id]
        return [dict(b) for b in (blocos if buscar_todos else blocos[:page_size])]


def converter(markdown: str, prefixo: str) -> list[dict[str, Any]]:
    """Markdown mínimo -> blocos (título, item de lista e parágrafo)."""

    novos = []
    for n, linha in enumerate(filter(None, (x.strip() for x in markdown.splitlines()))):
        id_ = f"{prefixo}{n}"
        if linha.startswith("## "):
            novos.append(bloco("heading_2", linha[3:], id_))
        elif linha.startswith("- "):
            novos.append(bloco("bulleted_list_item", linha[2:].replace("**", ""), id_))
        else:
            novos.append(bloco("paragraph", linha, id_))
    return novos


@pytest.fixture
def cliente(monkeypatch) -> Cliente:
    cli = Cliente({A: pagina_sem_sinopse(), B: pagina_com_sinopse_curta(), C: pagina_completa()})

    def escrever(page_id, markdown, *, inicio=False, apos_bloco_id=None, cliente=None, **_):
        cli.escritas.append(page_id)
        blocos = cli.paginas[page_id]
        novos = converter(markdown, f"novo-{len(cli.escritas)}-")
        if inicio:
            posicao = 0
        elif apos_bloco_id:
            posicao = next(i for i, b in enumerate(blocos) if b["id"] == apos_bloco_id) + 1
        else:
            posicao = len(blocos)
        blocos[posicao:posicao] = novos

    monkeypatch.setattr(svc.conteudo, "escrever_conteudo", escrever)
    return cli


def pasta_com(tmp_path: Path, **arquivos: str) -> Path:
    for id_, texto in arquivos.items():
        (tmp_path / f"{id_}.md").write_text(texto, encoding="utf-8")
    return tmp_path


def ids(blocos: list[dict[str, Any]]) -> list[str]:
    return [b["id"] for b in blocos]


# ---------------------------------------------------------------- gravar


def test_formato_a_entra_no_inicio_e_preserva_o_resto(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_A})

    resultado = svc.gravar_pasta(pasta, cliente=cliente)

    assert resultado["resultados"] == {"ok": 1}
    blocos = cliente.paginas[A]
    assert blocos[0]["heading_2"]["rich_text"][0]["plain_text"] == "Sinopse"
    assert ids(blocos)[-2:] == ["a1", "a2"]  # o corpo antigo continua, depois da sinopse
    assert dom.situacao(blocos) == dom.COMPLETA


def test_rodar_de_novo_nao_duplica(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_A})
    svc.gravar_pasta(pasta, cliente=cliente)
    antes = len(cliente.paginas[A])

    resultado = svc.gravar_pasta(pasta, cliente=cliente)

    assert resultado["resultados"] == {"ja-tinha": 1}
    assert len(cliente.paginas[A]) == antes
    assert cliente.escritas == [A]


def test_pagina_que_ja_tem_sinopse_e_pulada_no_formato_a(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{B: ARQUIVO_A, C: ARQUIVO_A})

    resultado = svc.gravar_pasta(pasta, cliente=cliente)

    assert resultado["resultados"] == {"ja-tinha": 2}
    assert cliente.escritas == []


def test_complemento_entra_depois_da_secao_sinopse_e_nao_apaga_nada(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{B: ARQUIVO_B})

    resultado = svc.gravar_pasta(pasta, cliente=cliente, complemento=True)

    assert resultado["formato"] == "B"
    blocos = cliente.paginas[B]
    assert ids(blocos)[:2] == ["b1", "b2"]
    assert ids(blocos)[-2:] == ["b3", "b4"]  # as Notas do dono seguem intactas, depois
    assert [b["type"] for b in blocos[2:4]] == ["bulleted_list_item", "bulleted_list_item"]
    assert dom.situacao(blocos) == dom.COMPLETA


def test_complemento_em_pagina_sem_sinopse_falha_so_ela(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_B, B: ARQUIVO_B})

    with pytest.raises(LoteIncompletoError) as erro:
        svc.gravar_pasta(pasta, cliente=cliente, complemento=True)

    assert erro.value.falhas[0].startswith(f"{A}: página sem '## Sinopse'")
    assert dom.situacao(cliente.paginas[B]) == dom.COMPLETA  # a outra foi gravada mesmo assim


def test_arquivo_no_formato_errado_nao_e_gravado(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_B, B: ARQUIVO_A})

    with pytest.raises(LoteIncompletoError) as erro:
        svc.gravar_pasta(pasta, cliente=cliente)  # formato A: o arquivo de A não tem título
    assert "não é do formato A" in erro.value.falhas[0]
    assert cliente.escritas == []

    with pytest.raises(LoteIncompletoError) as erro:
        svc.gravar_pasta(pasta, cliente=cliente, complemento=True)  # formato B: o de B tem título
    assert "não é do formato B" in " ".join(erro.value.falhas)


def test_dry_run_nao_escreve_nem_registra_no_log(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_A})
    log = tmp_path / "log.json"

    resultado = svc.gravar_pasta(pasta, cliente=cliente, dry_run=True, log=log)

    assert resultado["resultados"] == {"dry-run": 1}
    assert cliente.escritas == []
    assert not log.exists()


def test_log_retoma_o_lote_sem_reler_a_pagina(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_A, B: ARQUIVO_A})
    log = tmp_path / "log.json"
    svc.gravar_pasta(pasta, cliente=cliente, log=log)
    assert json.loads(log.read_text(encoding="utf-8")) == {A: "ok", B: "ja-tinha"}

    cliente.com_erro = {A, B}  # se relesse, falharia: o log tem de bastar
    resultado = svc.gravar_pasta(pasta, cliente=cliente, log=log)

    assert resultado["resultados"] == {"ja-no-log": 2}


def test_falha_de_uma_pagina_nao_impede_as_outras_e_o_log_guarda_as_boas(tmp_path, cliente):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_A, C: ARQUIVO_A})
    cliente.com_erro = {A}
    log = tmp_path / "log.json"

    with pytest.raises(LoteIncompletoError) as erro:
        svc.gravar_pasta(pasta, cliente=cliente, log=log)

    assert erro.value.etapa == "gravar sinopses"
    assert "RuntimeError" in erro.value.falhas[0]
    assert json.loads(log.read_text(encoding="utf-8")) == {C: "ja-tinha"}


# ---------------------------------------------------------------- validar


def linha(id_: str, titulo: str = "Obra", **propriedades: Any) -> dict[str, Any]:
    return {"id": id_, "titulo": titulo, "url": "", "propriedades": propriedades}


def test_validar_pasta_aponta_problemas_id_desconhecido_e_faltando(tmp_path):
    palavras = " ".join(["texto"] * 70)
    bom = (
        f"## Sinopse\n\nObra de Fabio Akita em 2013. {palavras}\n\n"
        "- **Quando:** 2013.\n- **Autor:** Fabio Akita é programador.\n"
    )
    pasta = pasta_com(tmp_path, **{A: bom, B: "## Sinopse\n\ncurto\n", "x-fora": bom})
    linhas = [
        linha(A, **{"Data de lançamento": "2013-03-11", "Author": "Fabio Akita"}),
        linha(B, **{"Data de lançamento": "2013-03-11", "Author": "Fabio Akita"}),
        linha(C),
    ]

    relatorio = svc.validar_pasta(pasta, linhas, ids_esperados=[A, B, C])

    assert relatorio.arquivos == 3
    assert A not in relatorio.problemas
    assert any("parágrafo com" in p for p in relatorio.problemas[B])
    assert relatorio.problemas["x-fora"] == ["ID não existe no database"]
    assert relatorio.faltando == [C]
    assert not relatorio.ok


def test_validar_pasta_usa_as_colunas_informadas(tmp_path):
    pasta = pasta_com(tmp_path, **{A: ARQUIVO_B})
    linhas = [linha(A, Publicado="1999-01-01", Escritor="Fulano Silva")]

    relatorio = svc.validar_pasta(
        pasta,
        linhas,
        formato=dom.FORMATO_B,
        coluna_data="Publicado",
        coluna_autor="Escritor",
    )

    assert "o ano 1999 não aparece no texto" in relatorio.problemas[A]
    assert "autor 'Fulano Silva' não aparece" in relatorio.problemas[A]


# ---------------------------------------------------------------- dossiês


def test_montar_pendentes_separa_formatos_e_deixa_de_fora_a_completa(
    tmp_path, cliente, monkeypatch
):
    linhas = [
        linha(A, "Obra A", **{"Data de lançamento": "2013-03-11", "Author": "Fabio Akita"}),
        linha(B, "Obra B", **{"Data de lançamento": "2012-01-01", "Tags": ["x", "y"]}),
        linha(C, "Obra C", **{"Data de lançamento": "2010-01-01"}),
    ]
    monkeypatch.setattr(svc.conteudo, "listar_linhas", lambda *a, **k: linhas)

    resultado = svc.montar_pendentes("db", tmp_path, cliente=cliente)

    assert resultado["sem-sinopse"] == 1
    assert resultado["sinopse-curta"] == 1
    assert resultado["completa"] == 1
    assert resultado["lotes"] == ["A_lote_01.md", "B_lote_01.md"]
    dossie_a = (tmp_path / "dossies" / "A_lote_01.md").read_text(encoding="utf-8")
    assert f"### ID: {A}" in dossie_a and "formato A" in dossie_a
    assert "Author: Fabio Akita" in dossie_a
    assert "Corpo antigo da página." in dossie_a
    assert C not in dossie_a
    dossie_b = (tmp_path / "dossies" / "B_lote_01.md").read_text(encoding="utf-8")
    assert "formato B" in dossie_b and "Resumo curto de outra pessoa." in dossie_b
    assert "Tags: x, y" in dossie_b
    indice = json.loads((tmp_path / "indice.json").read_text(encoding="utf-8"))
    assert [(i["lote"], i["ids"]) for i in indice] == [
        ("A_lote_01.md", [A]),
        ("B_lote_01.md", [B]),
    ]


def test_montar_pendentes_divide_em_lotes_por_data(tmp_path, cliente, monkeypatch):
    extras = {f"9999999{n}-0000-0000-0000-000000000000": pagina_sem_sinopse() for n in range(3)}
    cliente.paginas.update(extras)
    linhas = [
        linha(id_, f"Obra {n}", **{"Data de lançamento": f"201{n}-01-01"})
        for n, id_ in enumerate(extras)
    ]
    monkeypatch.setattr(svc.conteudo, "listar_linhas", lambda *a, **k: linhas)

    resultado = svc.montar_pendentes("db", tmp_path, cliente=cliente, lote=2)

    assert resultado["lotes"] == ["A_lote_01.md", "A_lote_02.md"]
    primeiro = (tmp_path / "dossies" / "A_lote_01.md").read_text(encoding="utf-8")
    assert primeiro.index("Obra 0") < primeiro.index("Obra 1")
    assert "Obra 2" not in primeiro


def test_montar_pendentes_grava_o_que_leu_e_avisa_do_que_falhou(tmp_path, cliente, monkeypatch):
    linhas = [linha(A, "Obra A"), linha(B, "Obra B")]
    monkeypatch.setattr(svc.conteudo, "listar_linhas", lambda *a, **k: linhas)
    cliente.com_erro = {B}

    with pytest.raises(LoteIncompletoError) as erro:
        svc.montar_pendentes("db", tmp_path, cliente=cliente)

    assert erro.value.etapa == "ler corpos"
    assert (tmp_path / "dossies" / "A_lote_01.md").exists()
    assert not (tmp_path / "dossies" / "B_lote_01.md").exists()


def test_montar_pendentes_recusa_blog_sem_base_url_e_lote_invalido(tmp_path, cliente):
    with pytest.raises(ValueError, match="--base-url"):
        svc.montar_pendentes("db", tmp_path, cliente=cliente, repo_blog=tmp_path)
    with pytest.raises(ValueError, match="lote"):
        svc.montar_pendentes("db", tmp_path, cliente=cliente, lote=0)


def test_dossie_de_post_usa_o_texto_do_blog_e_nao_o_corpo_da_pagina():
    post = SimpleNamespace(
        corpo=(
            "## Introdução\n\nVeja [um link](http://x.dev) e ![img](a.png).\n\n"
            "```py\ncodigo()\n```\n\n{{< youtube id=abcdef123456 >}}\n\n## Conclusão\n\nFim."
        ),
        tags=["ruby"],
        descricao="Uma descrição.",
    )
    classificacao = svc.Classificacao(
        linha=linha(A, "Post"),
        situacao=dom.SEM_SINOPSE,
        corpo="Corpo da página que não deve entrar.",
    )

    dossie = svc.montar_dossie(classificacao, post=post)

    assert "Tags do autor: ruby" in dossie
    assert "Descrição do autor: Uma descrição." in dossie
    assert "Seções: Introdução | Conclusão" in dossie
    assert "Veja um link e" in dossie  # o link virou só o texto
    assert "http://x.dev" not in dossie and "codigo()" not in dossie
    assert "[trecho de código]" in dossie
    assert "Corpo da página que não deve entrar." not in dossie
