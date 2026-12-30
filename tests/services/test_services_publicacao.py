"""Importar um artigo do Notion e registrar a publicação dele."""

from __future__ import annotations

import pytest
import responses

from felixo_notion_mcp.integrations.downloads import DownloadErro
from felixo_notion_mcp.services import publicacao as svc

POST = "https://blog.exemplo.com/posts/x/"
FOTO = "https://s3.exemplo.com/img.png?assinatura=x"


def _paragrafo(texto):
    return {"type": "paragraph", "paragraph": {"rich_text": [{"plain_text": texto}]}}


def _imagem(url):
    corpo = {"type": "file", "file": {"url": url}, "caption": [{"plain_text": "foto"}]}
    return {"type": "image", "image": corpo}


def _opcoes(*nomes, tipo="select"):
    return {"type": tipo, tipo: {"options": [{"name": n} for n in nomes]}}


class ClienteFalso:
    def __init__(self, *, blocos=(), schema=None, valores=None, pai=None):
        self.blocos = list(blocos)
        self.schema = schema or {}
        self.valores = valores or {}
        self.pai = pai or {"type": "database_id", "database_id": "db1"}
        self.gravados = []

    def obter_pagina(self, page_id):
        titulo = {"type": "title", "title": [{"plain_text": "Título do artigo"}]}
        propriedades = {"Nome": titulo, **self.valores}
        return {"id": page_id, "parent": self.pai, "properties": propriedades}

    def ler_blocos(self, block_id, buscar_todos=False, recursivo=False):
        assert buscar_todos and recursivo
        return self.blocos

    def get_database(self, database_id):
        assert database_id == "db1"
        return {"properties": self.schema}

    def atualizar_pagina(self, page_id, propriedades):
        self.gravados.append((page_id, propriedades))


# -- importar_artigo ------------------------------------------------------------------------


def test_sem_pasta_devolve_as_urls_e_avisa_que_expiram():
    cliente = ClienteFalso(blocos=[_paragrafo("Oi"), _imagem(FOTO)])

    artigo = svc.importar_artigo("p1", cliente=cliente)

    assert artigo == {
        "id": "p1",
        "titulo": "Título do artigo",
        "markdown": f"Oi\n\n![foto]({FOTO})",
        "imagens": [{"url": FOTO, "alt": "foto"}],
        "avisos": [svc.AVISO_IMAGENS],
    }


@responses.activate
def test_com_pasta_baixa_cada_imagem_e_aponta_o_markdown_para_ela(tmp_path):
    outra = "https://s3.exemplo.com/sem-extensao"
    responses.add(responses.GET, FOTO, body=b"foto")
    responses.add(responses.GET, outra, body=b"outra")
    pasta = tmp_path / "meu-post"
    pasta.mkdir()
    # Sobra de uma importação anterior: a imagem nova não pode reaproveitá-la.
    (pasta / "notion-p1-01.png").write_bytes(b"antiga")
    cliente = ClienteFalso(blocos=[_imagem(FOTO), _imagem(outra), _imagem(FOTO)])

    artigo = svc.importar_artigo("p1", cliente=cliente, pasta_imagens=pasta)

    assert artigo["markdown"] == (
        "![foto](./meu-post/notion-p1-01.png)\n\n"
        "![foto](./meu-post/notion-p1-02.png)\n\n"
        "![foto](./meu-post/notion-p1-01.png)"
    )
    assert (pasta / "notion-p1-01.png").read_bytes() == b"foto"
    assert (pasta / "notion-p1-02.png").read_bytes() == b"outra"
    assert [i["arquivo"] for i in artigo["imagens"]] == [
        "./meu-post/notion-p1-01.png",
        "./meu-post/notion-p1-02.png",
        "./meu-post/notion-p1-01.png",
    ]
    assert artigo["avisos"] == []
    assert len(responses.calls) == 2


@responses.activate
def test_imagem_que_expirou_e_erro_e_guarda_a_copia_antiga(tmp_path, monkeypatch):
    monkeypatch.setattr("felixo_notion_mcp.integrations.downloads.time.sleep", lambda _s: None)
    responses.add(responses.GET, FOTO, status=403)
    (tmp_path / "notion-p1-01.png").write_bytes(b"antiga")

    with pytest.raises(DownloadErro, match="403"):
        svc.importar_artigo(
            "p1", cliente=ClienteFalso(blocos=[_imagem(FOTO)]), pasta_imagens=tmp_path
        )

    assert (tmp_path / "notion-p1-01.png").read_bytes() == b"antiga"


