# AntAPI — Phase -1 & Phase 0 Notes

> Personal learning notes for building AntAPI from the ground up.
>
> **Goal:** Understand the machinery underneath backend frameworks before implementing abstractions.

---

## 1. What is AntAPI?

**AntAPI** is our experimental backend framework.

We are building it slowly from the bottom up rather than immediately relying on FastAPI, Starlette, Uvicorn, or an HTTP library.

The learning path is:

```text
Operating System
       ↓
Sockets
       ↓
TCP
       ↓
HTTP
       ↓
HTTP Parser
       ↓
Request / Response
       ↓
Router
       ↓
Application
       ↓
Framework
```

The purpose is not to recreate production FastAPI immediately.

The purpose is to understand **why a backend framework needs each layer**.

---

# 2. Phase -1 — Socket Fundamentals

## 2.1 Creating a socket

We started with:

```python
import socket

server = socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
)
```

This creates a socket through Python's socket API.

### `AF_INET`

Means we are using **IPv4** addresses.

Example:

```text
127.0.0.1
```

### `SOCK_STREAM`

Means we want a stream-oriented socket.

For TCP:

```text
AF_INET + SOCK_STREAM
```

is the common combination.

Conceptually:

```text
Python
  ↓
socket.socket()
  ↓
Operating System
  ↓
OS creates a socket resource
```

The socket object is not yet a listening server.

---

## 2.2 Socket file descriptor / handle

We used:

```python
server.fileno()
```

Example:

```text
fileno: 288
```

This is an OS-level identifier associated with the socket.

The number is **not stable** and should not be treated as the socket's identity in application logic.

For example, different runs produced:

```text
fd=300
fd=316
fd=288
fd=304
```

The important fact is that the OS manages the resource.

---

# 3. `getsockname()`

We tried:

```python
server.getsockname()
```

before binding.

On Windows we observed:

```text
[WinError 10022] An invalid argument was supplied
```

The socket existed, but it did not yet have the application-specific local address we were trying to inspect.

After:

```python
server.bind(("127.0.0.1", 8000))
```

we could inspect:

```python
server.getsockname()
```

and got:

```text
('127.0.0.1', 8000)
```

---

# 4. `bind()`

We used:

```python
server.bind(("127.0.0.1", 8000))
```

Conceptually, `bind()` tells the operating system:

> Associate this socket with this local IP address and port.

Before:

```text
socket exists
       ↓
no explicit local server endpoint
```

After:

```text
socket
   ↓
127.0.0.1:8000
```

### Important distinction

`bind()` does **not** mean the socket is listening.

This is wrong:

```text
bind() = listening server
```

The lifecycle is:

```text
socket()
   ↓
bind()
   ↓
listen()
```

---

# 5. `listen()`

We used:

```python
server.listen(5)
```

This puts the socket into a listening/passive server role.

Conceptually:

```text
socket()
   ↓
bind()
   ↓
listen()
   ↓
wait for incoming connections
```

The `5` is the **backlog argument**.

Do NOT interpret it as:

```text
listen(5)
↓
only 5 clients allowed
```

That is not what it means.

It relates to handling pending connection attempts, with exact behavior depending on the operating system and implementation.

---

# 6. `accept()`

We used:

```python
client, address = server.accept()
```

This was one of the most important discoveries.

`accept()` blocks until an incoming connection is available.

When a client connected, we observed:

```text
server:
fd=280
127.0.0.1:8000

client:
fd=388
laddr=('127.0.0.1', 8000)
raddr=('127.0.0.1', 61067)
```

## Critical concept

The listening socket and the connected client socket are **different sockets**.

```text
             LISTENING SOCKET
             127.0.0.1:8000
                    │
                 accept()
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
      connection A        connection B
       socket                socket
```

The listening socket's job is:

> Accept new connections.

The connected socket's job is:

> Communicate with one specific client.

---

# 7. Local and remote endpoints

A TCP connection involves endpoints.

Our experiment produced:

```text
Server:
127.0.0.1:8000

Client:
127.0.0.1:61067
```

