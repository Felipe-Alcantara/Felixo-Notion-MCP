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
def conteudo(contexto: Contexto, page_id: str) -> dict[str, Any]:
    """Lê uma página completa: propriedades PRIMEIRO, depois o corpo em Markdown.

    Propriedades e corpo são partes da MESMA página; há páginas com mais informação nas colunas
    do que no corpo. Se vier ``tipo: database`` ou ``databases_dentro``, o conteúdo de verdade
    são as LINHAS: localize a certa e trabalhe nela, em vez de escrever blocos soltos abaixo da
    tabela.

    Args:
        page_id: ID da página (ou do database) a ler.

    Returns:
        Um dict com ``id``, ``tipo``, ``propriedades`` (coluna -> valor preenchido) e
        ``markdown`` (vazio se não houver corpo); para databases, ``linhas`` no lugar de
        ``propriedades``. ``databases_dentro`` e ``aviso`` só vêm quando há o que avisar.
    """

    from felixo_notion_mcp.services import conteudo as svc

    alvo = texto_obrigatorio(page_id, "page_id")
    resultado = svc.ler_pagina_ou_database(alvo, cliente=contexto.cliente)
    if resultado["tipo"] == "database":
        resultado["aviso"] = (
            "Isto é um database: o conteúdo são as linhas, não blocos. "
            "Use 'linhas' para listá-las (já incluídas em 'linhas' abaixo)."
        )
        return resultado

    # Página comum: pode ainda assim ser a CASA de uma database. Quem lê precisa
    # descobrir isso agora, na leitura, e não depois de escrever no lugar errado.
    dentro = [
        {"id": database_id, "titulo": titulo or "(sem título)"}
        for database_id, titulo in svc.databases_da_pagina(alvo, cliente=contexto.cliente)
    ]
    if dentro:
        listagem = "; ".join(f"{d['titulo']} ({d['id']})" for d in dentro)
        resultado["databases_dentro"] = dentro
        resultado["aviso"] = (
            f"ATENÇÃO: esta página CONTÉM database(s) — {listagem}. "
            "O conteúdo de verdade são as LINHAS delas, não o corpo desta página. "
            "Use 'linhas <database_id>' para listar e trabalhe na linha certa. "
            "'escrever' aqui é recusado por padrão, porque criaria um bloco solto "
            "abaixo da tabela."
        )
    return resultado


def limpeza_dict(limpeza: Any) -> dict[str, Any]:
    """O que uma limpeza apagou e manteve; ``restaurar-bloco`` desfaz pelos IDs."""

    return {
        "blocos_apagados": limpeza.apagados,
        "blocos_apagados_ids": [
            {"id": bloco_id, "tipo": tipo} for bloco_id, tipo in limpeza.apagados_ids
        ],
        "blocos_preservados": [
            {"id": bloco_id, "tipo": tipo, "motivo": limpeza.motivos.get(bloco_id, "")}
            for bloco_id, tipo in limpeza.preservados
        ],
    }


@operacao(Efeito.CRIACAO, cli="escrever", antigo="notion.append_content")
def escrever(
    contexto: Contexto,
    page_id: str,
    markdown: str,
    apos: str | None = None,
    inicio: bool = False,
    mesmo_com_database: bool = False,
) -> dict[str, Any]:
    """Acrescenta conteúdo (em Markdown) a uma página, no fim dela ou num ponto escolhido.

    Ferramenta de escrita — requer confirmação do usuário. Não apaga nada.

    Args:
        page_id: ID da página que recebe o conteúdo.
        markdown: Texto em Markdown (títulos, listas, código, etc.). O recuo é conteúdo.
        apos: ID do bloco depois do qual o conteúdo entra.
        inicio: Põe o conteúdo no começo da página.
        mesmo_com_database: Escreve mesmo que a página contenha um database. Quase nunca é o
            que se quer: o conteúdo dela são as linhas.

    Returns:
        Um dict com ``id``, ``blocos_anexados`` (quantidade), ``blocos_criados`` (``id`` e
        ``tipo`` de cada bloco de topo) e ``posicao``.
    """

    from felixo_notion_mcp.services import conteudo as svc

    alvo = texto_obrigatorio(page_id, "page_id")
    ancora = texto_opcional(apos)
    escrita = svc.escrever_conteudo(
        alvo,
        markdown_obrigatorio(markdown, "markdown"),
        mesmo_com_database=mesmo_com_database,
        apos_bloco_id=ancora,
        inicio=inicio,
        cliente=contexto.cliente,
    )
    return {
        "id": alvo,
        "blocos_anexados": escrita.anexados,
        "blocos_criados": [vars(bloco) for bloco in escrita.criados],
        "posicao": {"tipo": "apos_bloco", "bloco_id": ancora}
        if ancora
        else {"tipo": "inicio" if inicio else "fim"},
    }


