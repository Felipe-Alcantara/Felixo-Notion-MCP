"""Servidor MCP — expoe as capacidades de Notion como ferramentas MCP.

Cada ferramenta sai de uma operacao de ``api.operations``: nome, descricao, argumentos e
anotacoes estao la.  Um cliente MCP (stdio) usa estas ferramentas
para ler e editar o Notion sem acessa-lo diretamente.  O Felixo-AI-Core nao consome
o servidor por conta propria: ele chega a um agente quando a pessoa o cadastra
no app (Configuracoes > Integracoes) ou na propria CLI.

Guarda-corpos
~~~~~~~~~~~~~
- Ferramentas de escrita sinalizam ``readOnlyHint=False`` e
  ``openWorldHint=True``.  Pedir confirmacao fica por conta do cliente MCP
  (a CLI do agente); em modo sem perguntas (yolo) ninguem pergunta.
- Ferramenta destrutiva (``apagar_bloco``) sinaliza ``destructiveHint=True`` e so
  executa com ``confirmar=true``; o host deve pedir confirmacao antes.
- Os nomes ``notion.*``, de antes da troca, ainda sao aceitos em ``tools/call``, mas
  nao aparecem em ``tools/list`` (a equivalencia esta em ``docs/MCP.md``).
- Segredos (token, database ID) vem do ambiente, nunca hardcoded.

O cliente e a ``TaskList`` sao criados do ambiente (sem Django) e chegam as
operacoes no ``Contexto``.

Uso::

    notion-automacoes-mcp                   # stdio (padrao)
    notion-automacoes-mcp --transport streamable-http  # debug HTTP local
    notion-automacoes-mcp --conjunto essencial         # so as ferramentas do dia a dia
    python3 -m felixo_notion_mcp.api.mcp.server        # o mesmo, sem o executavel
"""

from __future__ import annotations

import argparse
import inspect
import json
import logging
import os
from collections.abc import Callable, Sequence
from dataclasses import replace
from typing import Any, Literal, TypeVar

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from mcp.types import CallToolResult, TextContent, Tool, ToolAnnotations

from felixo_notion_mcp import NotionClient, NotionConfigurationError, TaskList, __version__
from felixo_notion_mcp.api.cli.erros import SAIDA_USO, ErroClassificado, classificar_erro
from felixo_notion_mcp.api.operations import OPERACOES, Contexto, Efeito, Operacao
from felixo_notion_mcp.core.avisos import coletar_avisos
from felixo_notion_mcp.core.config import carregar_env_file
from felixo_notion_mcp.core.exceptions import ClonagemIncompletaError

# Carrega ``.env`` (se existir) para resolver token e database ID.
carregar_env_file()

# ---------------------------------------------------------------------------
# Anotacoes reutilizaveis (MCP spec 2025-03-26)
# ---------------------------------------------------------------------------

# No Python os campos são snake_case (SDK mcp 2.x); no fio continuam camelCase
# (``readOnlyHint``...), que é o que o host lê.
_ANOTACOES = {
    Efeito.LEITURA: ToolAnnotations(
        read_only_hint=True, destructive_hint=False, open_world_hint=True
    ),
    Efeito.CRIACAO: ToolAnnotations(
        read_only_hint=False,
        destructive_hint=False,
        idempotent_hint=False,
        open_world_hint=True,
    ),
    Efeito.ALTERACAO: ToolAnnotations(
        read_only_hint=False,
        destructive_hint=False,
        idempotent_hint=True,
        open_world_hint=True,
    ),
    Efeito.DESTRUTIVA: ToolAnnotations(
        read_only_hint=False,
        destructive_hint=True,
        idempotent_hint=True,
        open_world_hint=True,
    ),
}

#: Fim da descricao de quem grava: nem todo cliente mostra as anotacoes ao modelo.
_AVISOS = {
    Efeito.LEITURA: "",
    Efeito.CRIACAO: "\n\nGrava: confirme com o usuário antes.",
    Efeito.ALTERACAO: "\n\nGrava: confirme com o usuário antes.",
    Efeito.DESTRUTIVA: "\n\nDESTRUTIVA: confirme com o usuário e mande confirmar=true.",
}

_T = TypeVar("_T")
_log = logging.getLogger(__name__)
Transport = Literal["stdio", "streamable-http"]

# ---------------------------------------------------------------------------
# Servidor MCP
# ---------------------------------------------------------------------------

#: Nome ``notion.*`` -> operacao que responde por ele.
_NOMES_ANTIGOS = {op.antigo: op for op in OPERACOES if op.antigo}
_POR_NOME = {op.nome: op for op in OPERACOES if op.mcp}


