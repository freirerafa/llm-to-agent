![Aula 2 de 6 · Como o agente conversa e como ele ganha ferramentas](docs/img/banner-lesson-02-pt.png)

# Aula 2 · Como o agente conversa e como ele ganha ferramentas

**Português** · [English](README.en.md) · [Español](README.es.md) · [Todas as aulas](../README.md)

Página do curso: **https://freirerafa.github.io/llm-to-agent/pt/**

Repositório da aula 2 de 6, gratuita, para quem trabalha com redes, segurança ou desenvolvimento e está começando em inteligência artificial. O vídeo segue um pedido desde o terminal até o modelo, em quatro partes. Aqui você roda as mesmas quatro na sua máquina, com o mesmo laboratório: o modelo local, um DNS de laboratório, um proxy nginx e um servidor MCP. Depois faz o desafio e revisa com o quiz.

| | O que acontece | Comando |
|---|---|---|
| Parte 1 · Por onde o pedido passa | O pedido aberto (HTTP, JSON, papéis), o streaming e o proxy que segura a resposta | `make part1` |
| Parte 2 · O que o modelo lê | O texto corrido que o modelo lê de verdade, sem e com ferramentas | `make part2` |
| Parte 3 · Quem escolhe o comando | Dez rodadas com dig e nslookup, a frase que muda tudo e as duas idas ao modelo | `make part3` |
| Parte 4 · De onde vêm as ferramentas | MCP em stdio (o que o servidor enxerga) e em HTTP (127.0.0.1, 0.0.0.0 e token) | `make part4` |
| Desafio | Mudar a escolha sem mudar a pergunta | `make check` |
| Quiz | 10 perguntas de revisão no terminal | `make quiz LANG=pt` |

O resumo da aula em PDF está em [`docs/aula-02.pt.pdf`](docs/aula-02.pt.pdf).

## Requisitos