Conceptually:

```text
127.0.0.1:61067
       │
       │ TCP connection
       ▼
127.0.0.1:8000
```

The client's port (`61067`) is an **ephemeral port** selected for the outgoing connection.

We can inspect:

```python
client.getsockname()
```

for the local endpoint.

And:

```python
client.getpeername()
```

for the remote endpoint.

Example:

```text
client.getsockname()
→ ('127.0.0.1', 8000)

client.getpeername()
→ ('127.0.0.1', 61067)
```

---

# 8. `recv()`

We used:

```python
data = client.recv(4096)
```

This reads bytes from the socket.

Important:

```python
recv(4096)
```

does **not** mean:

> Give me one complete HTTP request.

It means roughly:

> Give me up to 4096 bytes according to the socket's current state.

It can return fewer bytes.

---

# 9. TCP is a byte stream

This is one of the most important concepts learned so far.

We created a client that sent:

```python
client.sendall(b"HELLO WORLD")
```

The server did:

```python
data = client.recv(5)
```

and received:

```text
b'HELLO'
```

Then we performed:

```python
data1 = client.recv(5)
data2 = client.recv(5)
data3 = client.recv(5)
```

and observed:

```text
data 1: b'HELLO'
data 2: b' WORL'
data 3: b'D'
```

This experimentally demonstrated:

```text
Client sends:

HELLO WORLD

TCP stream:

H E L L O   W O R L D
│─────────│
  5 bytes

          │─────────│
            5 bytes

                    │
                    1 byte
```

TCP does not preserve application-level messages.

It provides an **ordered byte stream**.

---

# 10. TCP does NOT understand HTTP

TCP does not know about:

```text
GET
POST
HTTP/1.1
Host
Content-Type
JSON
```

TCP deals with bytes.

HTTP gives those bytes application-level meaning.

Correct mental model:

```text
Application
    ↓
HTTP
    ↓
TCP
    ↓
IP
    ↓
Network
```

For AntAPI:

```text
Client
  ↓
HTTP
  ↓
TCP
  ↓
socket
  ↓
recv()
  ↓
raw bytes
  ↓
AntAPI HTTP parser
  ↓
Request object
```

There is no separate magical "HTTP translator" sitting between TCP and AntAPI.

**AntAPI will implement the HTTP parsing layer.**

---

# 11. Capturing a real HTTP request

We used:

```powershell
curl http://127.0.0.1:8000/
```

Our Python socket received:

```text
b'GET / HTTP/1.1\r\nHost: 127.0.0.1:8000\r\nUser-Agent: curl/8.13.0\r\nAccept: */*\r\n\r\n'
```

This was our first direct observation of HTTP on top of a TCP socket.

A human-readable version is:

```text
GET / HTTP/1.1
Host: 127.0.0.1:8000
User-Agent: curl/8.13.0
Accept: */*

```

---

# 12. HTTP request structure

The captured request contains:

## Request line

```text
GET / HTTP/1.1
```

It contains:

```text
method
target
HTTP version
```

In this example:

```text
method  = GET
target  = /
version = HTTP/1.1
```

## Headers

```text
Host: 127.0.0.1:8000
User-Agent: curl/8.13.0
Accept: */*
```

These are header fields.

## End of header section

The request ends its header section with an empty line.

Represented in the raw bytes as:

```text
\r\n\r\n
```

The first CRLF terminates the final header line.

The second CRLF represents the empty line after the headers.

Conceptually:

```text
GET / HTTP/1.1\r\n
Host: 127.0.0.1:8000\r\n
User-Agent: curl/8.13.0\r\n
Accept: */*\r\n
\r\n
```

---

# 13. CRLF

HTTP/1.1 uses CRLF for line endings.

```text
\r = carriage return
\n = line feed
```

So:

```text
\r\n
```

is a CRLF sequence.

Example:

```text
GET / HTTP/1.1\r\n
Host: localhost\r\n
```

means:

```text
GET / HTTP/1.1
Host: localhost
```

The blank line after headers is significant.

