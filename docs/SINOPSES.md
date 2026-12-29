# Sinopses da biblioteca

Cada linha de uma biblioteca (o database **Books**, por exemplo) pode abrir com uma seção
`## Sinopse`: o que a obra é, de quando é e quem é o autor, em cerca de 30 segundos de leitura.
Este guia explica o fluxo de três comandos que grava essas sinopses sem apagar nada, e traz o
**briefing** de quem as redige (uma pessoa ou um agente de IA).

Nenhum comando chama um modelo de linguagem. A redação acontece entre `sinopses-pendentes` e
`sinopses-validar`, por quem opera o fluxo, seguindo o briefing mais abaixo.

## Os dois formatos

| Formato | Quando vale | O arquivo traz | Onde entra na página |
| --- | --- | --- | --- |
| **A** | a página não tem `## Sinopse` | o bloco inteiro: título, parágrafo e a lista | no **início** do corpo |
| **B** | a página já tem uma `## Sinopse` curta, sem a linha Quando | só as linhas `Quando`, `Autor` e `Contexto` | logo **depois** da seção que já existe |

Formato A, o arquivo inteiro:

```markdown
## Sinopse

Parágrafo de 70 a 120 palavras: que tipo de obra é, de quem, publicada quando, o assunto
central e o que o leitor leva dela.

- **Quando:** 11 de março de 2013, mais uma frase curta do momento.
- **Autor:** Nome do autor e uma frase sobre quem é.
- **Contexto:** Uma frase sobre a série, o debate ou a tecnologia em que a obra se insere.
```

Formato B, só a lista (a `Sinopse` curta que a página já tem fica intacta):

```markdown
- **Quando:** 1º de novembro de 2016, pela Verus.
- **Autor:** Nome do autor e uma frase sobre quem é.
- **Contexto:** Uma frase sobre onde a obra se insere.
```

A linha `Contexto` só entra com base sólida; sem ela, omita a linha inteira.

## O fluxo

```bash
# 1. Quem precisa de sinopse? Grava os dossiês em lotes, separados por formato (A e B).
notion-tasks sinopses-pendentes <database> --saida ./sinopses
#    Para posts de um blog Hugo, o dossiê usa o texto do post (pede o extra [biblioteca]):
notion-tasks sinopses-pendentes <database> --saida ./sinopses \
  --repo-blog ./blog-hugo --base-url https://exemplo.com

# 2. Redigir (fora do comando): um arquivo <id>.md por dossiê, em ./sinopses/A e ./sinopses/B.

# 3. Portão de qualidade, antes de tocar o Notion. Sai com erro e diz qual arquivo e por quê.
notion-tasks sinopses-validar <database> ./sinopses/A
notion-tasks sinopses-validar <database> ./sinopses/B --complemento

# 4. Gravar. Teste primeiro com --dry-run; o --log deixa retomar um lote interrompido.
notion-tasks sinopses-gravar ./sinopses/A --log ./sinopses/gravados_A.json --dry-run
notion-tasks sinopses-gravar ./sinopses/A --log ./sinopses/gravados_A.json
notion-tasks sinopses-gravar ./sinopses/B --complemento --log ./sinopses/gravados_B.json
```

### Linha nova: a sinopse entra já na importação

O `importar-artigos` aceita a sinopse num arquivo ao lado do rascunho, `<chave>.sinopse.md`, no
formato A. Ela passa pelo mesmo portão do `sinopses-validar` antes de qualquer gravação e abre o
corpo da linha nova.

```bash
# 1. O dry-run lista em sem_sinopse as linhas que nasceriam sem ela.
notion-tasks importar-artigos ./rascunhos --database <database> --dry-run
# 2. Redigir ./rascunhos/<chave>.sinopse.md para cada uma, pelo briefing abaixo.
# 3. Importar.
notion-tasks importar-artigos ./rascunhos --database <database>
```

O `blog-para-biblioteca` reescreve o `<chave>.md` a cada rodada, mas não toca no
`<chave>.sinopse.md`. Rascunho sem sinopse é importado do mesmo jeito, e a linha continua em
`sem_sinopse`: o fluxo de cima a pega depois. Página que já tem corpo não recebe a sinopse do
rascunho; para ela, use o `sinopses-gravar`.

### Colunas e lotes

As colunas que o fluxo lê têm padrão do Books e se trocam por opção: `--coluna-url`
(`URL da fonte`), `--coluna-data` (`Data de lançamento`) e `--coluna-autor` (`Author`). A data e o
autor da linha entram no dossiê e conferem o texto no portão: o ano e o sobrenome do autor
precisam aparecer na sinopse.

Em `sinopses-pendentes`, o `--lote` define quantos dossiês cabem em cada arquivo (25 por padrão),
na ordem da data, para repartir entre redatores. O `indice.json` na pasta de saída diz o que há em
cada lote.

## O que o fluxo garante

- **Nada é apagado.** O formato A entra no início e o B depois da seção `Sinopse`; o resto da
  página não é tocado.
