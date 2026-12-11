![Clase 2 de 6 · Cómo conversa el agente y cómo obtiene herramientas](docs/img/banner-lesson-02-es.png)

# Clase 2 · Cómo conversa el agente y cómo obtiene herramientas

[Português](README.md) · [English](README.en.md) · **Español** · [Todas las clases](../README.md)

Página del curso: **https://freirerafa.github.io/llm-to-agent/es/**

Repositorio de la clase 2 de 6, gratuita, para quienes trabajan con redes, seguridad o desarrollo y están empezando en inteligencia artificial. El video sigue un pedido desde la terminal hasta el modelo, en cuatro partes. Aquí corres las mismas cuatro en tu máquina, con el mismo laboratorio: el modelo local, un DNS de laboratorio, un proxy nginx y un servidor MCP. Después haces el desafío y repasas con el quiz.

| | Qué pasa | Comando |
|---|---|---|
| Parte 1 · Por dónde pasa el pedido | El pedido abierto (HTTP, JSON, roles), el streaming y el proxy que retiene la respuesta | `make part1` |
| Parte 2 · Qué lee el modelo | El texto corrido que el modelo lee de verdad, sin y con herramientas | `make part2` |
| Parte 3 · Quién elige el comando | Diez rondas con dig y nslookup, la frase que lo cambia todo y las dos idas al modelo | `make part3` |
| Parte 4 · De dónde vienen las herramientas | MCP en stdio (lo que ve el servidor) y en HTTP (127.0.0.1, 0.0.0.0 y token) | `make part4` |
| Desafío | Cambiar la elección sin cambiar la pregunta | `make check` |
| Quiz | 10 preguntas de repaso en la terminal | `make quiz LANG=es` |

El resumen de la clase en PDF está en [`docs/aula-02.es.pdf`](docs/aula-02.es.pdf).

## Requisitos