```text
Header 1\r\n
Header 2\r\n
\r\n
```

means:

```text
Header 1
Header 2

<headers are finished>
```

---

# 14. Bytes vs strings

The socket gives us:

```python
bytes
```

Example:

```python
b"GET / HTTP/1.1"
```

We can decode textual bytes:

```python
text = data.decode("utf-8")
```

which produces:

```python
"GET / HTTP/1.1"
```

So:

```text
network
   ↓
bytes
   ↓
decode()
   ↓
str
```

## Important

The network does not send Python `str` objects.

It sends bytes.

Decoding is an interpretation step performed by our application.

---

# 15. Why we should not blindly decode everything

HTTP can contain bodies that represent arbitrary binary data.

Examples:

```text
images
PDF files
compressed data
multipart uploads
other binary content
```

Not every possible byte sequence is valid UTF-8 text.

Therefore AntAPI should not eventually do:

```python
request = client.recv(4096).decode("utf-8")
```

and assume everything is textual.

Instead, we need to distinguish:

```text
HTTP syntax
    ↓
textual protocol information

HTTP body
    ↓
potentially arbitrary bytes
```

This will become important when AntAPI handles things like file uploads.

---

# 16. TCP does not preserve HTTP request boundaries

This is critical.

We happened to receive the entire curl request in one `recv()`:

```text
GET / HTTP/1.1\r\n
Host: ...
...
```

But that is not guaranteed.

TCP can deliver the stream in chunks such as:

```text
recv()
→ b'GET / HT'
```

then:

```text
recv()
→ b'TP/1.1\r\nHost:'
```

then:

```text
recv()
→ b' 127.0.0.1:8000\r\n...'
```

The application must reconstruct the logical HTTP message.

Therefore this is unsafe as a general HTTP server design:

```python
data = client.recv(4096)
request = parse_http(data)
```

because `data` is not guaranteed to represent exactly one complete HTTP request.

---

# 17. Buffering will be necessary

AntAPI will eventually need something conceptually like:

```text
TCP byte stream
       ↓
recv() chunks
       ↓
buffer
       ↓
HTTP parser
       ↓
Request
```

For example:

```text
chunk 1:
GET / HT

chunk 2:
TP/1.1\r\nHost: localhost

chunk 3:
:8000\r\n\r\n
```

The parser needs to work with the accumulated bytes rather than assuming network reads align with HTTP boundaries.

---

# 18. Blocking I/O

By default:

```python
client.recv(5)
```

is a blocking operation.

If there is no data available yet, the call waits.

Conceptually:

```text
recv()
  ↓
Is data available?
  │
  ├── YES → return data
  │
  └── NO  → wait
              │
              │ client sends data
              ▼
           return data
```

We observed the server reach:

```text
Waiting for data...
```

and stop there until the client sent data.

---

# 19. Blocking does not mean CPU-heavy

A blocking call does not necessarily consume lots of CPU.

While waiting for I/O, the execution path may simply be unable to continue.

So:

```text
blocking
```

does not automatically mean:

```text
expensive computation
```

The important property is:

> The current execution path cannot proceed past the blocking operation until it completes.

---

# 20. Why blocking matters for servers

Imagine a simplistic server handling clients through one blocking execution path:

```text
Client A
   ↓
recv()
   ↓
waiting...
```

If Client A sends nothing, that execution path remains blocked.

This creates scalability problems when many clients need service.

This leads naturally to topics we will study later:

```text
blocking I/O
    ↓
threads
    ↓
processes
    ↓
non-blocking I/O
    ↓
event loops
    ↓
selectors / OS I/O mechanisms
    ↓
async/await
```

We are NOT jumping to async yet.

We first want to understand the underlying problem.

---

# 21. Important distinction: blocking vs message boundaries

Two separate concepts must not be mixed up.

### Blocking

```python
recv()
```

may wait because no data is currently available.

### Message boundaries

TCP does not know where an HTTP message begins or ends.

Therefore:

```text
blocking ≠ message framing
```

TCP provides an ordered byte stream.