@operacao(Efeito.DESTRUTIVA, cli="escrever")
def substituir_conteudo(
    contexto: Contexto,
    page_id: str,
    markdown: str,
    apagar_tudo: bool = False,
    mesmo_com_database: bool = False,
    confirmar: bool = False,
) -> dict[str, Any]:
    """Troca o corpo inteiro de uma página. DESTRUTIVO — requer confirmação.

    Para mudar um trecho, use ``trocar_trecho`` ou ``editar_bloco``. Imagem, arquivo, subpágina
    e outros blocos que não se recriam a partir de Markdown ficam, e o texto novo entra depois
    deles; ``blocos_preservados`` diz o motivo de cada um.

    Args:
        page_id: ID da página.
        markdown: O corpo novo.
        apagar_tudo: Apaga também os blocos que não se recriam.
        mesmo_com_database: Aceita uma página que contém um database.
        confirmar: Tem de ser verdadeiro; sem ele nada muda.

    Returns:
        O que ``escrever`` devolve, mais ``blocos_apagados``, ``blocos_apagados_ids`` e
        ``blocos_preservados``.
    """

    from felixo_notion_mcp.services import conteudo as svc

    alvo = texto_obrigatorio(page_id, "page_id")
    novo = markdown_obrigatorio(markdown, "markdown")
    exigir_confirmacao(confirmar, f"Isto troca o corpo inteiro da página {alvo}.")
    escrita = svc.escrever_conteudo(
        alvo,
        novo,
        substituir=True,
        apagar_nao_recriaveis=apagar_tudo,
        mesmo_com_database=mesmo_com_database,
        cliente=contexto.cliente,
    )
    return {
        "id": alvo,
        "blocos_anexados": escrita.anexados,
        "blocos_criados": [vars(bloco) for bloco in escrita.criados],
        "posicao": {"tipo": "fim"},
        **limpeza_dict(escrita.limpeza),
    }


@operacao(Efeito.ALTERACAO, cli="editar-bloco", antigo="notion.edit_block")
def editar_bloco(
    contexto: Contexto,
    block_id: str,
    markdown: str,
    aceitar_perda_de_formatacao: bool = False,
) -> dict[str, Any]:
    """Substitui o texto de um bloco existente por uma linha de Markdown.

    Ferramenta de escrita idempotente — requer confirmação do usuário.

    O bloco é lido antes: texto sem prefixo mantém o tipo atual, e num bloco de código o texto
    inteiro é o código, com o recuo inicial. "5. ", "- " e "> " de outro tipo são o começo do
    texto ("5. Desligar" num título grava o título "5. Desligar"). Os demais prefixos de outro
    tipo, várias linhas (fora de código) e texto que perderia menção, equação, sublinhado ou cor
    são recusados antes de gravar; num bloco desses, use ``trocar_trecho``.

    Args:
        block_id: ID do bloco a editar.
        markdown: Nova linha de conteúdo, em Markdown.
        aceitar_perda_de_formatacao: Grava mesmo perdendo menção, equação, sublinhado ou cor.
            Só com o aval do usuário para aquela perda.

    Returns:
        Um dict com ``id``, ``editado`` (True), ``tipo``, ``markdown`` (o bloco como ficou) e
        ``editado_em``.
    """

    from felixo_notion_mcp import blocos_para_markdown
    from felixo_notion_mcp.services import conteudo as svc

    alvo = texto_obrigatorio(block_id, "block_id")
    resposta = svc.editar_bloco(
        alvo,
        markdown_obrigatorio(markdown, "markdown"),
        conferir_atual=True,
        aceitar_perda_de_formatacao=aceitar_perda_de_formatacao,
        cliente=contexto.cliente,
    )
    # A confirmação de verdade é o ``markdown``: ``editado_em`` vem arredondado ao minuto.
    lido = resposta if isinstance(resposta, dict) and resposta.get("type") else {}
    return {
        "id": alvo,
        "editado": True,
        "tipo": str(lido.get("type") or ""),
        "markdown": blocos_para_markdown([lido]) if lido else "",
        "editado_em": str(lido.get("last_edited_time") or ""),
    }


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
        Um dict com ``id``, ``editado`` (True), ``tipo``, ``ocorrencias`` (quantas foram
        trocadas), ``markdown`` (o bloco como ficou) e ``editado_em``.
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
        "tipo": troca.tipo,
        "ocorrencias": troca.ocorrencias,
        "markdown": troca.markdown,
        "editado_em": troca.editado_em,
    }