@responses.activate
def test_dois_artigos_na_mesma_pasta_nao_se_sobrescrevem(tmp_path):
    outra = "https://s3.exemplo.com/outra.png"
    responses.add(responses.GET, FOTO, body=b"do primeiro")
    responses.add(responses.GET, outra, body=b"do segundo")
    paginas = {
        "3e691f95-497e-816b-b57e-e8ae6be6d500": FOTO,
        "3e691f95-497e-816b-b57e-e8ae6be6d511": outra,
    }

    arquivos = [
        svc.importar_artigo(
            pagina, cliente=ClienteFalso(blocos=[_imagem(url)]), pasta_imagens=tmp_path
        )["imagens"][0]["arquivo"]
        for pagina, url in paginas.items()
    ]

    nomes = [arquivo.rsplit("/", 1)[1] for arquivo in arquivos]
    assert [(tmp_path / nome).read_bytes() for nome in nomes] == [b"do primeiro", b"do segundo"]


def test_artigo_sem_imagem_nao_cria_a_pasta(tmp_path):
    pasta = tmp_path / "x"

    artigo = svc.importar_artigo(
        "p1", cliente=ClienteFalso(blocos=[_paragrafo("Oi")]), pasta_imagens=pasta
    )

    assert (artigo["markdown"], artigo["imagens"], artigo["avisos"]) == ("Oi", [], [])
    assert not pasta.exists()


# -- registrar_publicacao -------------------------------------------------------------------


def test_grava_url_e_status_numa_escrita_so():
    schema = {
        "Arquivo no GitHub": {"type": "url"},
        "Formato": _opcoes("Artigo", "Vídeo"),
        "Etapa": _opcoes("Ideia", "Publicado"),
        "URL publicada": {"type": "url"},
    }
    cliente = ClienteFalso(schema=schema)

    resultado = svc.registrar_publicacao("p1", f" {POST} ", cliente=cliente)

    assert cliente.gravados == [
        ("p1", {"URL publicada": {"url": POST}, "Etapa": {"select": {"name": "Publicado"}}})
    ]
    assert resultado == {
        "id": "p1",
        "coluna_url": "URL publicada",
        "coluna_status": "Etapa",
        "status": "Publicado",
        "avisos": [],
    }


def test_status_do_tipo_status_usa_o_formato_dele():
    cliente = ClienteFalso(schema={"Status": _opcoes("Publicado", tipo="status")})

    svc.registrar_publicacao("p1", POST, cliente=cliente)

    assert cliente.gravados == [("p1", {"Status": {"status": {"name": "Publicado"}}})]


def test_sem_certeza_avisa_e_nao_grava():
    schema = {
        "Arquivo": {"type": "url"},
        "Referência": {"type": "url"},
        "Formato": _opcoes("Artigo"),
        "Etapa": _opcoes("Ideia", "A publicar"),
    }
    cliente = ClienteFalso(schema=schema)

    resultado = svc.registrar_publicacao("p1", POST, cliente=cliente)

    assert cliente.gravados == []
    assert (resultado["coluna_url"], resultado["coluna_status"], resultado["status"]) == (
        None,
        None,
        None,
    )
    aviso_url, aviso_status = resultado["avisos"]
    assert "URL não foi gravada" in aviso_url
    assert "'Formato', 'Etapa'" in aviso_status


def test_database_sem_coluna_de_status_avisa():
    resultado = svc.registrar_publicacao("p1", POST, cliente=ClienteFalso(schema={}))

    assert "não tem coluna de status" in resultado["avisos"][1]


@pytest.mark.parametrize(
    ("coluna", "gravada"), [("Referência", None), ("URL publicada", "URL publicada")]
)
def test_link_que_ja_existe_so_e_trocado_na_coluna_da_publicacao(coluna, gravada):
    cliente = ClienteFalso(
        schema={coluna: {"type": "url"}},
        valores={coluna: {"type": "url", "url": "https://outro.exemplo.com"}},
    )

    resultado = svc.registrar_publicacao("p1", POST, cliente=cliente)

    assert resultado["coluna_url"] == gravada
    assert bool(cliente.gravados) is bool(gravada)


def test_recusa_url_invalida_e_pagina_fora_de_database():
    with pytest.raises(ValueError, match="http"):
        svc.registrar_publicacao("p1", "posts/x", cliente=ClienteFalso())
    solta = ClienteFalso(pai={"type": "page_id", "page_id": "pai"})
    with pytest.raises(ValueError, match="não é linha de um database"):
        svc.registrar_publicacao("p1", POST, cliente=solta)
