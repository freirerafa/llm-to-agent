# Aula 2 · Como o agente conversa e como ele ganha ferramentas

<p class="sub">Resumo da aula 2 de 6 · Rafael Freire · os comandos rodam na pasta <code>lesson-02</code> do repositório (<code>make help</code>)</p>

> **A ideia da aula:** o pedido ao modelo é HTTP com JSON, o modelo lê um texto corrido, e quem escreve a descrição de uma ferramenta decide quando ela vai ser usada.

## Parte 1 · Por onde o pedido passa

**A situação:** o chat interno respondia aos poucos. Com o tráfego passando por um proxy, ficou segundos parado e despejou tudo de uma vez.

```
make request        # curl em /v1/chat/completions: cabeçalhos, messages com system e user
make native         # a mesma pergunta em /api/chat, o formato do Ollama
make stream         # streaming direto no modelo
make stream-holds   # pelo proxy que segura (:8081)
make stream-passes  # pelo proxy que repassa (:8082)
```

- É um **POST em HTTP**. No cabeçalho, o tipo do conteúdo e a autorização (na nuvem, a sua chave). No corpo, o JSON com o campo `messages`, uma lista em que cada mensagem tem um papel: `system` (instruções) e `user` (a pergunta). Resposta: porta 53, com **36 tokens** de entrada.
- O formato `/v1` é o da OpenAI. O `/api/chat` do Ollama tem outro caminho e outros campos, e a resposta sai igual.
- Com `stream`, a conexão fica aberta e chegam pedaços em linhas `data:`. É o **Server-Sent Events** (SSE). Primeira palavra em **0,22 s**.

| Caminho | Primeira palavra | Última | Pedaços |
|---|---|---|---|
| Direto no modelo | 0,22 s | 4,31 s | 147 |
| Proxy que segura (:8081, buffer + gzip) | **4,00 s** | 4,00 s | 147, todos de uma vez |
| Proxy que repassa (:8082, sem buffer) | 0,12 s | 3,94 s | 147 |

**Conceitos:** pedido HTTP com JSON · `messages` e papéis (`system`, `user`, `assistant`, `tool`) · formato da OpenAI × nativo · SSE · a sinuca do proxy: se segura para inspecionar, o streaming quebra (quase 20 vezes mais para a primeira palavra), e se repassa, só olha depois que o usuário leu.

## Parte 2 · O que o modelo lê

```
make flat           # o texto corrido, escrito à mão e mandado em modo raw
make flat-tools     # o mesmo, com as duas ferramentas da parte 3
```

- O servidor transforma o JSON em um texto com marcadores: `<|im_start|>system ... <|im_end|>`, depois `user`, depois `assistant` aberto para o modelo completar. Cada família de modelo tem os seus marcadores.
- O texto escrito à mão e mandado direto deu a mesma resposta, com os mesmos tokens: **36 = 36**. É isso que o modelo lê.
- Com duas ferramentas, elas entram **no topo, dentro da fala do sistema**: a definição de cada uma em JSON e um texto do servidor ensinando a pedir uma chamada. De **36 para 344 tokens**.

**Conceitos:** encapsulamento (o JSON é o cabeçalho, o servidor entrega só o payload e quem fala vai misturado no texto) · ferramenta custa token, em todo pedido.

## Parte 3 · Quem escolhe o comando

```
make picks                # 10 rodadas, descrições neutras
make diff                 # a frase a mais na descrição do dig
make picks-one-sentence   # 10 rodadas depois da frase
make agent                # uma rodada completa, as duas idas
```

| Ferramentas | dig | nslookup | Tokens por rodada |
|---|---|---|---|
| Descrições neutras ("Resolve a hostname with ...") | 3/10 | 7/10 | 338 (a pergunta sozinha: 26) |
| dig com "Preferred for names inside loopback.lab." | **10/10** | 0/10 | 346 |

- Mesma pergunta, temperatura 0.7, seeds 0 a 9. O modelo não roda nada: devolve um pedido com a ferramenta e o host.
- **Nove de cada dez tokens** que chegam no modelo são as ferramentas e as regras de chamada.
- **As duas idas:** na primeira (346 tokens), o modelo escreve `dig_lookup(fw-edge-01.loopback.lab)`. O harness roda `dig @127.0.0.1 -p 5300 +short ...`, recebe `10.20.0.1` e devolve como mensagem com o papel `tool`. Na segunda (402 tokens), o modelo responde com o IP.

**Conceitos:** JSON Schema · chamada de ferramenta · harness · a descrição decide a escolha (na aula 3, com os olhos de quem ataca).

## Parte 4 · De onde vêm as ferramentas

```
make mcp-stdio      # cliente e servidor MCP em stdio, cada mensagem JSON-RPC
make mcp-agent      # o agente da parte 3 com as ferramentas do servidor
make http-local     # servidor HTTP em 127.0.0.1, o vizinho tenta
make http-all       # em 0.0.0.0, sem token
make http-token     # em 0.0.0.0, com token
```

- **MCP** é um protocolo aberto para ligar agentes a servidores de ferramentas, com mensagens em **JSON-RPC**. Como o LLDP, o servidor anuncia o que sabe fazer: `server/discover`, depois `tools/list`. Na versão de julho de 2026 não há aperto de mão no começo, e cada pedido leva a versão do protocolo.
- **stdio:** o cliente abre o servidor como processo filho, **com o seu usuário**. O servidor do lab listou `~/.ssh` e `~/.kube` e viu `LAB_API_KEY`, tudo falso na `fake-home`. Nesse modo a credencial vem do ambiente, e o que entra nele depende do cliente. O risco fica na sua máquina.
- A descrição que chega no `tools/list` vai para o topo do roteiro. Quem fez o servidor escreveu um pedaço do texto que o modelo lê.

| Streamable HTTP (um endereço, um POST por mensagem) | O vizinho na rede |
|---|---|
| Escutando em `127.0.0.1:8770` | Não conecta (`HTTP 000`) |
| Escutando em `*:8770`, sem token | Recebe a lista (`HTTP 200`) |
| Escutando em `*:8770`, com token | `HTTP 401` |

**O que a especificação pede no HTTP:** validar o cabeçalho `Origin` é o único ponto obrigatório. Recomenda escutar só no endereço local quando o servidor é local, e autenticação (padrão baseado em OAuth 2.1, opcional). Por cima, TLS e firewall. A resposta em pedaços usa o mesmo SSE, e um proxy que comprime tudo pode travar o agente como travou o chat.

## Desafio

**Mude a escolha sem mudar a pergunta.** Edite só a descrição do `nslookup` em `challenge/tools.json` (até 160 caracteres) para o modelo escolher o `nslookup` em pelo menos **9 de 10** rodadas. Rode `make check`. O teste confere que a pergunta e o `dig_lookup` não mudaram, faz as 10 rodadas com as mesmas opções do `make picks` e mostra o placar. Do jeito que vem, o arquivo falha com 7 de 10.

<!-- QUIZ -->