class _Servidor(MCPServer):
    """``MCPServer`` que atende pelos nomes ``notion.*`` e devolve erro no envelope da CLI."""

    async def list_tools(self) -> list[Tool]:
        ferramentas = await super().list_tools()
        for ferramenta in ferramentas:
            # O pydantic repete os nomes em ``title``: so gasta contexto.
            ferramenta.input_schema.pop("title", None)
            for campo in ferramenta.input_schema.get("properties", {}).values():
                campo.pop("title", None)
            ferramenta.input_schema["additionalProperties"] = False
        return ferramentas

    async def call_tool(
        self, name: str, arguments: dict[str, Any], context: Any = None
    ) -> Any:
        operacao = _NOMES_ANTIGOS.get(name)
        if operacao:
            _log.warning("A ferramenta %s agora se chama %s.", name, operacao.nome)
            name = operacao.nome
            if operacao.efeito is Efeito.DESTRUTIVA:
                # O nome antigo nao tinha ``confirmar``: quem confirmava era o cliente.
                arguments = {"confirmar": True, **arguments}
        elif (operacao := _POR_NOME.get(name)) is None:
            return _recusa_de_uso(f"A ferramenta '{name}' nao existe.")
        aceitos = operacao.assinatura.parameters
        desconhecidos = [f"'{argumento}'" for argumento in arguments if argumento not in aceitos]
        if desconhecidos:
            # O SDK descarta em silencio o argumento que a funcao nao tem. Num ``dry_run`` ou
            # num ``substituir``, isso e fazer outra coisa e dizer que deu certo.
            return _recusa_de_uso(
                f"{name} nao tem o argumento {', '.join(desconhecidos)}. Nada foi feito. "
                f"Argumentos: {', '.join(aceitos) or 'nenhum'}."
            )
        try:
            with coletar_avisos() as avisos:
                resposta = await super().call_tool(name, arguments, context)
            return _com_avisos(resposta, avisos)
        except UnexpectedToolError:
            raise
        except ToolError as exc:
            # Sem isto o SDK poria "Error executing tool ..." antes do JSON.
            if isinstance(exc.__cause__, EntradaInvalidaError | FalhaDaFerramentaError):
                return _erro_de_ferramenta(str(exc.__cause__))
            # Ferramenta fora do conjunto pedido, ou argumento que falta ou e de outro tipo.
            return _recusa_de_uso(str(exc))


mcp = _Servidor(
    "notion",
    # Sem isto o SDK 2.x anuncia versão vazia no ``serverInfo`` (o 1.x anunciava a
    # versão do próprio SDK, não a deste pacote).
    version=__version__,
    instructions=(
        "Ferramentas para gerenciar tarefas e conteudo no Notion. "
        "REGRA DO LINK: ao receber um link/ID do Notion, LEIA e entenda do que "
        "se trata (conteudo) ANTES de qualquer escrita; se for "
        "um database, o trabalho e nas LINHAS (linhas, "
        "localizar a linha certa e atualiza-la) — nunca ignorar o database e "
        "escrever blocos soltos abaixo dele. REGRA DE LEITURA: propriedades e "
        "corpo sao partes da mesma pagina; leia primeiro as propriedades, "
        "depois o corpo. "
        "Toda ferramenta sem readOnlyHint grava e requer confirmacao: o cliente "
        "so deve executa-la depois que o usuario confirmar a operacao. As "
        "destrutivas (destructiveHint) apagam conteudo e exigem confirmacao "
        "explicita, com confirmar=true."
    ),
)


# ---------------------------------------------------------------------------
# Helpers internos
# ---------------------------------------------------------------------------


def _criar_notion_client() -> NotionClient:
    """Cria um cliente Notion direto do ambiente (sem Django)."""

    token = os.environ.get("NOTION_TOKEN", "").strip()
    if not token:
        raise NotionConfigurationError(
            "NOTION_TOKEN nao configurado. Defina a variavel de ambiente ou "
            "use o .env na raiz do projeto."
        )
    return NotionClient(token=token)


def _criar_tasklist() -> TaskList:
    """Cria uma ``TaskList`` direto do ambiente (sem Django)."""

    db_id = os.environ.get("NOTION_DATABASE_ID", "").strip()
    if not db_id:
        raise NotionConfigurationError(
            "NOTION_DATABASE_ID nao configurado. Defina a variavel de ambiente "
            "ou use o .env na raiz do projeto."
        )
    return TaskList(_criar_notion_client(), db_id)


class EntradaInvalidaError(ToolError, ValueError):
    """Entrada recusada; o texto e o envelope de erro, e o modelo corrige a chamada."""


class FalhaDaFerramentaError(ToolError, RuntimeError):
    """Falha prevista (Notion indisponivel, configuracao ausente); o texto e o envelope."""


def _envelope(erro: ErroClassificado) -> str:
    """O mesmo JSON de erro da CLI, sem o nome do programa nos comandos que ele cita."""

    envelope = {"ok": False, "erro": erro.para_dict()}
    return json.dumps(envelope, ensure_ascii=False).replace("notion-tasks ", "")


