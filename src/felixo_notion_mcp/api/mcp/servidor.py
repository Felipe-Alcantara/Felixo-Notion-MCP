"""O servidor MCP montado do registro, para qualquer credencial.

Quem o usa diz quais operacoes oferecer e em nome de quem a chamada roda: o servidor local
(``server.py``) le a credencial do ambiente; o hospedado, da requisicao. Este modulo nao le
ambiente, arquivo nem perfil.
"""

from __future__ import annotations

import inspect
import json
import logging
from collections.abc import Callable, Iterable
from dataclasses import replace
from typing import Any, TypeVar

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError
from mcp.types import CallToolResult, TextContent, Tool, ToolAnnotations

from felixo_notion_mcp import __version__
from felixo_notion_mcp.api.cli.erros import (
    SAIDA_USO,
    CodigoErro,
    ErroClassificado,
    classificar_erro,
)
from felixo_notion_mcp.api.operations import Contexto, Efeito, Operacao
from felixo_notion_mcp.core.avisos import coletar_avisos
from felixo_notion_mcp.core.exceptions import ClonagemIncompletaError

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
#: Ultima palavra de cada servidor sobre o texto de uma falha prevista.
AjusteDeErro = Callable[[Exception, ErroClassificado], ErroClassificado]
_log = logging.getLogger(__name__)

_INSTRUCOES = (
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
)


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


def recusa(
    mensagem: str, *, codigo: CodigoErro = "uso_invalido", http_status: int | None = None
) -> CallToolResult:
    """Resposta de erro para a chamada que nem chegou a rodar."""

    erro = ErroClassificado(codigo, mensagem, SAIDA_USO, http_status=http_status)
    return _erro_de_ferramenta(_envelope(erro))


def _com_avisos(resposta: CallToolResult, avisos: list[str]) -> CallToolResult:
    """Poe os avisos nos dados e no texto: cada cliente mostra ao modelo um dos dois."""

    if avisos:
        dados = resposta.structured_content or {}
        resposta.structured_content = {**dados, "avisos": [*dados.get("avisos", []), *avisos]}
        resposta.content.append(TextContent(type="text", text="AVISO: " + "\n".join(avisos)))
    return resposta


def _executar(acao: Callable[[], _T], ajustar_erro: AjusteDeErro) -> _T:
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
        elif isinstance(exc, ClonagemIncompletaError):
            # Sem a causa, que pode ser interna: a mensagem ja diz o que houve com o clone.
            erro = replace(erro, mensagem=str(exc))
        erro = ajustar_erro(exc, erro)
        tipo = EntradaInvalidaError if isinstance(exc, ValueError) else FalhaDaFerramentaError
        raise tipo(_envelope(erro)) from exc


def ferramenta(
    operacao: Operacao, montar_contexto: Callable[[], Contexto], ajustar_erro: AjusteDeErro
) -> Callable[..., Any]:
    """A operacao como o SDK a le: o ``contexto`` sai da assinatura e vem de quem monta."""

    def chamar(*args: Any, **kwargs: Any) -> Any:
        return _executar(
            lambda: operacao.executar(montar_contexto(), *args, **kwargs), ajustar_erro
        )

    # O SDK monta o schema a partir da assinatura e o titulo dele a partir do nome.
    chamar.__name__ = operacao.nome
    descricao = inspect.cleandoc(operacao.executar.__doc__ or "")
    chamar.__doc__ = descricao + _AVISOS[operacao.efeito]
    chamar.__signature__ = operacao.assinatura
    return chamar


class Servidor(MCPServer):
    """``MCPServer`` das operacoes: uma ferramenta por operacao e erro no envelope da CLI.

    ``montar_contexto`` diz em nome de quem a chamada roda e e chamada uma vez por chamada, na
    thread dela. ``ajustar_erro`` troca o texto de uma falha prevista antes de o modelo ler.
    As operacoes atendem tambem pelo nome ``notion.*``, de antes da troca.
    """

    def __init__(
        self,
        operacoes: Iterable[Operacao],
        montar_contexto: Callable[[], Contexto],
        *,
        ajustar_erro: AjusteDeErro,
        **opcoes: Any,
    ) -> None:
        super().__init__(
            "notion",
            # Sem isto o SDK 2.x anuncia versão vazia no ``serverInfo`` (o 1.x anunciava a
            # versão do próprio SDK, não a deste pacote).
            version=__version__,
            instructions=_INSTRUCOES,
            **opcoes,
        )
        self._por_nome = {op.nome: op for op in operacoes}
        self._antigos = {op.antigo: op for op in self._por_nome.values() if op.antigo}
        for operacao in self._por_nome.values():
            self.add_tool(
                ferramenta(operacao, montar_contexto, ajustar_erro),
                annotations=_ANOTACOES[operacao.efeito],
            )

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
        operacao = self._antigos.get(name)
        if operacao:
            _log.warning("A ferramenta %s agora se chama %s.", name, operacao.nome)
            name = operacao.nome
            if operacao.efeito is Efeito.DESTRUTIVA:
                # O nome antigo nao tinha ``confirmar``: quem confirmava era o cliente.
                arguments = {"confirmar": True, **arguments}
        elif (operacao := self._por_nome.get(name)) is None:
            return recusa(f"A ferramenta '{name}' nao existe.")
        aceitos = operacao.assinatura.parameters
        desconhecidos = [f"'{argumento}'" for argumento in arguments if argumento not in aceitos]
        if desconhecidos:
            # O SDK descarta em silencio o argumento que a funcao nao tem. Num ``dry_run`` ou
            # num ``substituir``, isso e fazer outra coisa e dizer que deu certo.
            return recusa(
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
            return recusa(str(exc))
