"""Operações sobre páginas: buscar, ler, escrever, mover, anexar e dar aparência."""

from __future__ import annotations

from typing import Any

from felixo_notion_mcp.api.operations.entrada import (
    exigir_confirmacao,
    markdown_obrigatorio,
    markdown_opcional,
    texto_obrigatorio,
    texto_opcional,
)
from felixo_notion_mcp.api.operations.registro import (
    Contexto,
    Disponibilidade,
    Efeito,
    operacao,
)


@operacao(Efeito.LEITURA, cli="buscar", antigo="notion.search", essencial=True)
def buscar(contexto: Contexto, query: str | None = None) -> list[dict[str, str]]:
    """Pesquisa páginas e databases visíveis à integração pelo título; sem ``query``, lista tudo.

    Returns:
        Lista de itens com id, tipo (page/database), titulo e url.
    """

    from felixo_notion_mcp.services import conteudo as svc

    return svc.buscar(texto_opcional(query), cliente=contexto.cliente)


@operacao(Efeito.LEITURA, cli="conteudo", antigo="notion.read_page_content", essencial=True)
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


@operacao(Efeito.LEITURA, cli="blocos", essencial=True)
def blocos(
    contexto: Contexto,
    page_id: str,
    contendo: str | None = None,
    completo: bool = False,
    recursivo: bool = False,
    metadados: bool = False,
) -> dict[str, Any]:
    """Lista os blocos de uma página COM o ID de cada um, para editar, inserir depois ou apagar.

    Args:
        page_id: ID da página.
        contendo: Só os blocos cujo texto contém este trecho.
        completo: Traz o Markdown inteiro de cada bloco (o ``preview`` corta em 100 caracteres).
        recursivo: Desce nos blocos com filhos, com ``nivel`` e ``pai_id``.
        metadados: Traz autores, datas e ``tem_filhos``.
    """

    from felixo_notion_mcp.services import conteudo as svc

    alvo = texto_obrigatorio(page_id, "page_id")
    lista = svc.listar_blocos(
        alvo,
        metadados=metadados,
        completo=completo,
        recursivo=recursivo,
        contendo=texto_opcional(contendo),
        cliente=contexto.cliente,
    )
    return {"id": alvo, "blocos": lista}


@operacao(Efeito.LEITURA, cli="ler-bloco")
def ler_bloco(contexto: Contexto, block_id: str) -> dict[str, Any]:
    """Lê um bloco pelo ID: Markdown inteiro com os filhos, tipo, pai e datas."""

    from felixo_notion_mcp.services import conteudo as svc

    lido: dict[str, Any] = dict(
        svc.ler_bloco(texto_obrigatorio(block_id, "block_id"), cliente=contexto.cliente)
    )
    # Subpágina e database não descem: o conteúdo deles é outra página ou são linhas.
    if lido["tipo"] == "child_page":
        lido["aviso"] = f"É uma subpágina: leia o conteúdo com 'conteudo {lido['id']}'."
    elif lido["tipo"] == "child_database":
        lido["aviso"] = f"É um database: liste as linhas com 'linhas {lido['id']}'."
    return lido


@operacao(Efeito.CRIACAO, cli="criar-subpagina", essencial=True)
def criar_subpagina(
    contexto: Contexto, pagina_pai_id: str, titulo: str, markdown: str | None = None
) -> dict[str, Any]:
    """Cria uma página dentro de outra. Para linha de database, use ``criar``."""

    from felixo_notion_mcp.services import estrutura_projeto as svc

    nome = texto_obrigatorio(titulo, "titulo")
    criada = svc.criar_subpagina(
        texto_obrigatorio(pagina_pai_id, "pagina_pai_id"),
        nome,
        markdown=markdown_opcional(markdown),
        cliente=contexto.cliente,
    )
    return {"id": criada.get("id"), "url": criada.get("url"), "titulo": nome}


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


@operacao(Efeito.CRIACAO, cli="escrever", antigo="notion.append_content", essencial=True)
def escrever(
    contexto: Contexto,
    page_id: str,
    markdown: str,
    apos: str | None = None,
    inicio: bool = False,
    mesmo_com_database: bool = False,
) -> dict[str, Any]:
    """Acrescenta conteúdo (em Markdown) a uma página, no fim dela ou num ponto escolhido.

    Não apaga nada.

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
    """Troca o corpo inteiro de uma página.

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


