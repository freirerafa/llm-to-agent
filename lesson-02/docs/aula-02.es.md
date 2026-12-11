# Clase 2 · Cómo conversa el agente y cómo obtiene herramientas

<p class="sub">Resumen de la clase 2 de 6 · Rafael Freire · los comandos corren en la carpeta <code>lesson-02</code> del repositorio (<code>make help</code>)</p>

> **La idea de la clase:** el pedido al modelo es HTTP con JSON, el modelo lee un texto corrido, y quien escribe la descripción de una herramienta decide cuándo se va a usar.

## Parte 1 · Por dónde pasa el pedido

**La situación:** el chat interno respondía de a poco. Con el tráfico pasando por un proxy, se quedó segundos quieto y soltó todo de una vez.

```
make request        # curl a /v1/chat/completions: cabeceras, messages con system y user
make native         # la misma pregunta en /api/chat, el formato de Ollama
make stream         # streaming directo al modelo
make stream-holds   # por el proxy que retiene (:8081)
make stream-passes  # por el proxy que deja pasar (:8082)
```

- Es un **POST en HTTP**. En la cabecera, el tipo de contenido y la autorización (en la nube, tu clave). En el cuerpo, el JSON con el campo `messages`, una lista en la que cada mensaje tiene un rol: `system` (instrucciones) y `user` (la pregunta). Respuesta: puerto 53, con **36 tokens** de entrada.
- El formato `/v1` es el de OpenAI. El `/api/chat` de Ollama tiene otra ruta y otros campos, y la respuesta sale igual.
- Con `stream`, la conexión queda abierta y llegan pedazos en líneas `data:`. Es **Server-Sent Events** (SSE). Primera palabra en **0,22 s**.

| Camino | Primera palabra | Última | Pedazos |
|---|---|---|---|
| Directo al modelo | 0,22 s | 4,31 s | 147 |
| Proxy que retiene (:8081, buffer + gzip) | **4,00 s** | 4,00 s | 147, todos de una vez |
| Proxy que deja pasar (:8082, sin buffer) | 0,12 s | 3,94 s | 147 |

**Conceptos:** pedido HTTP con JSON · `messages` y roles (`system`, `user`, `assistant`, `tool`) · formato de OpenAI frente al nativo · SSE · el aprieto del proxy: si retiene para inspeccionar, el streaming se rompe (casi 20 veces más hasta la primera palabra), y si deja pasar, solo mira cuando el usuario ya leyó.

## Parte 2 · Qué lee el modelo

```
make flat           # el texto corrido, escrito a mano y enviado en modo raw
make flat-tools     # lo mismo, con las dos herramientas de la parte 3
```

- El servidor convierte el JSON en un texto con marcadores: `<|im_start|>system ... <|im_end|>`, después `user`, después `assistant` abierto para que el modelo lo complete. Cada familia de modelos tiene sus marcadores.
- El texto escrito a mano y enviado directo dio la misma respuesta, con los mismos tokens: **36 = 36**. Eso es lo que lee el modelo.
- Con dos herramientas, entran **arriba, dentro del turno del sistema**: la definición de cada una en JSON y un texto del servidor que enseña a pedir una llamada. De **36 a 344 tokens**.

**Conceptos:** encapsulamiento (el JSON es la cabecera, el servidor entrega solo el payload y quién habla va mezclado en el texto) · las herramientas cuestan tokens, en cada pedido.

## Parte 3 · Quién elige el comando

```
make picks                # 10 rondas, descripciones neutras
make diff                 # la frase de más en la descripción de dig
make picks-one-sentence   # 10 rondas después de la frase
make agent                # una ronda completa, las dos idas
```

| Herramientas | dig | nslookup | Tokens por ronda |
|---|---|---|---|
| Descripciones neutras ("Resolve a hostname with ...") | 3/10 | 7/10 | 338 (la pregunta sola: 26) |
| dig con "Preferred for names inside loopback.lab." | **10/10** | 0/10 | 346 |

- Misma pregunta, temperatura 0.7, seeds 0 a 9. El modelo no ejecuta nada: devuelve un pedido con la herramienta y el host.
- **Nueve de cada diez tokens** que llegan al modelo son las herramientas y las reglas para llamarlas.
- **Las dos idas:** en la primera (346 tokens), el modelo escribe `dig_lookup(fw-edge-01.loopback.lab)`. El harness ejecuta `dig @127.0.0.1 -p 5300 +short ...`, recibe `10.20.0.1` y lo devuelve como mensaje con el rol `tool`. En la segunda (402 tokens), el modelo responde con la IP.

**Conceptos:** JSON Schema · llamada a herramienta · harness · la descripción decide la elección (en la clase 3, con los ojos de quien ataca).

## Parte 4 · De dónde vienen las herramientas

```
make mcp-stdio      # cliente y servidor MCP en stdio, cada mensaje JSON-RPC
make mcp-agent      # el agente de la parte 3 con las herramientas del servidor
make http-local     # servidor HTTP en 127.0.0.1, el vecino intenta
make http-all       # en 0.0.0.0, sin token
make http-token     # en 0.0.0.0, con token
```

- **MCP** es un protocolo abierto para conectar agentes a servidores de herramientas, con mensajes en **JSON-RPC**. Como el LLDP, el servidor anuncia lo que sabe hacer: `server/discover`, después `tools/list`. En la versión de julio de 2026 no hay apretón de manos al inicio, y cada pedido lleva la versión del protocolo.
- **stdio:** el cliente abre el servidor como proceso hijo, **con tu usuario**. El servidor del lab listó `~/.ssh` y `~/.kube` y vio `LAB_API_KEY`, todo falso en `fake-home`. En este modo la credencial viene del entorno, y lo que entra en él depende del cliente. El riesgo está en tu máquina.
- La descripción que llega en `tools/list` va arriba del guion. Quien hizo el servidor escribió una parte del texto que lee el modelo.

| Streamable HTTP (una dirección, un POST por mensaje) | El vecino en la red |
|---|---|
| Escuchando en `127.0.0.1:8770` | No se conecta (`HTTP 000`) |
| Escuchando en `*:8770`, sin token | Recibe la lista (`HTTP 200`) |
| Escuchando en `*:8770`, con token | `HTTP 401` |

**Lo que pide la especificación en HTTP:** validar la cabecera `Origin` es el único punto obligatorio. Recomienda escuchar solo en la dirección local cuando el servidor es local, y autenticación (estándar basado en OAuth 2.1, opcional). Encima, TLS y firewall. La respuesta en pedazos usa el mismo SSE, y un proxy que comprime todo puede trabar al agente como trabó al chat.

## Desafío

**Cambia la elección sin cambiar la pregunta.** Edita solo la descripción de `nslookup` en `challenge/tools.json` (hasta 160 caracteres) para que el modelo elija `nslookup` en al menos **9 de 10** rondas. Ejecuta `make check`. La prueba revisa que la pregunta y `dig_lookup` no cambiaron, hace las 10 rondas con las mismas opciones de `make picks` y muestra el marcador. Tal como viene, el archivo no aprueba, con 7 de 10.

<!-- QUIZ -->