- **Rodar de novo é seguro.** Antes de escrever, o comando relê a página ao vivo (outra pessoa pode
  ter escrito depois do dossiê) e pula a que já tem o que o arquivo traria. Depois de escrever,
  relê para conferir.
- **Falha não derruba o lote.** Uma página que não pôde ser lida ou gravada vira erro no fim, com
  uma linha por página; as demais já estão gravadas, e rodar de novo completa o que faltou.
- **O título é exato.** Conta como sinopse apenas o título de nível 2 igual a `Sinopse`; um
  `## Sinopse da edição` não impede a gravação.
- **Ritmo do Notion.** O Notion aceita cerca de três requisições por segundo, então o paralelismo
  padrão é 3 (`--paralelo`). Ler cerca de 900 páginas leva alguns minutos.

## Briefing de quem redige

Você escreve sinopses de obras de uma biblioteca virtual pessoal. Cada sinopse vai para o corpo da
página da obra e precisa dar a quem a abre, em cerca de 30 segundos, **o que a obra é, do que
trata, de quando é e quem é o autor**.

### Regras de fundamentação (as mais importantes)

1. **Só afirme o que o dossiê sustenta**: título, descrição do autor, seções, início e final do
   texto, tags e metadados. O conteúdo vem do dossiê, não da imaginação.
2. Conhecimento externo só entra como contexto histórico amplamente estabelecido e de que você tem
   certeza (por exemplo, "o Rails 2.0 saiu no fim de 2007"). Na dúvida, **omita**. Não invente
   números, citações, nomes, versões, datas nem conclusões que o texto não traz.
3. Não copie frases inteiras do texto; resuma com as suas palavras. Em ficção, sem spoilers além do
   que a orelha do livro já diz.
4. Se o dossiê for pobre demais para uma sinopse honesta, escreva uma versão curta e correta, com
   apenas o que se sabe, e **liste o ID como "material fraco"** no relatório final.
5. Português do Brasil, com todos os acentos. Tom neutro e informativo: sem elogio vazio
   ("incrível", "imperdível"), sem emoji, sem jargão de marketing, sem "Neste artigo, o autor...".
   Varie a abertura entre as sinopses.
6. Nomes de produtos, linguagens, siglas e títulos em inglês ficam como no original.
7. Dossiê de **formato B** traz a "Sinopse atual" da página. Ela é a sua fonte: **não a contradiga**
   nem a copie. Se achar um conflito factual com o que você confirmou, escreva o que confirmou e
   registre o conflito no relatório final.

### Limites do arquivo

- Parágrafo de 70 a 120 palavras (o portão aceita de 55 a 135); arquivo inteiro com até 215
  palavras no formato A e 140 no B.
- Sem `<` nem `>` (o Notion trata como marcação), sem cerca de código, sem links e sem títulos
  além de `## Sinopse` (no formato B, nenhum título).
- As linhas `Quando` e `Autor` são obrigatórias; o ano da obra e o sobrenome do autor precisam
  aparecer no texto. Autor que é comitê (`ISO/IEC JTC1/SC22/WG14 ...`) não tem sobrenome: basta
  uma das siglas.
- Datas por extenso ("2 de setembro de 2026"). Se a coluna de data e o texto divergirem, escreva só
  o que se sustenta (o ano, ou o mês) e diga a divergência em vez de escolher um dia.

### O que mais dá errado

A auditoria das sinopses já gravadas achou os mesmos erros várias vezes. Confira antes de entregar:

- **Tempo inventado em `Quando` e `Contexto`.** "Pouco depois de...", "no mesmo dia da...", "na
  semana seguinte...", "último episódio antes de uma pausa" só valem quando o dossiê ou um fato
  histórico certo sustentam, e o intervalo em dias precisa bater com o calendário. Na dúvida, deixe
  só a data.
- **Relação com outro post ou episódio.** Citar uma continuação ("tem continuação no episódio
  seguinte...") exige que o dossiê diga isso. Sem prova, omita.
- **Jargão do Notion no texto lido por pessoas.** Nunca escreva "a coluna indica...": diga "o
  registro da página" ou "a data registrada".
- **Autoria atribuída a quem só é citado.** Quem foi consultado ou entrevistado não é o autor do
  texto.
- **Número ou data exata que o texto não traz.** Prefira o ano ao dia inventado.

### Como entregar

- Para cada dossiê, grave `<pasta_de_saida>/<id>.md`, com o ID do cabeçalho `### ID:`. Use uma
  pasta para os dossiês `A_lote_*.md` e outra para os `B_lote_*.md`.
- O arquivo contém **somente** o Markdown do formato, sem texto antes nem depois e sem cerca de
  código em volta.
- Não acesse o Notion e não rode nada que altere dados; a gravação é o `sinopses-gravar`.
- Ao terminar, informe só `N sinopses escritas` e, se houver, `material fraco: <ids>` e
  `dúvida factual: <id> — <motivo curto>`.