@operacao(Efeito.ALTERACAO, cli="editar-bloco", antigo="notion.edit_block", essencial=True)
def editar_bloco(
    contexto: Contexto,
    block_id: str,
    markdown: str,
    aceitar_perda_de_formatacao: bool = False,
) -> dict[str, Any]:
    """Substitui o texto de um bloco existente por uma linha de Markdown.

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
@operacao(Efeito.CRIACAO, cli="editar-bloco", antigo="notion.replace_text", essencial=True)
def trocar_trecho(
    contexto: Contexto, block_id: str, antigo: str, novo: str, todas: bool = False
) -> dict[str, Any]:
    """Troca um trecho do texto de um bloco e preserva o resto.

    Menções, equações, links, cores e sublinhado ficam como estavam: é o caminho para os blocos
    que ``editar_bloco`` recusa. O trecho é texto puro, não Markdown, e precisa caber dentro de
    uma formatação só.

    Args:
        block_id: ID do bloco.
        antigo: Trecho a procurar, como aparece na página.
        novo: Texto que entra no lugar; vazio apaga o trecho.
        todas: Troca todas as ocorrências; sem isso, mais de uma é recusada.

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


@operacao(Efeito.DESTRUTIVA, cli="apagar-bloco", antigo="notion.delete_block", essencial=True)
def apagar_bloco(
    contexto: Contexto,
    block_id: str,
    forcar_tipos_arriscados: bool = False,
    confirmar: bool = False,
) -> dict[str, Any]:
    """Manda um bloco para a lixeira.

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


@operacao(Efeito.DESTRUTIVA, cli="limpar")
def limpar(
    contexto: Contexto, page_id: str, apagar_tudo: bool = False, confirmar: bool = False
) -> dict[str, Any]:
    """Apaga de uma vez o corpo de uma página.

    O que não se recria a partir de Markdown (imagem, arquivo, subpágina, database...) fica, com
    o motivo em ``blocos_preservados``; ``apagar_tudo`` leva também esses. Para desfazer, passe
    ``blocos_apagados_ids`` a ``restaurar_bloco``. Sem ``confirmar``, nada muda.
    """

    from felixo_notion_mcp.services import conteudo as svc

    alvo = texto_obrigatorio(page_id, "page_id")
    exigir_confirmacao(confirmar, f"Isto apaga o corpo inteiro da página {alvo}.")
    limpeza = svc.limpar_conteudo(
        alvo, incluir_nao_recriaveis=apagar_tudo, cliente=contexto.cliente
    )
    return {"id": alvo, **limpeza_dict(limpeza)}


@operacao(Efeito.ALTERACAO, cli="restaurar-bloco")
def restaurar_bloco(contexto: Contexto, block_ids: list[str]) -> dict[str, Any]:
    """Tira blocos da lixeira pelo ID: desfaz ``apagar_bloco``, ``limpar`` e
    ``substituir_conteudo``.

    O bloco volta no FIM da página, com o mesmo ID e os filhos. Subpágina e database não voltam
    por aqui: restaure pela Lixeira do Notion.
    """

    from felixo_notion_mcp.core.exceptions import RestauracaoFalhouError
    from felixo_notion_mcp.services import conteudo as svc

    ids = [texto_obrigatorio(block_id, "block_ids") for block_id in block_ids]
    if not ids:
        raise ValueError("'block_ids' e obrigatorio")
    resultado = svc.restaurar_blocos(ids, cliente=contexto.cliente)
    if resultado.falhas and not resultado.restaurados:
        raise RestauracaoFalhouError(resultado.falhas)
    return {
        "restaurados": resultado.restaurados,
        "falhas": [{"id": bloco_id, "motivo": motivo} for bloco_id, motivo in resultado.falhas],
        "aviso": (
            "Os blocos restaurados voltam no FIM da página, com o mesmo ID e os "
            "filhos (a API não os devolve à posição original); use 'reordenar-bloco' "
            "para reposicioná-los."
        ),
    }


@operacao(Efeito.CRIACAO, cli="copiar-corpo")
def copiar_corpo(
    contexto: Contexto,
    origem_id: str,
    destino_id: str,
    so_se_vazio: bool = False,
    mesmo_com_database: bool = False,
    dry_run: bool = False,
    conferir: bool = False,
) -> dict[str, Any]:
    """Copia o corpo de uma página para o fim de outra, bloco a bloco, sem passar por Markdown.

    Preserva tabela, colunas, callout e menção. Subpágina, database e arquivo hospedado no
    Notion ficam em ``ignorados``.

    Args:
        origem_id: Página de onde ler.
        destino_id: Página que recebe os blocos.
        so_se_vazio: Não escreve se o destino já tiver algum bloco.
        mesmo_com_database: Aceita um destino que contém database.
        dry_run: Só mostra a contagem por tipo.
        conferir: Relê o destino e compara a contagem.
    """

    from felixo_notion_mcp.services import copia_corpo as svc

    return svc.copiar_corpo(
        texto_obrigatorio(origem_id, "origem_id"),
        texto_obrigatorio(destino_id, "destino_id"),
        so_se_vazio=so_se_vazio,
        mesmo_com_database=mesmo_com_database,
        dry_run=dry_run,
        conferir=conferir,
        cliente=contexto.cliente,
    ).para_dict()


# Recria o bloco com outro ID: repetir com o ID antigo falha, então não é idempotente.
@operacao(Efeito.CRIACAO, cli="reordenar-bloco", disponibilidade=Disponibilidade.LOCAL)
def reordenar_bloco(
    contexto: Contexto,
    pagina_id: str,
    bloco_id: str,
    apos: str | None = None,
    inicio: bool = False,
    dir_backup: str | None = None,
) -> dict[str, Any]:
    """Move um bloco de texto para outra posição da mesma página. Ele ganha um ID NOVO.

    A API não move blocos: isto grava um backup local em JSON, cria a cópia e só então apaga o
    original. Subpágina, database, tabela, imagem e bloco com filhos são recusados. Informe
    ``apos`` (ID do bloco irmão) ou ``inicio``. Para inserir texto novo, use ``escrever``.
    """

    from felixo_notion_mcp.services import reordenacao as svc

    resultado = svc.reordenar_bloco(
        texto_obrigatorio(pagina_id, "pagina_id"),
        texto_obrigatorio(bloco_id, "bloco_id"),
        apos_bloco_id=texto_opcional(apos),
        inicio=inicio,
        # Sem pasta, o serviço usa a de estado do usuário (nunca o diretório
        # corrente, que pode ser um repositório git).
        diretorio_backup=texto_opcional(dir_backup),
        cliente=contexto.cliente,
    )
    return {
        "bloco_id_antigo": resultado.bloco_id_antigo,
        "bloco_id_novo": resultado.bloco_id_novo,
        "tipo": resultado.tipo,
        "backup_path": resultado.backup_path,
        "id_mudou": resultado.id_mudou,
    }


@operacao(Efeito.CRIACAO, cli="importar-artigo", so_local=("pasta_imagens",))
def importar_artigo(
    contexto: Contexto, page_id: str, pasta_imagens: str | None = None
) -> dict[str, Any]:
    """Lê uma página como artigo para publicar: título, Markdown e imagens com legenda.

    Não altera o Notion. O Markdown é o de blog (listas compactas, numeração real): não o regrave
    no Notion. Com ``pasta_imagens``, baixa as imagens para lá; sem ela, devolve as URLs, que
    expiram em cerca de 1 hora.
    """

    from pathlib import Path

    from felixo_notion_mcp.services import publicacao as svc

    pasta = texto_opcional(pasta_imagens)
    return svc.importar_artigo(
        texto_obrigatorio(page_id, "page_id"),
        cliente=contexto.cliente,
        pasta_imagens=Path(pasta) if pasta else None,
    )


@operacao(Efeito.ALTERACAO, cli="registrar-publicacao")
def registrar_publicacao(contexto: Contexto, page_id: str, url: str) -> dict[str, Any]:
    """Grava na linha do artigo a URL do post e o status de publicado.

    Acha as colunas pelo tipo e pelo nome e nunca inventa coluna nem opção: sem certeza, não
    grava e diz por quê em ``avisos``.
    """

    from felixo_notion_mcp.services import publicacao as svc

    return svc.registrar_publicacao(
        texto_obrigatorio(page_id, "page_id"),
        texto_obrigatorio(url, "url"),
        cliente=contexto.cliente,
    )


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

    Movimento que perderia o valor de uma coluna é recusado antes de mover, com a lista das
    perdas. Depois de mover, o pai é relido. Página que CONTÉM databases não se move por aqui (a
    API aceita e ignora): use ``mover_database`` em cada um.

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


@operacao(
    Efeito.CRIACAO, cli="anexar-arquivo", antigo="notion.upload_file",
    disponibilidade=Disponibilidade.LOCAL,
)
def anexar_arquivo(
    contexto: Contexto,
    page_id: str,
    caminho: str,
    propriedade: str = "Arquivos e mídia",
    substituir: bool = False,
) -> dict[str, Any]:
    """Sobe um arquivo local e o acrescenta numa coluna de arquivos de uma linha.

    Aceita até 20 MB, ou 5 MB no plano gratuito do Notion.

    Args:
        page_id: Linha de database que recebe o anexo.
        caminho: Arquivo local a subir.
        propriedade: Nome da coluna de arquivos.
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

    O que a página já tem é mantido, a não ser com ``substituir``. Imagem local acima do limite
    de upload sobe comprimida.
    """

    from felixo_notion_mcp.domain.aparencia import classificar
    from felixo_notion_mcp.services import aparencia as svc

    if not contexto.disco and "arquivo" in [classificar(v) for v in (icone, capa) if v]:
        raise ValueError("Este servidor não lê arquivos: informe um emoji ou uma URL http(s).")
    return svc.definir_aparencia(
        texto_obrigatorio(page_id, "page_id"),
        icone=texto_opcional(icone),
        capa=texto_opcional(capa),
        substituir=substituir,
        cliente=contexto.cliente,
    )