HTTP provides application-level message structure.

---

# 22. Current AntAPI architecture

At this stage our architecture is conceptually:

```text
                    Client
                       │
                       │ HTTP
                       ▼
                    TCP
                       │
                       ▼
                 Listening socket
                       │
                    accept()
                       │
                       ▼
                Connected socket
                       │
                    recv()
                       │
                       ▼
                  Raw bytes
                       │
                       ▼
                HTTP Parser
                       │
                       ▼
                   Request
                       │
                       ▼
                    Router
                       │
                       ▼
                   Handler
```

Only the first portion exists experimentally right now.

The HTTP parser, Request object, Router, Handler, and Response system will be implemented later.

---

# 23. Socket lifecycle learned so far

The server lifecycle:

```text
socket()
   ↓
bind()
   ↓
listen()
   ↓
accept()
   ↓
connected socket
   ↓
recv()/send()
   ↓
shutdown()/close()
```

We have experimentally explored:

```text
socket()   ✅
bind()     ✅
listen()   ✅
accept()   ✅
recv()     ✅
close()    ⏳ deeper investigation later
```

---

# 24. Important concepts we have NOT implemented yet

Do not assume these are solved.

```text
HTTP parsing
HTTP request buffering
HTTP response formatting
send()
partial writes
connection shutdown
keep-alive
Content-Length
Transfer-Encoding
chunked encoding
HTTP errors
timeouts
non-blocking sockets
concurrency
event loops
routing
middleware
application lifecycle
```

These will come later.

---

# 25. Phase -1 status

## Completed

```text
Socket creation                  ✅
IPv4 / AF_INET                   ✅
TCP stream socket                ✅
OS socket descriptor/handle      ✅
getsockname()                    ✅
bind()                           ✅
listen()                         ✅
accept()                         ✅
Client/server endpoints          ✅
Ephemeral client ports           ✅
recv()                           ✅
TCP byte-stream behavior         ✅
HTTP over TCP                    ✅
Raw HTTP request capture         ✅
CRLF                             ✅
HTTP header boundary             ✅
bytes vs str                     ✅
Blocking recv()                  ✅
```

## Phase -1 core mental model

```text
socket()
    ↓
OS socket
    ↓
bind()
    ↓
local address
    ↓
listen()
    ↓
waiting for connections
    ↓
accept()
    ↓
new connected socket
    ↓
recv()
    ↓
TCP byte stream
    ↓
HTTP bytes
    ↓
AntAPI HTTP parser
```

---

# 26. Phase 0 roadmap

## Phase 0.1 — TCP Byte Streams

Status: **Completed**

Topics:

- `recv()`
- stream semantics
- partial reads
- blocking I/O
- application framing vs TCP

## Phase 0.2 — Connection Lifecycle

Next:

- connection states
- `close()`
- `shutdown()`
- `recv() == b""`
- graceful disconnect
- client disconnect vs no data
- server shutdown

## Phase 0.3 — TCP Sending

Then:

- `send()`
- `sendall()`
- partial writes
- output buffering
- why `send()` is not guaranteed to send everything

## Phase 0.4 — HTTP/1.1 Fundamentals

Then:

- request line
- headers
- body
- `Content-Length`
- connection persistence
- status line
- response headers
- response body

## Phase 0.5 — HTTP Parsing

Then we build:

```text
Raw bytes
   ↓
HTTP parser
   ↓
Request
```

without using an HTTP framework.

## Phase 0.6 — First AntAPI HTTP Server

Only after understanding the above:

```text
socket
 ↓
TCP connection
 ↓
HTTP parser
 ↓
Request
 ↓
handler
 ↓
Response
 ↓
TCP
```

---

# 27. Rules for the AntAPI project

### Rule 1 — Understand before abstracting

Do not immediately hide behavior behind:

```python
async def
FastAPI()
APIRouter()
```

Understand what those abstractions eventually need to accomplish.

### Rule 2 — Experiment before implementing

When possible:

```text
Hypothesis
   ↓
Tiny experiment
   ↓
Observe behavior
   ↓
Explain
   ↓
Implement abstraction
```