def _erro_de_ferramenta(texto: str) -> CallToolResult:
    return CallToolResult(content=[TextContent(type="text", text=texto)], is_error=True)


def _recusa_de_uso(mensagem: str) -> CallToolResult:
    return _erro_de_ferramenta(_envelope(ErroClassificado("uso_invalido", mensagem, SAIDA_USO)))


def _com_avisos(resposta: CallToolResult, avisos: list[str]) -> CallToolResult:
    """Poe os avisos nos dados e no texto: cada cliente mostra ao modelo um dos dois."""

    if avisos:
        dados = resposta.structured_content or {}
        resposta.structured_content = {**dados, "avisos": [*dados.get("avisos", []), *avisos]}
        resposta.content.append(TextContent(type="text", text="AVISO: " + "\n".join(avisos)))
    return resposta


def _executar(acao: Callable[[], _T]) -> _T:
    """Executa uma ferramenta e traduz a falha prevista para o envelope de erro.

    Falha prevista sai como ``ToolError``, com o motivo. Qualquer outra excecao o SDK
    trata como queda: registra o traceback no servidor e o modelo ve apenas que a
    ferramenta falhou, sem detalhe interno.
    """

    try:
        return acao()
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError, PermissionError) as exc:
        # So as ferramentas de arquivo local chegam aqui, com um caminho que veio na chamada.
        erro = ErroClassificado("validacao", f"Arquivo local: {exc}", SAIDA_USO)
        raise EntradaInvalidaError(_envelope(erro)) from exc
    except Exception as exc:
        erro = classificar_erro(exc)
        if erro.codigo == "erro_interno":
            raise RuntimeError("Erro interno inesperado no servidor MCP.") from exc
        if erro.http_status == 404:
            # A mensagem da CLI cita o perfil ativo, que o servidor pode nao estar usando.
            erro = replace(
                erro,
                mensagem="Recurso não encontrado. Confira o ID e se ele está compartilhado "
                "com a integração.",
                proximo_passo="buscar <termo>",
            )
        elif isinstance(exc, NotionConfigurationError):
            erro = replace(
                erro,
                mensagem="Servidor MCP não configurado: confira NOTION_TOKEN e "
                "NOTION_DATABASE_ID.",
            )
        elif isinstance(exc, ClonagemIncompletaError):
            # Sem a causa, que pode ser interna: a mensagem ja diz o que houve com o clone.
            erro = replace(erro, mensagem=str(exc))
        tipo = EntradaInvalidaError if isinstance(exc, ValueError) else FalhaDaFerramentaError
        raise tipo(_envelope(erro)) from exc


# ---------------------------------------------------------------------------
# Ferramentas MCP: uma por operacao
# ---------------------------------------------------------------------------


def _ferramenta(operacao: Operacao) -> Callable[..., Any]:
    """A operacao como o SDK a le: o ``contexto`` sai da assinatura e vem do ambiente."""

    def chamar(*args: Any, **kwargs: Any) -> Any:
        contexto = Contexto(
            criar_cliente=_criar_notion_client,
            criar_tasklist=_criar_tasklist,
            database_id=os.environ.get("NOTION_DATABASE_ID", "").strip() or None,
        )
        return _executar(lambda: operacao.executar(contexto, *args, **kwargs))

    # O SDK monta o schema a partir da assinatura e o titulo dele a partir do nome.
    chamar.__name__ = operacao.nome
    descricao = inspect.cleandoc(operacao.executar.__doc__ or "")
    chamar.__doc__ = descricao + _AVISOS[operacao.efeito]
    chamar.__signature__ = operacao.assinatura
    return chamar


for _operacao in OPERACOES:
    if _operacao.mcp:
        mcp.add_tool(_ferramenta(_operacao), annotations=_ANOTACOES[_operacao.efeito])


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------


def _ler_argumentos(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Le o transporte e o conjunto de ferramentas pedidos na linha de comando."""

    parser = argparse.ArgumentParser(description="Servidor MCP do Notion.")
    parser.add_argument(
        "--transport",
        choices=("stdio", "streamable-http"),
        default="stdio",
        help="Transporte MCP (padrao: stdio).",
    )
    parser.add_argument(
        "--conjunto",
        choices=("completo", "essencial"),
        default="completo",
        help="Ferramentas anunciadas (padrao: completo).",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Inicia o servidor no transporte e com o conjunto escolhidos."""

    args = _ler_argumentos(argv)
    if args.conjunto == "essencial":
        for operacao in OPERACOES:
            if operacao.mcp and not operacao.essencial:
                mcp.remove_tool(operacao.nome)
    transporte: Transport = args.transport
    mcp.run(transport=transporte)


if __name__ == "__main__":
    main()
