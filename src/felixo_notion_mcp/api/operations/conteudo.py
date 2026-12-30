"""Operações sobre páginas: buscar, ler, escrever, mover, anexar e dar aparência."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import (
    exigir_confirmacao,
    markdown_obrigatorio,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import Contexto, Efeito, operacao


@operacao(Efeito.LEITURA, cli="buscar", antigo="notion.search")
def buscar(contexto: Contexto, query: str | None = None) -> list[dict[str, str]]:
    """Pesquisa paginas e databases visiveis a integracao no Notion.

    Ferramenta de leitura (read) — nao modifica dados.

    Args:
        query: Texto para casar com o titulo. Se omitido, lista tudo o que e
               visivel a integracao.

    Returns:
        Lista de itens com id, tipo (page/database), titulo e url.
    """

    from felixo_notion_mcp.services import conteudo as svc

    return svc.buscar(texto_opcional(query), cliente=contexto.cliente)


@operacao(Efeito.LEITURA, cli="conteudo", antigo="notion.read_page_content")
def conteudo(contexto: Contexto, page_id: str) -> dict[str, str]:
    """Le uma pagina completa do Notion: propriedades PRIMEIRO, depois o corpo.

    Ferramenta de leitura (read) — nao modifica dados. Propriedades e corpo sao
    partes da MESMA pagina; comece a leitura pelas ``propriedades`` (ha paginas
    com mais informacao nas colunas do que no corpo) e so entao leia o
    ``markdown``. Se o resultado indicar ``tipo: database``, o alvo e um
    database: trabalhe nas LINHAS (localize a certa e atualize-a) em vez de
    escrever blocos soltos abaixo dele.

    Args:
        page_id: ID da pagina cujo conteudo sera lido.

    Returns:
        Um dict com ``id``, ``tipo``, ``propriedades`` (coluna -> valor
        preenchido) e ``markdown`` (vazio se a pagina nao tiver corpo); para
        databases, ``linhas`` no lugar de ``propriedades``.
    """

    from felixo_notion_mcp.services import conteudo as svc

    page_id_normalizado = texto_obrigatorio(page_id, "page_id")
    resultado = svc.ler_pagina_ou_database(page_id_normalizado, cliente=contexto.cliente)
    if resultado["tipo"] == "database":
        # Borda acrescenta o aviso voltado a quem consome o MCP.
        resultado["aviso"] = "Isto e um database: use linhas."
    return resultado


@operacao(Efeito.CRIACAO, cli="escrever", antigo="notion.append_content")
def escrever(contexto: Contexto, page_id: str, markdown: str) -> dict[str, Any]:
    """Anexa conteudo (em Markdown) ao final de uma pagina do Notion.

    Ferramenta de escrita (write) — requer confirmacao do usuario.

    Args:
        page_id: ID da pagina que recebera o conteudo.
        markdown: Texto em Markdown a anexar (titulos, listas, codigo, etc.).

    Returns:
        Um dict com ``id``, ``blocos_anexados`` (quantidade de blocos criados) e
        ``blocos_criados`` (``id`` e ``tipo`` de cada bloco de topo).
    """

    from felixo_notion_mcp.services import conteudo as svc

    page_id_normalizado = texto_obrigatorio(page_id, "page_id")
    conteudo = markdown_obrigatorio(markdown, "markdown")
    escrita = svc.escrever_conteudo(
        page_id_normalizado, conteudo, cliente=contexto.cliente
    )
    return {
        "id": page_id_normalizado,
        "blocos_anexados": escrita.anexados,
        "blocos_criados": [vars(bloco) for bloco in escrita.criados],
    }


@operacao(Efeito.ALTERACAO, cli="editar-bloco", antigo="notion.edit_block")
def editar_bloco(contexto: Contexto, block_id: str, markdown: str) -> dict[str, Any]:
    """Substitui o texto de um bloco existente por uma linha de Markdown.

    Ferramenta de escrita idempotente — requer confirmacao do usuario.

    O bloco e lido antes: texto sem prefixo mantem o tipo atual, e num bloco de
    codigo o texto inteiro e o codigo, com o recuo inicial. "5. ", "- " e "> "
    de outro tipo sao o comeco do texto ("5. Desligar" num titulo grava o titulo
    "5. Desligar"). Os demais prefixos de outro tipo, varias linhas (fora de
    codigo) e texto que perderia mencao, equacao, sublinhado ou cor sao
    recusados antes de gravar; num bloco desses, use ``trocar_trecho``.

    Args:
        block_id: ID do bloco a editar.
        markdown: Nova linha de conteudo, em Markdown.

    Returns:
        Um dict com ``id`` e ``editado`` (True).
    """

    from felixo_notion_mcp.services import conteudo as svc

    block_id_normalizado = texto_obrigatorio(block_id, "block_id")
    conteudo = markdown_obrigatorio(markdown, "markdown")
    svc.editar_bloco(
        block_id_normalizado,
        conteudo,
        conferir_atual=True,
        cliente=contexto.cliente,
    )
    return {"id": block_id_normalizado, "editado": True}


# Repetir pode trocar de novo ("a" por "aa"): por isso nao leva a anotacao de idempotente.
@operacao(Efeito.CRIACAO, cli="editar-bloco", antigo="notion.replace_text")
def trocar_trecho(
    contexto: Contexto, block_id: str, antigo: str, novo: str, todas: bool = False
) -> dict[str, Any]:
    """Troca um trecho do texto de um bloco e preserva o resto.

    Ferramenta de escrita (write) — requer confirmacao do usuario.

    Mencoes, equacoes, links, cores e sublinhado ficam como estavam: e o caminho
    para os blocos que ``editar_bloco`` recusa. O trecho e texto puro, nao
    Markdown, e precisa caber dentro de uma formatacao so.

    Args:
        block_id: ID do bloco.
        antigo: Trecho a procurar, como aparece na pagina.
        novo: Texto que entra no lugar; vazio apaga o trecho.
        todas: Troca todas as ocorrencias; sem isso, mais de uma e recusada.

    Returns:
        Um dict com ``id``, ``editado`` (True), ``ocorrencias`` (quantas foram
        trocadas) e ``markdown`` (o bloco como ficou).
    """

    from felixo_notion_mcp.services import conteudo as svc

    troca = svc.trocar_trecho(
        texto_obrigatorio(block_id, "block_id"),
        antigo,
        novo,
        todas=todas,
        cliente=contexto.cliente,
    )
    return {
        "id": troca.id,
        "editado": True,
        "ocorrencias": troca.ocorrencias,
        "markdown": troca.markdown,
    }


@operacao(Efeito.DESTRUTIVA, cli="apagar-bloco", antigo="notion.delete_block")
def apagar_bloco(
    contexto: Contexto, block_id: str, confirmar: bool = False
) -> dict[str, Any]:
    """Apaga (arquiva) um bloco do Notion. DESTRUTIVO — requer confirmacao.

    A anotacao ``destructiveHint`` sinaliza ao cliente que esta operacao remove
    conteudo; o cliente so deve executa-la apos confirmacao explicita do usuario.

    Args:
        block_id: ID do bloco a apagar.
        confirmar: Tem de ser verdadeiro; sem ele nada e apagado.

    Returns:
        Um dict com ``id`` e ``apagado`` (True).
    """

    from felixo_notion_mcp.services import conteudo as svc

    block_id_normalizado = texto_obrigatorio(block_id, "block_id")
    exigir_confirmacao(confirmar, f"Isto manda o bloco {block_id_normalizado} para a lixeira.")
    svc.excluir_bloco(block_id_normalizado, cliente=contexto.cliente)
    return {"id": block_id_normalizado, "apagado": True}


@operacao(Efeito.ALTERACAO, cli="mover-pagina", antigo="notion.move_page")
def mover_pagina(
    contexto: Contexto, page_id: str, novo_pai_id: str, tipo_pai: str = "page_id"
) -> dict[str, Any]:
    """Move (re-parenteia) uma pagina para outra pagina ou database.

    Ferramenta de escrita idempotente — requer confirmacao do usuario.
    ATENCAO: mover uma pagina que CONTEM databases e aceito pela API mas
    silenciosamente ignorado; nesse caso use mover_database em cada
    database e descarte a pagina vazia.

    Args:
        page_id: ID da pagina a mover.
        novo_pai_id: ID do novo pai.
        tipo_pai: ``"page_id"`` (padrao) ou ``"database_id"``.

    Returns:
        Um dict com ``id``, ``novo_pai`` e ``tipo_pai``.
    """

    pagina = texto_obrigatorio(page_id, "page_id")
    destino = texto_obrigatorio(novo_pai_id, "novo_pai_id")
    contexto.cliente.mover_pagina(pagina, destino, tipo_pai=tipo_pai)
    return {"id": pagina, "novo_pai": destino, "tipo_pai": tipo_pai}


@operacao(Efeito.CRIACAO, cli="anexar-arquivo", antigo="notion.upload_file")
def anexar_arquivo(
    contexto: Contexto,
    page_id: str,
    caminho: str,
    propriedade: str = "Arquivos e mídia",
    substituir: bool = False,
) -> dict[str, Any]:
    """Sobe um arquivo local e anexa numa propriedade de arquivos.

    Aceita ate 20 MB, ou 5 MB no plano gratuito do Notion.

    Ferramenta de escrita (write) — requer confirmacao do usuario. Por padrao
    o anexo e acrescentado aos existentes, sem apagar nada.

    Args:
        page_id: Linha de database que recebe o anexo.
        caminho: Arquivo local a subir.
        propriedade: Nome da propriedade de arquivos (padrao: "Arquivos e mídia").
        substituir: Troca os anexos existentes em vez de acrescentar.

    Returns:
        Um dict com ``upload_id``, ``arquivo`` e ``total_anexos``.
    """

    from felixo_notion_mcp.services import anexos as svc

    return svc.anexar_arquivo(
        texto_obrigatorio(page_id, "page_id"),
        texto_obrigatorio(caminho, "caminho"),
        propriedade=texto_opcional(propriedade) or "Arquivos e mídia",
        substituir=substituir,
        cliente=contexto.cliente,
    )


@operacao(Efeito.ALTERACAO, cli="aparencia", antigo="notion.set_page_appearance")
def aparencia(
    contexto: Contexto,
    page_id: str,
    icone: str | None = None,
    capa: str | None = None,
    substituir: bool = False,
) -> dict[str, Any]:
    """Define o ícone e/ou a capa de uma página (emoji, URL ou imagem local).

    Ferramenta de escrita — requer confirmação do usuário. Ícone ou capa que a página
    já tem são mantidos, a não ser com ``substituir``. Imagem local acima do limite
    de upload sobe comprimida.
    """

    from felixo_notion_mcp.services import aparencia as svc

    return svc.definir_aparencia(
        texto_obrigatorio(page_id, "page_id"),
        icone=texto_opcional(icone),
        capa=texto_opcional(capa),
        substituir=substituir,
        cliente=contexto.cliente,
    )
