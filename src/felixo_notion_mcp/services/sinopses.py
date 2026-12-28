"""Caso de uso: sinopses no corpo das linhas de uma biblioteca (database do Notion).

O fluxo tem três etapas e **nenhuma chama um modelo de linguagem**: a redação fica com
quem opera o fluxo (um agente que segue ``docs/SINOPSES.md``), entre a primeira e a
segunda etapa.

1. :func:`montar_pendentes` — lê o corpo de cada linha, separa as que não têm sinopse
   (formato A) das que têm uma sinopse curta sem a linha Quando (formato B) e grava os
   dossiês em lotes para os redatores. Linha de blog Hugo usa o texto do post; as demais,
   o corpo atual da página.
2. :func:`validar_pasta` — portão de qualidade dos arquivos escritos, antes de tocar o Notion.
3. :func:`gravar_pasta` — grava o formato A no início do corpo e o formato B logo depois da
   seção Sinopse que já existe. Nada é apagado.

Rodar de novo é seguro: a página que já tem o que o arquivo traria é pulada (relida ao vivo
antes de escrever, porque outro agente pode ter escrito no meio) e um log retoma o lote.
O Notion limita ~3 requisições por segundo, por isso o paralelismo padrão é 3. Não há HTTP
aqui além do :class:`NotionClient` injetado.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from felixo_notion_mcp.core.exceptions import LoteIncompletoError
from felixo_notion_mcp.core.instalacao import instrucao_de_instalacao
from felixo_notion_mcp.domain import sinopse as dominio
from felixo_notion_mcp.domain.content import blocos_para_markdown
from felixo_notion_mcp.integrations.notion_client import NotionClient
from felixo_notion_mcp.services import conteudo

PARALELO_PADRAO = 3
TAMANHO_LOTE_PADRAO = 25
SEPARADOR_DE_DOSSIES = "\n\n====================\n\n"

COLUNA_URL = "URL da fonte"
COLUNA_DATA = "Data de lançamento"
COLUNA_AUTOR = "Author"

#: Quanto do texto entra no dossiê: o suficiente para uma sinopse honesta, sem inflar o lote.
_INICIO_DO_POST = 1800
_FIM_DO_POST = 700
_CORPO_DA_PAGINA = 2400
_VALOR_DE_COLUNA = 300

Progresso = Callable[[int, int], None]


@dataclass
class Classificacao:
    """O que a leitura ao vivo de uma linha revelou sobre a sinopse dela."""

    linha: dict[str, Any]
    situacao: str
    corpo: str
    secao_atual: str = ""


@dataclass
class RelatorioValidacao:
    """Resultado do portão de qualidade sobre uma pasta de sinopses."""

    arquivos: int
    problemas: dict[str, list[str]] = field(default_factory=dict)
    faltando: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problemas and not self.faltando

    def descricao(self, titulos: Mapping[str, str] | None = None) -> str:
        """Uma linha por arquivo com problema, mais os IDs que faltam (para a mensagem de erro)."""

        titulos = titulos or {}
        linhas = [f"{len(self.problemas)} arquivo(s) com problema e {len(self.faltando)} faltando:"]
        for id_, erros in self.problemas.items():
            linhas.append(f"- {id_} | {titulos.get(id_, '?')[:60]} | {'; '.join(erros)}")
        if self.faltando:
            resto = " …" if len(self.faltando) > 10 else ""
            linhas.append("- faltando: " + ", ".join(self.faltando[:10]) + resto)
        return "\n".join(linhas)


def _em_paralelo(
    itens: list[Any],
    funcao: Callable[[Any], Any],
    paralelo: int,
    progresso: Progresso | None = None,
) -> Iterable[Any]:
    """Aplica ``funcao`` em ``paralelo`` threads e devolve os resultados na ordem de entrada."""

    with ThreadPoolExecutor(max_workers=max(1, paralelo)) as pool:
        for feitos, resultado in enumerate(pool.map(funcao, itens), 1):
            if progresso:
                progresso(feitos, len(itens))
            yield resultado


# --------------------------------------------------------------------------------------
# Etapa 1: classificar as linhas e montar os dossiês
# --------------------------------------------------------------------------------------


def classificar_linhas(
    linhas: list[dict[str, Any]],
    *,
    cliente: NotionClient,
    paralelo: int = PARALELO_PADRAO,
    progresso: Progresso | None = None,
) -> tuple[list[Classificacao], list[str]]:
    """Lê o corpo de cada linha ao vivo e diz o que falta. Devolve ``(lidas, falhas)``."""

    def uma(linha: dict[str, Any]) -> Classificacao | str:
        try:
            blocos = cliente.ler_blocos(linha["id"], buscar_todos=True)
        except Exception as erro:  # a rodada seguinte retoma; o resto do lote segue
            return f"{linha['id']} ({linha.get('titulo', '?')}): {type(erro).__name__}: {erro}"
        secao = dominio.secao_sinopse(blocos)
        return Classificacao(
            linha=linha,
            situacao=dominio.situacao(blocos),
            corpo=blocos_para_markdown(blocos),
            secao_atual=blocos_para_markdown(secao) if secao else "",
        )

    lidas: list[Classificacao] = []
    falhas: list[str] = []
    for resultado in _em_paralelo(linhas, uma, paralelo, progresso):
        (falhas if isinstance(resultado, str) else lidas).append(resultado)
    return lidas, falhas


def limpar_texto_do_post(corpo: str) -> str:
    """Tira de um post Hugo o que não ajuda a resumir: shortcodes, código, imagens e links."""

    from felixo_notion_mcp.services.blog_hugo import trocar_shortcodes

    corpo, _ = trocar_shortcodes(corpo)
    corpo = re.sub(r"```.*?```", " [trecho de código] ", corpo, flags=re.DOTALL)
    corpo = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", corpo)
    corpo = re.sub(r"<[^>]+>", " ", corpo)
    corpo = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", corpo)
    corpo = re.sub(r"[ \t]+", " ", corpo)
    return re.sub(r"\n{3,}", "\n\n", corpo).strip()


def _valor_simples(valor: Any) -> str:
    texto = ", ".join(map(str, valor)) if isinstance(valor, list) else str(valor)
    return texto.replace("\n", " ; ")[:_VALOR_DE_COLUNA]


def montar_dossie(classificacao: Classificacao, *, post: Any | None = None) -> str:
    """Dossiê de uma linha: metadados, a situação (que decide o formato) e o texto-fonte.

    Args:
        classificacao: A linha lida ao vivo.
        post: O post Hugo da linha (:class:`~felixo_notion_mcp.services.blog_hugo.Post`),
            quando houver; senão a fonte é o corpo atual da página.
    """

    linha = classificacao.linha
    formato_b = classificacao.situacao == dominio.SINOPSE_CURTA
    partes = [
        f"### ID: {linha['id']}",
        f"Título: {linha.get('titulo', '')}",
        "Situação: "
        + (
            "já tem uma Sinopse curta, sem a linha Quando — escrever só o complemento (formato B)"
            if formato_b
            else "sem Sinopse — escrever o arquivo inteiro (formato A)"
        ),
    ]
    for coluna, valor in (linha.get("propriedades") or {}).items():
        if valor not in (None, "", [], {}):
            partes.append(f"{coluna}: {_valor_simples(valor)}")
    if formato_b:
        partes += [
            "--- Sinopse atual (não a contradiga nem a copie) ---",
            classificacao.secao_atual,
        ]
    if post is not None:
        texto = limpar_texto_do_post(post.corpo)
        secoes = [s.strip("# ").strip() for s in re.findall(r"^#{2,3} .+$", texto, re.MULTILINE)]
        partes += [
            f"Tags do autor: {', '.join(post.tags) or '(nenhuma)'}",
            f"Descrição do autor: {post.descricao or '(nenhuma)'}",
            f"Tamanho: {len(texto.split())} palavras",
            "Seções: " + (" | ".join(secoes[:25]) if secoes else "(sem subtítulos)"),
            "--- início do texto ---",
            texto[:_INICIO_DO_POST],
        ]
        if len(texto) > _INICIO_DO_POST + _FIM_DO_POST + 100:
            partes += ["--- final do texto ---", texto[-_FIM_DO_POST:]]
    else:
        corpo = re.sub(r"\n{3,}", "\n\n", classificacao.corpo).strip()
        partes += [
            "--- corpo atual da página no Notion (pode estar vazio) ---",
            corpo[:_CORPO_DA_PAGINA] or "(vazio)",
        ]
    return "\n".join(partes)


def _posts_por_url(repo_blog: Path, base_url: str) -> dict[str, Any]:
    try:
        from felixo_notion_mcp.services.blog_hugo import ler_posts

        posts = ler_posts(repo_blog, base_url, {})
    except ImportError as erro:  # pyyaml vem do extra [biblioteca]
        raise ImportError(
            "ler um blog Hugo pede o pyyaml, do extra biblioteca. "
            + instrucao_de_instalacao("biblioteca")
        ) from erro
    return {post.url.rstrip("/"): post for post in posts}


def montar_pendentes(
    database: str,
    saida: Path,
    *,
    cliente: NotionClient,
    repo_blog: Path | None = None,
    base_url: str | None = None,
    coluna_url: str = COLUNA_URL,
    coluna_data: str = COLUNA_DATA,
    lote: int = TAMANHO_LOTE_PADRAO,
    paralelo: int = PARALELO_PADRAO,
    progresso: Progresso | None = None,
) -> dict[str, Any]:
    """Grava os dossiês das linhas que ainda precisam de sinopse.

    Escreve ``<saida>/dossies/A_lote_NN.md`` (sem sinopse) e ``B_lote_NN.md`` (sinopse
    curta), cada um com ``lote`` dossiês separados por uma linha de ``=====``, mais o
    ``indice.json``. As linhas ficam em ordem de data; é o redator quem decide o resto.

    Raises:
        LoteIncompletoError: Linha que não pôde ser lida. Os dossiês das demais já estão
            gravados; rodar de novo completa o que faltou.
    """

    if repo_blog is not None and not base_url:
        raise ValueError("--base-url é obrigatório junto de --repo-blog")
    if lote < 1:
        raise ValueError("o tamanho do lote precisa ser pelo menos 1")
    linhas = conteudo.listar_linhas(database, propriedades=True, cliente=cliente)
    posts = _posts_por_url(repo_blog, base_url or "") if repo_blog else {}
    lidas, falhas = classificar_linhas(
        linhas, cliente=cliente, paralelo=paralelo, progresso=progresso
    )

    contagem = Counter(c.situacao for c in lidas)
    pasta = saida / "dossies"
    pasta.mkdir(parents=True, exist_ok=True)
    indice: list[dict[str, Any]] = []
    for formato, situacao in (
        (dominio.FORMATO_A, dominio.SEM_SINOPSE),
        (dominio.FORMATO_B, dominio.SINOPSE_CURTA),
    ):
        pendentes = sorted(
            (c for c in lidas if c.situacao == situacao),
            key=lambda c: (
                str(c.linha.get("propriedades", {}).get(coluna_data) or ""),
                c.linha.get("titulo", ""),
            ),
        )
        for n, inicio in enumerate(range(0, len(pendentes), lote), 1):
            grupo = pendentes[inicio : inicio + lote]
            nome = f"{formato}_lote_{n:02d}.md"
            dossies = [
                montar_dossie(
                    c,
                    post=posts.get(
                        str(c.linha.get("propriedades", {}).get(coluna_url) or "").rstrip("/")
                    ),
                )
                for c in grupo
            ]
            (pasta / nome).write_text(SEPARADOR_DE_DOSSIES.join(dossies) + "\n", encoding="utf-8")
            indice.append({"lote": nome, "formato": formato, "ids": [c.linha["id"] for c in grupo]})
    (saida / "indice.json").write_text(
        json.dumps(indice, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    if falhas:
        raise LoteIncompletoError("ler corpos", falhas)
    return {
        "linhas": len(linhas),
        dominio.SEM_SINOPSE: contagem[dominio.SEM_SINOPSE],
        dominio.SINOPSE_CURTA: contagem[dominio.SINOPSE_CURTA],
        dominio.COMPLETA: contagem[dominio.COMPLETA],
        "pasta": str(pasta),
        "lotes": [item["lote"] for item in indice],
    }


# --------------------------------------------------------------------------------------
# Etapa 2: o portão de qualidade
# --------------------------------------------------------------------------------------


def validar_pasta(
    pasta: Path,
    linhas: list[dict[str, Any]],
    *,
    formato: str = dominio.FORMATO_A,
    coluna_data: str = COLUNA_DATA,
    coluna_autor: str = COLUNA_AUTOR,
    ids_esperados: Iterable[str] | None = None,
) -> RelatorioValidacao:
    """Confere cada ``<id>.md`` da pasta contra o formato e contra a linha a que pertence."""

    por_id = {linha["id"]: linha for linha in linhas}
    arquivos = sorted(pasta.glob("*.md"))
    relatorio = RelatorioValidacao(arquivos=len(arquivos))
    for arquivo in arquivos:
        linha = por_id.get(arquivo.stem)
        if linha is None:
            relatorio.problemas[arquivo.stem] = ["ID não existe no database"]
            continue
        propriedades: Mapping[str, Any] = linha.get("propriedades") or {}
        erros = dominio.problemas_da_sinopse(
            arquivo.read_text(encoding="utf-8"),
            formato=formato,
            ano=str(propriedades.get(coluna_data) or "")[:4] or None,
            autor=str(propriedades.get(coluna_autor) or "") or None,
        )
        if erros:
            relatorio.problemas[arquivo.stem] = erros
    if ids_esperados is not None:
        presentes = {arquivo.stem for arquivo in arquivos}
        relatorio.faltando = sorted(set(ids_esperados) - presentes)
    return relatorio


# --------------------------------------------------------------------------------------
# Etapa 3: gravar no Notion
# --------------------------------------------------------------------------------------


def _ler_log(log: Path | None) -> dict[str, str]:
    if log is not None and log.exists():
        return json.loads(log.read_text(encoding="utf-8"))
    return {}


def _gravar_um(
    arquivo: Path,
    *,
    cliente: NotionClient,
    complemento: bool,
    dry_run: bool,
    historico: Mapping[str, str],
) -> tuple[str, str]:
    """Grava uma sinopse e confere a releitura. Devolve ``(id, resultado)``."""

    id_ = arquivo.stem
    if historico.get(id_) in ("ok", "ja-tinha"):
        return id_, "ja-no-log"
    texto = arquivo.read_text(encoding="utf-8").strip()
    if complemento == texto.startswith("#"):
        return id_, "erro: o arquivo não é do formato " + (
            "B (tem título)" if complemento else "A (sem título)"
        )
    try:
        # Relê ao vivo: outro agente pode ter escrito depois de o dossiê ser montado.
        blocos = cliente.ler_blocos(id_, buscar_todos=True)
        situacao = dominio.situacao(blocos)
        if complemento:
            secao = dominio.secao_sinopse(blocos)
            if not secao:
                return id_, "erro: página sem '## Sinopse' (o formato B só vale onde ela existe)"
            if situacao == dominio.COMPLETA:
                return id_, "ja-tinha"
        elif situacao != dominio.SEM_SINOPSE:
            return id_, "ja-tinha"
        if dry_run:
            return id_, "dry-run"
        if complemento:
            conteudo.escrever_conteudo(
                id_, texto, apos_bloco_id=str(secao[-1]["id"]), cliente=cliente
            )
            depois = cliente.ler_blocos(id_, buscar_todos=True)
            conferido = dominio.situacao(depois) == dominio.COMPLETA
        else:
            conteudo.escrever_conteudo(id_, texto, inicio=True, cliente=cliente)
            conferido = (
                dominio.situacao(cliente.ler_blocos(id_, page_size=5)) != dominio.SEM_SINOPSE
            )
        if not conferido:
            return id_, "erro: gravou mas a releitura não mostra a sinopse"
        return id_, "ok"
    except Exception as erro:
        return id_, f"erro: {type(erro).__name__}: {erro}"


def gravar_pasta(
    pasta: Path,
    *,
    cliente: NotionClient,
    complemento: bool = False,
    dry_run: bool = False,
    log: Path | None = None,
    paralelo: int = PARALELO_PADRAO,
    progresso: Progresso | None = None,
) -> dict[str, Any]:
    """Grava as sinopses de ``<pasta>/<id>.md`` nas páginas de mesmo ID.

    Formato A (padrão): a sinopse entra no **início** do corpo. Com ``complemento=True``
    (formato B): as linhas entram **depois** da seção ``## Sinopse`` que a página já tem.

    Idempotente e retomável: página que já tem o que o arquivo traria é pulada, e o ``log``
    (JSON ``{id: "ok"|"ja-tinha"}``) guarda o que foi feito, inclusive se a execução cair.
    Com ``dry_run`` nada é escrito nem registrado no log.

    Raises:
        LoteIncompletoError: Alguma página falhou. As demais foram gravadas; rodar de novo
            completa o que faltou.
    """

    arquivos = sorted(pasta.glob("*.md"))
    historico = _ler_log(log)
    contagem: Counter[str] = Counter()
    falhas: list[str] = []

    def uma(arquivo: Path) -> tuple[str, str]:
        return _gravar_um(
            arquivo, cliente=cliente, complemento=complemento, dry_run=dry_run, historico=historico
        )

    def salvar_log() -> None:
        if log is not None and not dry_run:
            log.write_text(json.dumps(historico, indent=1), encoding="utf-8")

    try:
        for feitos, (id_, resultado) in enumerate(_em_paralelo(arquivos, uma, paralelo), 1):
            chave = resultado.split(":")[0]
            contagem[chave] += 1
            if resultado in ("ok", "ja-tinha") and not dry_run:
                historico[id_] = resultado
            elif chave == "erro":
                falhas.append(f"{id_}: {resultado.removeprefix('erro: ')}")
            if progresso:
                progresso(feitos, len(arquivos))
            if feitos % 25 == 0:
                salvar_log()
    finally:
        salvar_log()
    if falhas:
        raise LoteIncompletoError("gravar sinopses", falhas)
    return {
        "arquivos": len(arquivos),
        "formato": dominio.FORMATO_B if complemento else dominio.FORMATO_A,
        "dry_run": dry_run,
        "resultados": dict(contagem),
    }