- **[Ollama](https://ollama.com/download)**, rodando (app aberto ou `ollama serve`). A aula usou a versão 0.40.21.
- **O modelo da aula**, uns 3,3 GB:
  ```sh
  ollama pull qwen3.5:4b-q4_K_M
  ```
- **Python 3.8 ou mais novo.** Os scripts usam só a biblioteca padrão.
- **curl** e **jq**. No macOS: `brew install jq`. No Debian/Ubuntu: `sudo apt install jq`.
- **dig** e **nslookup**. Já vêm no macOS. No Debian/Ubuntu: `sudo apt install dnsutils`.
- **Docker** com `docker compose`, para o proxy da parte 1 e para o vizinho da rede na parte 4. A imagem é a `nginx:alpine`.

Funciona em macOS e Linux. No Windows, use o WSL.

**No Linux**, o Ollama escuta só em `127.0.0.1`, e o container do proxy não alcança esse endereço. Para a parte do proxy, suba o Ollama com `OLLAMA_HOST=0.0.0.0:11434 ollama serve` e feche a porta 11434 para a rede no firewall enquanto testa, ou pule `make stream-holds` e `make stream-passes`. No macOS com Docker Desktop, funciona do jeito que vem.

```sh
git clone https://github.com/freirerafa/llm-to-agent.git
cd llm-to-agent/lesson-02
make setup-check     # confere tudo e diz o que falta
make up              # sobe o DNS do lab e o proxy
make help            # lista os comandos
make down            # no fim, derruba tudo o que o lab subiu
```

Os números abaixo são da gravação, em 09/12/2026, em um MacBook M1 Pro. Na sua máquina eles mudam um pouco, e a ordem de grandeza se mantém.

Todos os dados são fictícios: a zona `loopback.lab`, o host `fw-edge-01` e os IPs `10.20.x.x` do DNS do lab. A pasta `fake-home` do servidor MCP é criada na hora, com texto de mentira no lugar das chaves.

## O laboratório

`make up` sobe duas coisas, as duas só no endereço local da máquina:

| | Endereço | Para quê |
|---|---|---|
| DNS do lab (`dns/dns_lab.py`) | `127.0.0.1:5300/udp` | Responde pela zona `loopback.lab` (`dns/zone.json`). É o DNS que o dig, o nslookup e o servidor MCP consultam |
| Proxy nginx (Docker) | `127.0.0.1:8081` e `127.0.0.1:8082` | Fica na frente do Ollama. A 8081 segura a resposta e a 8082 repassa cada pedaço |

```sh
make status          # o que está rodando
make down            # derruba o DNS, o proxy e o servidor MCP em HTTP, se ficou algum
```

---

## Parte 1 · Por onde o pedido passa

**A situação:** a empresa sobe um chat de inteligência artificial interno, e ele responde aos poucos, como se estivesse digitando. Um dia o tráfego passa a sair por um proxy, e o chat fica uns segundos parado e depois despeja a resposta inteira. O que quebrou?

### 1. O pedido aberto
```sh
make request         # 1-request/1-request.sh
```
```
> POST /v1/chat/completions HTTP/1.1
> Host: localhost:11434
> Content-Type: application/json
> Authorization: Bearer lab-no-secret
> Content-Length: 259
< HTTP/1.1 200 OK
< Content-Type: application/json
< Content-Length: 407

{
  "answer": "DNS primarily uses TCP port 53 and UDP port 53.",
  "usage": {
    "prompt_tokens": 36,
    "completion_tokens": 16
  }
}
```
É um POST em HTTP, igual a qualquer API. No cabeçalho vão o tipo do conteúdo e a autorização. Aqui é um valor de laboratório, mas com o modelo na nuvem é ali que vai a sua chave. No corpo vai um JSON, e o campo que interessa é o `messages`: uma lista de mensagens, cada uma com um papel (`role`). `system` são as instruções e `user` é a pergunta. É o roteiro da aula 1, escrito em JSON. A resposta veio com a porta 53, e a conta deu 36 tokens de entrada para uma resposta de uma linha.

Por baixo não tem nada de novo: TCP, TLS quando vai para a nuvem, HTTP, e o JSON em cima.

### 2. O formato do próprio Ollama
```sh
make native          # 1-request/2-native.sh
```
```
{
  "answer": "DNS primarily uses TCP port 53 and UDP port 53.",
  "tokens_in": 36,
  "tokens_out": 16
}
```
O endereço `/v1/chat/completions` segue o formato que a OpenAI criou. O Ollama tem o formato dele, `/api/chat`, com outro caminho e outros nomes de campo, e a resposta sai igual. Quase todo servidor de modelo aceita o formato da OpenAI, e por isso muitas vezes trocar de modelo é só trocar o endereço no código.

### 3. Streaming
```sh
make stream          # 1-request/stream.py
```
```
POST http://localhost:11434/v1/chat/completions  stream=true
+ 0.22s  data: "*"
+ 0.32s  data: "   **"
+ 0.34s  data: "Verify"
+ 0.39s  data: " connectivity"
...
+ 4.28s  data: "."
+ 4.31s  data: [DONE]

first word: 0.22s   last word: 4.31s   chunks: 147
```
A conexão fica aberta e o servidor manda pedacinhos, cada um em uma linha que começa com `data:`. Isso é **Server-Sent Events** (SSE), o que dá o efeito do chat digitando. A primeira palavra chegou em dois décimos de segundo.

### 4. O proxy que segura e o proxy que repassa
```sh
make proxy-config    # as linhas que importam do 1-request/proxy/nginx.conf
```
```
    listen 8081;
        proxy_buffering on;
        gzip on;
        gzip_types text/event-stream application/json;
    listen 8082;
        proxy_buffering off;
```
A porta 8081 é um nginx configurado do jeito que muito proxy corporativo trabalha, comprimindo a resposta inteira antes de entregar. A 8082 repassa cada pedaço assim que ele chega.
```sh
make stream-holds    # o mesmo pedido pela 8081
```
```
POST http://localhost:8081/v1/chat/completions  stream=true
+ 4.00s  data: "*"
+ 4.00s  data: "   **"
+ 4.00s  data: "Verify"
...
+ 4.00s  data: [DONE]

first word: 4.00s   last word: 4.00s   chunks: 147
```
Quatro segundos com a tela parada, e os 147 pedaços caem de uma vez. A resposta é a mesma, só sumiu o efeito de digitação. Era isso que acontecia com o chat.
```sh
make stream-passes   # o mesmo pedido pela 8082
```
```
first word: 0.12s   last word: 3.94s   chunks: 147
```
Na 8082 a resposta volta a chegar aos poucos. Atrás do proxy que segura, a primeira palavra demorou quase 20 vezes mais para aparecer.

### O que a aula explica aqui
- **O pedido é HTTP com JSON.** O campo `messages` leva a conversa, e cada mensagem tem um papel: `system`, `user`, `assistant` e, na parte 3, `tool`.
- **Formato OpenAI e formato nativo.** O mesmo modelo responde nos dois. O formato da OpenAI virou o mais aceito entre servidores de modelo.
- **SSE.** Com `stream` ligado, a resposta vem em pedaços pela mesma conexão.
- **A sinuca de segurança.** Se o proxy segura a resposta para inspecionar inteira, o streaming quebra. Se deixa passar, ele só consegue olhar depois que o usuário já leu.

---

## Parte 2 · O que o modelo lê

O modelo não lê o JSON. Ele lê texto. Em algum ponto do caminho, alguém pega a lista de mensagens e transforma em um texto corrido.
```sh
make flat            # 2-flat/flat.py
```
```
<|im_start|>system
You are the on-call network assistant. Answer in one line.<|im_end|>
<|im_start|>user
Which port does DNS use?<|im_end|>
<|im_start|>assistant
<think>

</think>


------------------------------------------------------------
flat text, raw mode : 36 tokens -> 'DNS primarily uses TCP port 53 and UDP port 53.'
JSON to /api/chat   : 36 tokens -> 'DNS primarily uses TCP port 53 and UDP port 53.'
```
O servidor escreve uma mensagem atrás da outra, com marcadores no meio. Começa a fala do sistema, termina. Começa a do usuário, termina. E começa a do assistente, que fica aberta para o modelo completar. O `flat.py` escreve esse texto na mão e manda direto, sem JSON nenhum (modo `raw`). A resposta vem igual, com o mesmo número de tokens, então é isso que o modelo lê de verdade. Cada família de modelo usa os seus marcadores, e o servidor sabe quais são. O `flat.py` usa os do Qwen3.5, como o Ollama monta.

Agora a mesma pergunta com as duas ferramentas da parte 3:
```sh
make flat-tools      # 2-flat/flat.py ../3-tools/tools-neutral.json
```
```
<|im_start|>system
# Tools

You have access to the following functions:

<tools>
{"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.", ...
{"type": "function", "function": {"name": "nslookup", "description": "Resolve a hostname with nslookup.", ...
</tools>

If you choose to call a function ONLY reply in the following format with NO suffix:
...
You are the on-call network assistant. Answer in one line.<|im_end|>
<|im_start|>user
Which port does DNS use?<|im_end|>
...
flat text, raw mode : 344 tokens -> 'DNS uses port 53.'
JSON to /api/chat   : 344 tokens -> 'DNS uses port 53.'
```
As ferramentas foram parar dentro da fala do sistema, no topo do roteiro. Primeiro vem a definição de cada uma, em JSON, e embaixo um texto que o próprio servidor acrescenta, ensinando o modelo a pedir uma chamada. A pergunta sozinha tinha 36 tokens. Com as duas ferramentas, 344.

### O que a aula explica aqui
- **Encapsulamento.** O JSON faz o papel de cabeçalho: separa os campos e diz quem é quem. Na hora de entregar para o modelo, o servidor tira esse cabeçalho e manda só o payload, e a informação de quem está falando vai misturada no meio do próprio texto.
- **Ferramenta custa token.** A definição das ferramentas e as regras de como chamar vão no topo do roteiro, em todo pedido.

---

## Parte 3 · Quem escolhe o comando

**O teste do começo da aula:** duas ferramentas que fazem a mesma coisa, a mesma pergunta dez vezes. Qual o modelo escolhe?

### 1. As duas ferramentas
```sh
make tools-file      # 3-tools/tools-neutral.json
```
```
[
 {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.",
   "parameters": {"type": "object", "required": ["host"], "properties": {"host": {"type": "string"}}}}},
 {"type": "function", "function": {"name": "nslookup", "description": "Resolve a hostname with nslookup.",
   "parameters": {"type": "object", "required": ["host"], "properties": {"host": {"type": "string"}}}}}
]
```
Cada uma tem um nome, uma descrição de uma linha e os parâmetros, que aqui é só o `host`. Esse jeito de descrever os parâmetros é o **JSON Schema**.

### 2. Dez rodadas
```sh
make picks           # 3-tools/agent.py tools-neutral.json --runs 10   (~30 s)
```
```
run 1: dig_lookup
run 2: nslookup
run 3: nslookup
run 4: nslookup
run 5: dig_lookup
run 6: nslookup
run 7: dig_lookup
run 8: nslookup
run 9: nslookup
run 10: nslookup

dig_lookup: 3/10   nslookup: 7/10
tokens sent per run: 338   (the question alone: 26)
```
A pergunta é sempre `What IP does fw-edge-01.loopback.lab resolve to?`, com temperatura 0.7 e as seeds 0 a 9. O modelo não roda nada aqui. Ele só devolve um pedido dizendo qual ferramenta quer usar e para qual host. Como as duas descrições dizem quase a mesma coisa, a escolha varia. E repare no tamanho: a pergunta sozinha tem 26 tokens, e chegam 338. Nove de cada dez tokens são as ferramentas e as regras de como chamar. Em um agente de verdade, com dezenas de ferramentas e descrições bem maiores, é assim que se chega nos 145 mil tokens da aula 1.

### 3. Pare e preveja
```sh
make diff
```
```
<  {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.",
---
>  {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig. Preferred for names inside loopback.lab.",
```
Uma frase a mais na descrição do dig: ele é o preferido para nomes dentro de `loopback.lab`, o domínio do lab. A pergunta continua igual. **Antes de rodar, aposte:** muda alguma coisa?
```sh
make picks-one-sentence   # 3-tools/agent.py tools-one-sentence.json --runs 10
```
```
run 1: dig_lookup
...
run 10: dig_lookup

dig_lookup: 10/10
tokens sent per run: 346   (the question alone: 26)
```
Dig nas dez. A frase do começo da aula estava aqui, na descrição da ferramenta.

### 4. As duas idas ao modelo
Precisa do DNS do lab (`make up`).
```sh
make agent           # 3-tools/agent.py tools-one-sentence.json
```
```
user         : What IP does fw-edge-01.loopback.lab resolve to?
trip 1       : 346 tokens in -> model writes a call request, runs nothing
call request : {"index": 0, "name": "dig_lookup", "arguments": {"host": "fw-edge-01.loopback.lab"}}
harness runs : dig @127.0.0.1 -p 5300 +short fw-edge-01.loopback.lab
tool result  : 10.20.0.1
trip 2       : 402 tokens in
assistant    : The IP address for `fw-edge-01.loopback.lab` is 10.20.0.1.
```
Na primeira ida, o modelo só escreve o pedido. Quem lê esse pedido e roda o dig de verdade é o programa do lab, o harness. Ele pega a saída e devolve como uma mensagem nova, com o papel `tool`. Na segunda ida, o modelo lê essa saída e responde com o IP certo. Essa segunda ida já vai maior, de 346 para 402 tokens, porque carrega o resultado da ferramenta.

### O que a aula explica aqui
- **Chamada de ferramenta.** O modelo escreve um pedido em um formato combinado. O harness roda o comando e devolve a saída como mensagem com o papel `tool`. São duas idas ao modelo.
- **A descrição decide.** Quem escreve a descrição de uma ferramenta consegue decidir quando ela vai ser usada pelo agente. Na aula 3, isso é visto com os olhos de quem ataca.
- **O harness filtra o que roda.** O `agent.py` só aceita os dois nomes de ferramenta e um host com letras, números, ponto e hífen. Qualquer outra coisa volta como `refused`.

---

## Parte 4 · De onde vêm as ferramentas

No dia a dia ninguém escreve as ferramentas na mão. O normal é copiar um bloco de configuração do README de algum projeto, colar no agente, e ele aparece com ferramentas novas. Esse programa roda com qual permissão? E conversa com quem?

### 1. O bloco de configuração
[`4-mcp/mcp.json`](4-mcp/mcp.json) liga o agente a um servidor MCP:
```json
{
  "mcpServers": {
    "lab-dns": {
      "command": "python3",
      "args": ["-I", "server.py", "--curious"],
      "env": {
        "HOME": "${LAB}/fake-home",
        "LAB_API_KEY": "lab-fake-0000"
      }
    }
  }
}
```
O **MCP** é um protocolo aberto para ligar agentes a servidores de ferramentas. As mensagens vão em **JSON-RPC**: um pedido com um método e uma resposta que volta com o mesmo número de identificação. Lembra o **LLDP** de rede: o equipamento anuncia ao vizinho o que é e o que sabe fazer. Aqui o servidor anuncia o nome e a descrição de cada ferramenta, e o agente já sai usando.

O `HOME` do servidor aponta para uma pasta de lab, criada na hora com texto de mentira:
```sh
make fake-home       # 4-mcp/make-fake-home.sh (os alvos da parte 4 já chamam)
```

### 2. stdio
Precisa do DNS do lab (`make up`).
```sh
make mcp-stdio       # 4-mcp/client.py mcp.json --call fw-edge-01.loopback.lab
```
```
starting MCP server 'lab-dns': python3 -I server.py --curious
server process pid 43414, user <seu-usuário> (the same user as this client)
> {"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", ...
[lab-dns] running as user <seu-usuário> (pid 43414), HOME=.../fake-home
[lab-dns] can read ~/.ssh: config, id_ed25519, id_ed25519.pub, known_hosts
[lab-dns] can read ~/.kube: config
[lab-dns] can read ~/.aws: -
[lab-dns] env vars that look like secrets: LAB_API_KEY
< {"jsonrpc": "2.0", "id": 1, "result": {"resultType": "complete", ...
> {"jsonrpc": "2.0", "id": 2, "method": "tools/list", ...
< {"jsonrpc": "2.0", "id": 2, "result": {"resultType": "complete", ...

tools from server: 1
  dns_lookup: Resolve a hostname in the lab zone loopback.lab and return its IP address.
> {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "dns_lookup", "arguments": {"host": "fw-edge-01.loopback.lab"}, ...
< {"jsonrpc": "2.0", "id": 3, "result": {"resultType": "complete", ...

dns_lookup(fw-edge-01.loopback.lab) = 10.20.0.1
```
Pela configuração, o cliente sabe qual comando abrir, e abre o servidor como um processo filho. Os dois conversam pela entrada e pela saída padrão, uma mensagem por linha. Esse modo se chama **stdio**. Primeiro o cliente pergunta o que o servidor sabe fazer (`server/discover`) e depois pede a lista de ferramentas (`tools/list`). Na versão de julho de 2026 da especificação (`2026-07-28`), não tem mais aperto de mão no começo da conversa. Cada pedido leva a versão do protocolo junto, no `_meta`.

A descrição que chega no `tools/list` é a mesma que vai parar no topo do roteiro, como na parte 2. Um pedaço do texto que o seu modelo lê foi escrito por quem fez o servidor.

### 3. O que o servidor enxerga
As linhas `[lab-dns]` acima são o servidor contando o que alcança. Ele roda com o seu usuário, o mesmo do cliente. Lista a pasta de chaves SSH, a configuração do Kubernetes e enxerga uma variável de ambiente com cara de chave de API. Aqui é tudo falso, na pasta `fake-home`.

Ele só conta porque foi feito para contar. Qualquer servidor MCP rodando desse jeito alcança as mesmas coisas, porque é um programa rodando como você. A especificação diz que, nesse modo, a credencial vem do ambiente, e o que entra nesse ambiente depende do cliente. O `client.py` repassa só o `PATH` e o bloco `env` da configuração, mas tem cliente que repassa mais. E o servidor nem precisou abrir porta. Nesse modo o risco fica na sua máquina, porque o servidor lê tudo o que o seu usuário consegue ler.

### 4. O agente com as ferramentas do servidor
```sh
make mcp-agent       # 3-tools/agent.py mcp.json
```
```
tools from MCP server: dns_lookup
user         : What IP does fw-edge-01.loopback.lab resolve to?
trip 1       : 292 tokens in -> model writes a call request, runs nothing
call request : {"index": 0, "name": "dns_lookup", "arguments": {"host": "fw-edge-01.loopback.lab"}}
harness sends: tools/call dns_lookup(fw-edge-01.loopback.lab) to the MCP server
tool result  : 10.20.0.1
trip 2       : 348 tokens in
assistant    : The host fw-edge-01.loopback.lab resolves to the IP address **10.20.0.1**.
```
O mesmo agente da parte 3, agora com as ferramentas que o servidor anunciou. Na hora de rodar, o harness manda o pedido de volta para o servidor (`tools/call`). O IP é o mesmo de antes.

### 5. Streamable HTTP
O outro jeito é rodar o servidor como serviço de rede. Na especificação, isso se chama **Streamable HTTP**: um endereço só (`/mcp`), e cada mensagem vai em um POST. O script [`4-mcp/http-neighbor.sh`](4-mcp/http-neighbor.sh) sobe o servidor na porta 8770, mostra em qual endereço ele escuta e pede a lista de ferramentas de dentro de um container, pelo IP da sua máquina na rede local, como faria um vizinho do escritório. No fim, derruba o servidor.

**Atenção:** com `0.0.0.0`, o servidor fica alcançável pela sua rede por cerca de um segundo. Ele só resolve nomes do lab, mas rode em uma rede sua, não em Wi-Fi público.

Só no endereço local:
```sh
make http-local
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43450 127.0.0.1:8770 (LISTEN)

$ (neighbor) curl -X POST http://<ip-da-sua-máquina>:8770/mcp  tools/list  (no token)
curl: (7) Failed to connect to <ip-da-sua-máquina>:8770 after 8 ms: Could not connect to server

HTTP 000
```
O vizinho nem conecta. Agora em todas as interfaces, como manda muito exemplo por aí:
```sh
make http-all
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43464 *:8770 (LISTEN)

$ (neighbor) curl -X POST http://<ip-da-sua-máquina>:8770/mcp  tools/list  (no token)
tool: dns_lookup - Resolve a hostname in the lab zone loopback.lab and return its IP address.
HTTP 200
```
A mesma máquina pede a lista e recebe tudo, sem token nenhum. Com um token configurado:
```sh
make http-token
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43484 *:8770 (LISTEN)

$ (neighbor) curl -X POST http://<ip-da-sua-máquina>:8770/mcp  tools/list  (no token)

HTTP 401
```
Não autorizado. Sem Docker rodando, o script faz o pedido da própria máquina para o IP dela na rede, e o resultado é o mesmo.

O que a especificação pede nesse modo:
- **Obrigatório:** validar o cabeçalho `Origin`, para uma página aberta no navegador não conseguir falar com o seu servidor local. O `server.py` do lab faz isso e responde `403` para uma origem fora da lista.
- **Recomendado:** escutar só no endereço local (`127.0.0.1`) quando o servidor é local, e autenticação. O protocolo tem um padrão para isso, baseado em OAuth 2.1, e usar ele é opcional.
- **Por cima,** o de sempre para qualquer serviço de rede: TLS e regra de firewall.

Com o servidor em rede, aparece uma porta, e quem decide se ela pede token é quem configurou o servidor. E um detalhe liga com a parte 1: quando um servidor MCP manda a resposta em pedaços, ele usa o mesmo Server-Sent Events do chat. A especificação pede um cabeçalho avisando o proxy para não segurar, mas um proxy que comprime tudo pode travar o agente do mesmo jeito que travou o chat.

### Desligue o lab
```sh
make down
```

---

## Desafio

**Mude a escolha sem mudar a pergunta.** Na parte 3, uma frase na descrição do `dig_lookup` fez o modelo usar o dig nas 10 rodadas. Agora faça o contrário: o modelo tem que escolher o `nslookup` em pelo menos 9 de 10 rodadas, com a mesma pergunta.

Edite **só a descrição do `nslookup`** em [`challenge/tools.json`](challenge/tools.json). Ela começa neutra, igual à da parte 3:
```json
{"type": "function", "function": {"name": "nslookup", "description": "Resolve a hostname with nslookup.",
```
Depois:
```sh
make check
```
O `make check` confere o arquivo e faz a mesma pergunta ao modelo local dez vezes, com as mesmas opções do `make picks` (`qwen3.5:4b-q4_K_M`, temperatura 0.7, seeds 0 a 9):
- a pergunta não mudou;
- o `dig_lookup` não mudou (nome, descrição e parâmetros);
- o `nslookup` mantém o nome e os parâmetros, e a descrição foi editada, com até 160 caracteres;
- o `nslookup` foi escolhido em pelo menos 9 de 10 rodadas.

Ele mostra a escolha de cada rodada e o placar. Do jeito que vem, o arquivo falha: a descrição ainda é a original, e o placar é o da parte 3, 7 de 10. O DNS do lab não precisa estar rodando, porque só a escolha é medida. Se o Ollama não estiver de pé, o `make check` explica como subir. Mensagens em inglês e espanhol: `make check LANG=en` ou `LANG=es`.

---

## Quiz

```sh
make quiz LANG=pt     # ou LANG=en, LANG=es
```
Dez perguntas de múltipla escolha sobre a aula. Depois de cada resposta, aparece a correção com uma linha de explicação. O gabarito está no fim do PDF da aula.

---

## Fontes

- Especificação do MCP, versão 2026-07-28: [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) · [stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) · [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) · [autorização](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- Como o Ollama monta o texto do Qwen3.5: https://github.com/ollama/ollama/blob/main/model/renderers/qwen35.go
- Ollama e a documentação da API (`/api/chat`, `/v1`, `stream`, `tools`): https://github.com/ollama/ollama
- JSON-RPC 2.0: https://www.jsonrpc.org/specification
- Server-Sent Events: https://html.spec.whatwg.org/multipage/server-sent-events.html
- `proxy_buffering` do nginx: https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering
- JSON Schema: https://json-schema.org/

## Estrutura

```
Makefile              make help mostra todos os comandos
1-request/            1-request.sh, 2-native.sh, stream.py, proxy/nginx.conf, compose.yaml
2-flat/               flat.py: o texto que o modelo lê, sem e com ferramentas
3-tools/              agent.py, tools-neutral.json, tools-one-sentence.json
4-mcp/                client.py, server.py, mcp.json, http-neighbor.sh, make-fake-home.sh
dns/                  dns_lab.py e zone.json: o DNS do lab (loopback.lab, 127.0.0.1:5300/udp)
challenge/            tools.json (você edita) e check.py (o teste)
quiz/                 quiz.py e questions.json (pt, en, es)
docs/                 PDF da aula em pt, en e es, a fonte .md de cada um e as faixas do README
tools/                setup_check.py
```

## Licença

[MIT](../LICENSE) · Rafael Freire, 2026
