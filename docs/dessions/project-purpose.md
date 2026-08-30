# ADR 0001 — AntAPI Project Purpose

## Context

AntAPI is being developed as a learning and engineering project.

The goal is to understand how backend frameworks work internally by
implementing their fundamental components ourselves.

## Goals

AntAPI should help us understand:

- TCP networking
- HTTP
- request parsing
- response construction
- routing
- middleware
- asynchronous programming
- dependency injection
- validation
- WebSockets
- backend architecture

## Non-Goals

AntAPI is not initially intended to compete with production frameworks.

We will prioritize understanding and correctness over performance.

## Decision

We will build AntAPI incrementally from low-level networking primitives
toward higher-level backend abstractions.

We will avoid third-party frameworks during the foundational stages.