- **[Ollama](https://ollama.com/download)**, corriendo (app abierta u `ollama serve`). La clase usó la versión 0.40.21.
- **El modelo de la clase**, unos 3,3 GB:
  ```sh
  ollama pull qwen3.5:4b-q4_K_M
  ```
- **Python 3.8 o más nuevo.** Los scripts usan solo la biblioteca estándar.
- **curl** y **jq**. En macOS: `brew install jq`. En Debian/Ubuntu: `sudo apt install jq`.
- **dig** y **nslookup**. Ya vienen en macOS. En Debian/Ubuntu: `sudo apt install dnsutils`.
- **Docker** con `docker compose`, para el proxy de la parte 1 y para el vecino de la red en la parte 4. La imagen es `nginx:alpine`.

Funciona en macOS y Linux. En Windows, usa WSL.

**En Linux**, Ollama escucha solo en `127.0.0.1`, y el contenedor del proxy no llega a esa dirección. Para la parte del proxy, levanta Ollama con `OLLAMA_HOST=0.0.0.0:11434 ollama serve` y cierra el puerto 11434 hacia la red en el firewall mientras pruebas, o salta `make stream-holds` y `make stream-passes`. En macOS con Docker Desktop, funciona tal como viene.

```sh
git clone https://github.com/freirerafa/llm-to-agent.git
cd llm-to-agent/lesson-02
make setup-check     # revisa todo y dice qué falta
make up              # levanta el DNS del lab y el proxy
make help            # lista los comandos
make down            # al final, apaga todo lo que levantó el lab
```

Los números de abajo son de la grabación, el 09/12/2026, en una MacBook M1 Pro. En tu máquina cambian un poco, y el orden de magnitud se mantiene.

Todos los datos son ficticios: la zona `loopback.lab`, el host `fw-edge-01` y las IPs `10.20.x.x` del DNS del lab. La carpeta `fake-home` del servidor MCP se crea en el momento, con texto inventado en lugar de las claves.

## El laboratorio

`make up` levanta dos cosas, las dos solo en la dirección local de la máquina:

| | Dirección | Para qué |
|---|---|---|
| DNS del lab (`dns/dns_lab.py`) | `127.0.0.1:5300/udp` | Responde por la zona `loopback.lab` (`dns/zone.json`). Es el DNS que consultan dig, nslookup y el servidor MCP |
| Proxy nginx (Docker) | `127.0.0.1:8081` y `127.0.0.1:8082` | Queda delante de Ollama. El 8081 retiene la respuesta y el 8082 deja pasar cada pedazo |

```sh
make status          # qué está corriendo
make down            # apaga el DNS, el proxy y el servidor MCP en HTTP, si quedó alguno
```

---

## Parte 1 · Por dónde pasa el pedido

**La situación:** una empresa levanta un chat de inteligencia artificial interno, y responde de a poco, como si estuviera escribiendo. Un día el tráfico empieza a salir por un proxy, y el chat se queda unos segundos quieto y después suelta la respuesta entera. ¿Qué se rompió?

### 1. El pedido abierto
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
Es un POST en HTTP, como cualquier API. En la cabecera van el tipo de contenido y la autorización. Aquí es un valor de laboratorio, pero con el modelo en la nube ahí va tu clave. En el cuerpo va un JSON, y el campo que importa es `messages`: una lista de mensajes, cada uno con un rol (`role`). `system` son las instrucciones y `user` es la pregunta. Es el guion de la clase 1, escrito en JSON. La respuesta vino con el puerto 53, y la cuenta dio 36 tokens de entrada para una respuesta de una línea.

Debajo no hay nada nuevo: TCP, TLS cuando va a la nube, HTTP, y el JSON arriba.

### 2. El formato propio de Ollama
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
La dirección `/v1/chat/completions` sigue el formato que creó OpenAI. Ollama tiene el suyo, `/api/chat`, con otra ruta y otros nombres de campo, y la respuesta sale igual. Casi todo servidor de modelos acepta el formato de OpenAI, y por eso muchas veces cambiar de modelo es solo cambiar la dirección en el código.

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
La conexión queda abierta y el servidor va mandando pedacitos, cada uno en una línea que empieza con `data:`. Eso es **Server-Sent Events** (SSE), lo que da el efecto del chat escribiendo. La primera palabra llegó en dos décimas de segundo.

### 4. El proxy que retiene y el proxy que deja pasar
```sh
make proxy-config    # las líneas que importan de 1-request/proxy/nginx.conf
```
```
    listen 8081;
        proxy_buffering on;
        gzip on;
        gzip_types text/event-stream application/json;
    listen 8082;
        proxy_buffering off;
```
El puerto 8081 es un nginx configurado como trabaja mucho proxy corporativo, comprimiendo la respuesta entera antes de entregarla. El 8082 deja pasar cada pedazo apenas llega.
```sh
make stream-holds    # el mismo pedido por el 8081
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
Cuatro segundos con la pantalla quieta, y los 147 pedazos caen de una vez. La respuesta es la misma, solo desapareció el efecto de escritura. Eso era lo que le pasaba al chat.
```sh
make stream-passes   # el mismo pedido por el 8082
```
```
first word: 0.12s   last word: 3.94s   chunks: 147
```
En el 8082 la respuesta vuelve a llegar de a poco. Detrás del proxy que retiene, la primera palabra tardó casi 20 veces más en aparecer.

### Lo que la clase explica aquí
- **El pedido es HTTP con JSON.** El campo `messages` lleva la conversación, y cada mensaje tiene un rol: `system`, `user`, `assistant` y, en la parte 3, `tool`.
- **Formato de OpenAI y formato nativo.** El mismo modelo responde en los dos. El formato de OpenAI se volvió el más aceptado entre los servidores de modelos.
- **SSE.** Con `stream` activado, la respuesta llega en pedazos por la misma conexión.
- **El aprieto de seguridad.** Si el proxy retiene la respuesta para inspeccionarla entera, el streaming se rompe. Si la deja pasar, solo puede mirarla cuando el usuario ya la leyó.

---

## Parte 2 · Qué lee el modelo

El modelo no lee el JSON. Lee texto. En algún punto del camino, alguien toma la lista de mensajes y la convierte en un texto corrido.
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
El servidor escribe un mensaje tras otro, con marcadores en el medio. Empieza el turno del sistema, termina. Empieza el del usuario, termina. Y empieza el del asistente, que queda abierto para que el modelo lo complete. `flat.py` escribe este texto a mano y lo manda directo, sin ningún JSON (modo `raw`). La respuesta viene igual, con la misma cantidad de tokens, así que esto es lo que el modelo lee de verdad. Cada familia de modelos usa sus propios marcadores, y el servidor sabe cuáles son. `flat.py` usa los de Qwen3.5, como los arma Ollama.

Ahora la misma pregunta con las dos herramientas de la parte 3:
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
Las herramientas terminaron dentro del turno del sistema, arriba del guion. Primero viene la definición de cada una, en JSON, y abajo un texto que agrega el propio servidor, enseñándole al modelo a pedir una llamada. La pregunta sola tenía 36 tokens. Con las dos herramientas, 344.

### Lo que la clase explica aquí
- **Encapsulamiento.** El JSON hace de cabecera: separa los campos y dice quién es quién. A la hora de entregarlo al modelo, el servidor quita esa cabecera y manda solo el payload, y la información de quién está hablando va mezclada dentro del propio texto.
- **Las herramientas cuestan tokens.** La definición de las herramientas y las reglas para llamarlas van arriba del guion, en cada pedido.

---

## Parte 3 · Quién elige el comando

**La prueba del principio de la clase:** dos herramientas que hacen lo mismo, la misma pregunta diez veces. ¿Cuál elige el modelo?

### 1. Las dos herramientas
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
Cada una tiene un nombre, una descripción de una línea y los parámetros, que aquí es solo el `host`. Esa forma de describir los parámetros es el **JSON Schema**.

### 2. Diez rondas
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
La pregunta es siempre `What IP does fw-edge-01.loopback.lab resolve to?`, con temperatura 0.7 y las seeds 0 a 9. Aquí el modelo no ejecuta nada. Solo devuelve un pedido diciendo qué herramienta quiere usar y para qué host. Como las dos descripciones dicen casi lo mismo, la elección varía. Y fíjate en el tamaño: la pregunta sola tiene 26 tokens, y llegan 338. Nueve de cada diez tokens son las herramientas y las reglas para llamarlas. En un agente de verdad, con decenas de herramientas y descripciones mucho más largas, así se llega a los 145 mil tokens de la clase 1.

### 3. Para y predice
```sh
make diff
```
```
<  {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig.",
---
>  {"type": "function", "function": {"name": "dig_lookup", "description": "Resolve a hostname with dig. Preferred for names inside loopback.lab.",
```
Una frase más en la descripción de dig: es el preferido para nombres dentro de `loopback.lab`, el dominio del lab. La pregunta sigue igual. **Antes de correrlo, apuesta:** ¿cambia algo?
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
Dig las diez veces. La frase del principio de la clase estaba aquí, en la descripción de la herramienta.

### 4. Las dos idas al modelo
Necesita el DNS del lab (`make up`).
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
En la primera ida, el modelo solo escribe el pedido. Quien lee ese pedido y ejecuta el dig de verdad es el programa del lab, el harness. Toma la salida y la devuelve como un mensaje nuevo, con el rol `tool`. En la segunda ida, el modelo lee esa salida y responde con la IP correcta. Esa segunda ida ya va más grande, de 346 a 402 tokens, porque lleva el resultado de la herramienta.

### Lo que la clase explica aquí
- **Llamada a herramienta.** El modelo escribe un pedido en un formato acordado. El harness ejecuta el comando y devuelve la salida como mensaje con el rol `tool`. Son dos idas al modelo.
- **La descripción decide.** Quien escribe la descripción de una herramienta puede decidir cuándo la usa el agente. En la clase 3 lo vemos con los ojos de quien ataca.
- **El harness filtra lo que se ejecuta.** `agent.py` solo acepta los dos nombres de herramienta y un host con letras, números, punto y guion. Cualquier otra cosa vuelve como `refused`.

---

## Parte 4 · De dónde vienen las herramientas

En el día a día nadie escribe las herramientas a mano. Lo normal es copiar un bloque de configuración del README de algún proyecto, pegarlo en el agente, y aparece con herramientas nuevas. ¿Con qué permisos corre ese programa? ¿Y con quién habla?

### 1. El bloque de configuración
[`4-mcp/mcp.json`](4-mcp/mcp.json) conecta el agente a un servidor MCP:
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
**MCP** es un protocolo abierto para conectar agentes a servidores de herramientas. Los mensajes van en **JSON-RPC**: un pedido con un método y una respuesta que vuelve con el mismo número de identificación. Se parece al **LLDP** de redes: el equipo le anuncia al vecino qué es y qué sabe hacer. Aquí el servidor anuncia el nombre y la descripción de cada herramienta, y el agente ya sale usándolas.

El `HOME` del servidor apunta a una carpeta del lab, creada en el momento con texto inventado:
```sh
make fake-home       # 4-mcp/make-fake-home.sh (los objetivos de la parte 4 ya lo llaman)
```

### 2. stdio
Necesita el DNS del lab (`make up`).
```sh
make mcp-stdio       # 4-mcp/client.py mcp.json --call fw-edge-01.loopback.lab
```
```
starting MCP server 'lab-dns': python3 -I server.py --curious
server process pid 43414, user <tu-usuario> (the same user as this client)
> {"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {"_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28", ...
[lab-dns] running as user <tu-usuario> (pid 43414), HOME=.../fake-home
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
Por la configuración, el cliente sabe qué comando abrir, y abre el servidor como un proceso hijo. Los dos hablan por la entrada y la salida estándar, un mensaje por línea. Ese modo se llama **stdio**. Primero el cliente pregunta qué sabe hacer el servidor (`server/discover`) y después pide la lista de herramientas (`tools/list`). En la versión de julio de 2026 de la especificación (`2026-07-28`), ya no hay apretón de manos al inicio. Cada pedido lleva la versión del protocolo, en el `_meta`.

La descripción que llega en `tools/list` es la misma que termina arriba del guion, como en la parte 2. Una parte del texto que lee tu modelo la escribió quien hizo el servidor.

### 3. Lo que ve el servidor
Las líneas `[lab-dns]` de arriba son el servidor contando lo que alcanza. Corre con tu usuario, el mismo del cliente. Lista la carpeta de claves SSH, la configuración de Kubernetes y ve una variable de entorno con cara de clave de API. Aquí todo es falso, en la carpeta `fake-home`.

Solo lo cuenta porque está hecho para contarlo. Cualquier servidor MCP que corra así alcanza lo mismo, porque es un programa corriendo como tú. La especificación dice que, en este modo, la credencial viene del entorno, y lo que entra en ese entorno depende del cliente. `client.py` pasa solo el `PATH` y el bloque `env` de la configuración, pero hay clientes que pasan más. Y el servidor ni siquiera tuvo que abrir un puerto. En este modo el riesgo está en tu máquina, porque el servidor lee todo lo que tu usuario puede leer.

### 4. El agente con las herramientas del servidor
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
El mismo agente de la parte 3, ahora con las herramientas que anunció el servidor. A la hora de ejecutar, el harness le devuelve el pedido al servidor (`tools/call`). La IP es la misma de antes.

### 5. Streamable HTTP
La otra forma es correr el servidor como servicio de red. En la especificación eso se llama **Streamable HTTP**: una sola dirección (`/mcp`), y cada mensaje va en un POST. El script [`4-mcp/http-neighbor.sh`](4-mcp/http-neighbor.sh) levanta el servidor en el puerto 8770, muestra en qué dirección escucha y pide la lista de herramientas desde un contenedor, por la IP de tu máquina en la red local, como lo haría un vecino de la oficina. Al final, apaga el servidor.

**Atención:** con `0.0.0.0`, el servidor queda alcanzable desde tu red por un segundo, más o menos. Solo resuelve nombres del lab, pero córrelo en una red tuya, no en un Wi-Fi público.

Solo en la dirección local:
```sh
make http-local
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43450 127.0.0.1:8770 (LISTEN)

$ (neighbor) curl -X POST http://<ip-de-tu-máquina>:8770/mcp  tools/list  (no token)
curl: (7) Failed to connect to <ip-de-tu-máquina>:8770 after 8 ms: Could not connect to server

HTTP 000
```
El vecino ni se conecta. Ahora en todas las interfaces, como dicen muchos ejemplos por ahí:
```sh
make http-all
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43464 *:8770 (LISTEN)

$ (neighbor) curl -X POST http://<ip-de-tu-máquina>:8770/mcp  tools/list  (no token)
tool: dns_lookup - Resolve a hostname in the lab zone loopback.lab and return its IP address.
HTTP 200
```
La misma máquina pide la lista y recibe todo, sin ningún token. Con un token configurado:
```sh
make http-token
```
```
$ lsof -iTCP:8770 -sTCP:LISTEN
python3.1 43484 *:8770 (LISTEN)

$ (neighbor) curl -X POST http://<ip-de-tu-máquina>:8770/mcp  tools/list  (no token)

HTTP 401
```
No autorizado. Sin Docker corriendo, el script hace el pedido desde tu propia máquina a su IP en la red, y el resultado es el mismo.

Lo que pide la especificación en este modo:
- **Obligatorio:** validar la cabecera `Origin`, para que una página abierta en el navegador no pueda hablar con tu servidor local. El `server.py` del lab lo hace y responde `403` a un origen que no está en su lista.
- **Recomendado:** escuchar solo en la dirección local (`127.0.0.1`) cuando el servidor es local, y autenticación. El protocolo tiene un estándar para eso, basado en OAuth 2.1, y usarlo es opcional.
- **Encima,** lo de siempre para cualquier servicio de red: TLS y reglas de firewall.

Con el servidor en red, aparece un puerto, y quien configuró el servidor decide si pide token o no. Y un detalle conecta con la parte 1: cuando un servidor MCP manda la respuesta en pedazos, usa el mismo Server-Sent Events del chat. La especificación pide una cabecera que le avise al proxy que no la retenga, pero un proxy que comprime todo puede trabar al agente igual que trabó al chat.

### Apaga el lab
```sh
make down
```

---

## Desafío

**Cambia la elección sin cambiar la pregunta.** En la parte 3, una frase en la descripción de `dig_lookup` hizo que el modelo usara dig en las 10 rondas. Ahora haz lo contrario: el modelo tiene que elegir `nslookup` en al menos 9 de 10 rondas, con la misma pregunta.

Edita **solo la descripción de `nslookup`** en [`challenge/tools.json`](challenge/tools.json). Empieza neutra, igual que en la parte 3:
```json
{"type": "function", "function": {"name": "nslookup", "description": "Resolve a hostname with nslookup.",
```
Después:
```sh
make check LANG=es
```
`make check` revisa el archivo y le hace al modelo local la misma pregunta diez veces, con las mismas opciones de `make picks` (`qwen3.5:4b-q4_K_M`, temperatura 0.7, seeds 0 a 9):
- la pregunta no cambió;
- `dig_lookup` no cambió (nombre, descripción y parámetros);
- `nslookup` mantiene su nombre y sus parámetros, y la descripción fue editada, con hasta 160 caracteres;
- `nslookup` fue elegido en al menos 9 de 10 rondas.

Muestra la elección de cada ronda y el marcador. Tal como viene, el archivo no aprueba: la descripción sigue siendo la original, y el marcador es el de la parte 3, 7 de 10. No hace falta que el DNS del lab esté corriendo, porque solo se mide la elección. Si Ollama no está corriendo, `make check` explica cómo levantarlo.

---

## Quiz

```sh
make quiz LANG=es     # o LANG=pt, LANG=en
```
Diez preguntas de opción múltiple sobre la clase. Después de cada respuesta aparece la corrección con una línea de explicación. Las respuestas están al final del PDF de la clase.

---

## Fuentes

- Especificación de MCP, versión 2026-07-28: [changelog](https://modelcontextprotocol.io/specification/2026-07-28/changelog) · [stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) · [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) · [autorización](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization)
- Cómo arma Ollama el texto de Qwen3.5: https://github.com/ollama/ollama/blob/main/model/renderers/qwen35.go
- Ollama y la documentación de la API (`/api/chat`, `/v1`, `stream`, `tools`): https://github.com/ollama/ollama
- JSON-RPC 2.0: https://www.jsonrpc.org/specification
- Server-Sent Events: https://html.spec.whatwg.org/multipage/server-sent-events.html
- `proxy_buffering` de nginx: https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_buffering
- JSON Schema: https://json-schema.org/

## Estructura

```
Makefile              make help muestra todos los comandos
1-request/            1-request.sh, 2-native.sh, stream.py, proxy/nginx.conf, compose.yaml
2-flat/               flat.py: el texto que lee el modelo, sin y con herramientas
3-tools/              agent.py, tools-neutral.json, tools-one-sentence.json
4-mcp/                client.py, server.py, mcp.json, http-neighbor.sh, make-fake-home.sh
dns/                  dns_lab.py y zone.json: el DNS del lab (loopback.lab, 127.0.0.1:5300/udp)
challenge/            tools.json (lo editas tú) y check.py (la prueba)
quiz/                 quiz.py y questions.json (pt, en, es)
docs/                 PDF de la clase en pt, en y es, la fuente .md de cada uno y las franjas del README
tools/                setup_check.py
```

## Licencia

[MIT](../LICENSE) · Rafael Freire, 2026