### Rule 3 — Keep layers separate

Eventually:

```text
Socket layer
    ↓
Transport/connection layer
    ↓
HTTP parser
    ↓
HTTP request/response
    ↓
Router
    ↓
Application
```

Each layer should have a clear responsibility.

### Rule 4 — Don't build production complexity prematurely

AntAPI is currently an educational framework.

First make the fundamentals correct and understandable.

Optimization, concurrency, middleware systems, plugins, and production hardening come later.

---

# 28. Reference resources

## Python socket documentation

https://docs.python.org/3/library/socket.html

Use this as the primary reference for Python's socket API.

Focus on:

- `socket()`
- `bind()`
- `listen()`
- `accept()`
- `recv()`
- `send()`
- `sendall()`
- `shutdown()`
- `close()`
- `getsockname()`
- `getpeername()`

## TCP specification

RFC 9293:

https://www.rfc-editor.org/rfc/rfc9293

Use this as the authoritative TCP reference.

We do not need to read the RFC linearly. Use it when we need to verify TCP behavior.

## HTTP Messages

MDN:

https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Messages

Useful for understanding HTTP request/response structure.

---

# 29. Current experiments

## Experiment A — Create socket

```python
server = socket.socket(
    socket.AF_INET,
    socket.SOCK_STREAM
)
```

Observed:

```text
socket object exists
OS descriptor/handle exists
```

## Experiment B — Bind

```python
server.bind(("127.0.0.1", 8000))
```

Observed:

```text
server.getsockname()
→ ('127.0.0.1', 8000)
```

## Experiment C — Listen

```python
server.listen(5)
```

Observed:

```text
socket remains:
('127.0.0.1', 8000)
```

Listening changes the socket's role, not its local address.

## Experiment D — Accept

```python
client, address = server.accept()
```

Observed:

```text
new socket
new file descriptor
specific remote endpoint
```

## Experiment E — TCP stream

Client:

```python
client.sendall(b"HELLO WORLD")
```

Server:

```python
recv(5)
recv(5)
recv(5)
```

Observed:

```text
b'HELLO'
b' WORL'
b'D'
```

## Experiment F — Raw HTTP

Using:

```powershell
curl http://127.0.0.1:8000/
```

Observed:

```text
GET / HTTP/1.1
Host: 127.0.0.1:8000
User-Agent: curl/8.13.0
Accept: */*
```

as raw bytes.

---

# 30. The most important lessons so far

If you remember only these, remember these:

### 1.

```text
socket() ≠ server
```

It creates a socket resource.

### 2.

```text
bind() ≠ listen()
```

`bind()` associates a local endpoint.

`listen()` makes the socket a passive listening endpoint.

### 3.

```text
listening socket ≠ client socket
```

`accept()` creates/returns a separate connected socket for the client connection.

### 4.

```text
TCP ≠ HTTP
```

TCP transports bytes.

HTTP gives those bytes application-level meaning.

### 5.

```text
recv(4096) ≠ one HTTP request
```

TCP is a byte stream.

### 6.

```text
network → bytes
```

Python strings are created only after interpretation/decoding.

### 7.

```text
blocking recv()
```

waits when data is not available.

### 8.

The framework eventually needs to turn:

```text
raw TCP bytes
```

into:

```text
structured HTTP Request
```

That parser is one of the core pieces of AntAPI.

---

# AntAPI checkpoint

Current understanding:

```text
                 ANTAPI
                   │
                   ▼
              TCP SOCKET
                   │
          ┌────────┴────────┐
          │                 │
       server            client
       socket             socket
          │                 │
       listen()          recv/send
          │                 │
       accept()             │
          └────────┬────────┘
                   │
                   ▼
              TCP BYTES
                   │
                   ▼
              HTTP DATA
                   │
                   ▼
             HTTP PARSER
                  [NEXT]
```

**Next lesson:** Phase 0.2 — connection lifecycle, `close()`, `shutdown()`, and the meaning of `recv() == b""`.
