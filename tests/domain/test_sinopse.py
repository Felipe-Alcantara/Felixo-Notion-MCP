"""Regras puras das sinopses: o portão de formato e a leitura da seção ``## Sinopse``."""

from __future__ import annotations

from typing import Any

import pytest

from felixo_notion_mcp.domain import sinopse as dom


def arquivo_a(
    palavras: int = 80, *, autor: str = "Fabio Akita", quando: str = "11 de março de 2013"
) -> str:
    paragrafo = f"Obra de {autor} publicada em 2013. " + " ".join(["texto"] * palavras)
    return (
        f"## Sinopse\n\n{paragrafo}\n\n"
        f"- **Quando:** {quando}.\n"
        f"- **Autor:** {autor} é programador.\n"
    )


COMPLEMENTO = (
    "- **Quando:** 1º de novembro de 2016, pela Verus.\n"
    "- **Autor:** Eduardo Spohr é escritor.\n"
    "- **Contexto:** Obra de apoio à Tetralogia Angélica.\n"
)


def bloco(tipo: str, texto: str, id_: str = "b") -> dict[str, Any]:
    return {"id": id_, "type": tipo, tipo: {"rich_text": [{"plain_text": texto}]}}


def test_arquivo_a_correto_passa_no_portao():
    assert dom.problemas_da_sinopse(arquivo_a(), ano="2013", autor="Fabio Akita") == []


def test_paragrafo_curto_ou_longo_demais_e_recusado():
    curto = dom.problemas_da_sinopse(arquivo_a(palavras=10))
    longo = dom.problemas_da_sinopse(arquivo_a(palavras=160))
    assert any("parágrafo com" in p for p in curto)
    assert any("parágrafo com" in p for p in longo)
    # A margem em volta de 70–120 é aceita: contar palavras não é exato.
    assert dom.problemas_da_sinopse(arquivo_a(palavras=60)) == []
    assert dom.problemas_da_sinopse(arquivo_a(palavras=125)) == []


def test_formato_a_exige_titulo_unico_e_as_linhas_quando_e_autor():
    sem_titulo = "Parágrafo qualquer.\n\n- **Quando:** hoje.\n- **Autor:** Alguém.\n"
    assert any("não começa com '## Sinopse'" in p for p in dom.problemas_da_sinopse(sem_titulo))
    dois = arquivo_a() + "\n## Outro\n"
    assert "deve ter exatamente um título" in dom.problemas_da_sinopse(dois)
    sem_linhas = arquivo_a().split("- **Quando:**")[0]
    problemas = dom.problemas_da_sinopse(sem_linhas)
    assert "falta a linha Quando" in problemas
    assert "falta a linha Autor" in problemas


def test_links_marcacao_e_cerca_de_codigo_sao_recusados():
    for intruso in ("veja https://x.dev", "use <b>", "```py\nx\n```"):
        assert "contém <, >, cerca de código ou link" in dom.problemas_da_sinopse(
            arquivo_a() + intruso
        )


def test_ano_e_sobrenome_do_autor_precisam_aparecer():
    problemas = dom.problemas_da_sinopse(arquivo_a(), ano="1999", autor="Eduardo Spohr")
    assert "o ano 1999 não aparece no texto" in problemas
    assert "autor 'Eduardo Spohr' não aparece" in problemas


def test_autor_comite_nao_tem_sobrenome_e_passa_com_uma_sigla():
    comite = "ISO/IEC JTC1/SC22/WG14 international standardization working group"
    citado = arquivo_a(autor="O comitê WG14")
    assert dom.problemas_da_sinopse(citado, ano="2013", autor=comite) == []
    assert dom.problemas_da_sinopse(arquivo_a(), autor=comite) == [f"autor '{comite}' não aparece"]
    # Pessoa escrita em maiúsculas continua exigindo o sobrenome, e não qualquer parte do nome.
    assert dom.problemas_da_sinopse(arquivo_a(autor="ROBERT"), autor="ROBERT FISHER") == [
        "autor 'ROBERT FISHER' não aparece"
    ]


def test_marcador_de_pendencia_pega_todo_em_maiusculas_mas_nao_a_palavra_todo():
    assert "marcador de pendência" in dom.problemas_da_sinopse(arquivo_a() + "TODO revisar")
    assert "marcador de pendência" in dom.problemas_da_sinopse(arquivo_a() + "Lorem Ipsum")
    assert "marcador de pendência" not in dom.problemas_da_sinopse(arquivo_a() + "todo o livro")


def test_complemento_formato_b_nao_pode_ter_titulo_nem_paragrafo_obrigatorio():
    assert (
        dom.problemas_da_sinopse(COMPLEMENTO, formato=dom.FORMATO_B, ano="2016", autor="Spohr")
        == []
    )
    com_titulo = "## Sinopse\n\n" + COMPLEMENTO
    assert "o complemento (formato B) não pode ter título" in dom.problemas_da_sinopse(
        com_titulo, formato=dom.FORMATO_B
    )


def test_formato_desconhecido_levanta_erro_claro():
    with pytest.raises(ValueError, match="formato desconhecido"):
        dom.problemas_da_sinopse("x", formato="C")


def test_secao_vai_do_titulo_ate_o_proximo_titulo_ou_divisor():
    blocos = [
        bloco("paragraph", "antes", "p0"),
        bloco("heading_2", "Sinopse", "h"),
        bloco("paragraph", "texto", "p1"),
        bloco("bulleted_list_item", "Quando: hoje", "li"),
        bloco("heading_2", "Detalhes", "h2"),
        bloco("paragraph", "depois", "p2"),
    ]
    assert [b["id"] for b in dom.secao_sinopse(blocos)] == ["h", "p1", "li"]
    com_divisor = blocos[:4] + [bloco("divider", "", "d")] + blocos[4:]
    assert [b["id"] for b in dom.secao_sinopse(com_divisor)] == ["h", "p1", "li"]


def test_titulo_precisa_ser_exatamente_sinopse():
    assert dom.secao_sinopse([bloco("heading_2", "Sinopse da edição")]) == []
    assert dom.secao_sinopse([bloco("heading_3", "Sinopse")]) == []
    assert dom.secao_sinopse([bloco("paragraph", "## Sinopse")]) == []


def test_situacao_diz_o_que_falta_na_pagina():
    assert dom.situacao([bloco("paragraph", "corpo qualquer")]) == dom.SEM_SINOPSE
    curta = [bloco("heading_2", "Sinopse"), bloco("paragraph", "Resumo curto de outra pessoa.")]
    assert dom.situacao(curta) == dom.SINOPSE_CURTA
    completa = curta + [bloco("bulleted_list_item", "Quando: 2013")]
    assert dom.situacao(completa) == dom.COMPLETA
    # "Quando:" depois da próxima seção não conta para a Sinopse.
    fora = curta + [bloco("heading_2", "Notas"), bloco("paragraph", "Quando: 2013")]
    assert dom.situacao(fora) == dom.SINOPSE_CURTA