@operacao(Efeito.DESTRUTIVA, cli="apagar-bloco", antigo="notion.delete_block")
def apagar_bloco(
    contexto: Contexto,
    block_id: str,
    forcar_tipos_arriscados: bool = False,
    confirmar: bool = False,
) -> dict[str, Any]:
    """Manda um bloco para a lixeira. DESTRUTIVO — requer confirmação.

    O bloco é lido antes. Subpágina e database levam junto tudo o que está dentro, e por isso
    são recusados sem ``forcar_tipos_arriscados``.

    Args:
        block_id: ID do bloco a apagar.
        forcar_tipos_arriscados: Aceita apagar uma subpágina ou um database inteiro.
        confirmar: Tem de ser verdadeiro; sem ele nada é apagado.

    Returns:
        Um dict com ``id``, ``apagado`` (True), ``tipo``, ``resumo`` (o texto que saiu) e
        ``tem_filhos``.
    """

    from felixo_notion_mcp.services import conteudo as svc

    alvo = texto_obrigatorio(block_id, "block_id")
    exigir_confirmacao(confirmar, f"Isto manda o bloco {alvo} para a lixeira.")
    apagado = svc.apagar_bloco_verificado(
        alvo, forcar_tipos_arriscados=forcar_tipos_arriscados, cliente=contexto.cliente
    )
    return {
        "id": apagado.id,
        "apagado": True,
        "tipo": apagado.tipo,
        "resumo": apagado.resumo,
        "tem_filhos": apagado.tem_filhos,
    }


@operacao(Efeito.ALTERACAO, cli="mover-pagina", antigo="notion.move_page")
def mover_pagina(
    contexto: Contexto,
    page_id: str,
    novo_pai_id: str,
    tipo_pai: str = "page_id",
    dry_run: bool = False,
    aceitar_perdas: bool = False,
) -> dict[str, Any]:
    """Move uma página para outra página ou database, prevendo o que muda nas colunas.

    Ferramenta de escrita idempotente — requer confirmação do usuário. Movimento que perderia o
    valor de uma coluna é recusado antes de mover, com a lista das perdas. Depois de mover, o
    pai é relido. Página que CONTÉM databases não se move por aqui (a API aceita e ignora): use
    ``mover_database`` em cada um.

    Args:
        page_id: ID da página a mover.
        novo_pai_id: ID do novo pai.
        tipo_pai: ``"page_id"`` (padrão), ``"database_id"`` ou ``"data_source_id"``.
        dry_run: Só devolve a previsão, sem mover.
        aceitar_perdas: Move mesmo perdendo valores de colunas.

    Returns:
        Um dict com ``id``, ``novo_pai``, ``tipo_pai``, ``dry_run``, a previsão das colunas
        (acrescentadas no destino, perdidas, mantidas e calculadas) e ``aviso``.
    """

    from felixo_notion_mcp.services import movimentacao as svc

    pagina = texto_obrigatorio(page_id, "page_id")
    destino = texto_obrigatorio(novo_pai_id, "novo_pai_id")
    dados = svc.mover_pagina(
        pagina,
        destino,
        tipo_pai=tipo_pai,
        dry_run=dry_run,
        aceitar_perdas=aceitar_perdas,
        cliente=contexto.cliente,
    ).para_dict()
    criadas = [c["nome"] for c in dados["colunas_acrescentadas_no_destino"]]
    if dry_run:
        aviso = "Simulação: nada foi movido."
    elif criadas:
        aviso = (
            f"Movimento conferido. O Notion criou no destino as colunas {', '.join(criadas)}; "
            "se não as quiser lá, remova-as do schema do destino."
        )
    else:
        aviso = "Movimento conferido: o pai relido é o destino pedido."
    return {"id": pagina, "novo_pai": destino, "dry_run": dry_run, **dados, "aviso": aviso}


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
