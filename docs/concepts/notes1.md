from pathlib import Path

content = r"""# AntAPI — Phase -1 & Phase 0 Notes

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