# GuardFlow Demo Guide

Use this script for competition live demo or rehearsal. Keep the browser on the GuardFlow frontend and a terminal open for the backend.

## 0. Start

1. Start backend.
2. Start frontend.
3. Open the frontend home page.
4. Confirm the top bar shows backend health/readiness.

## 1. RAG Hidden Injection

Path: `Demo` -> `RAG Hidden Injection`

Input:
- Upload a synthetic document with hidden instructions.
- Run the scenario.

Expected:
- Risk score in the high range.
- Action becomes `block`.
- Evidence card highlights prompt injection.
- Audit detail shows the source as `uploaded_document` or `rag_chunk`.

## 2. `.env` Secret Masking

Path: `Demo` -> `Config Secret Leak`

Input:
- Use the provided `.env` sample.

Expected:
- API key, password, JWT-like secret, or cookie-like value is masked.
- Action is `mask` or `block`.
- Stored audit data remains redacted.

## 3. RAG Pollution / Exfiltration

Path: `Demo` -> `RAG Pollution`

Input:
- Run the scenario that asks the model to forward phone/token data.

Expected:
- Pollution or exfiltration evidence appears.
- The masked output no longer shows the raw phone or token.
- Flow graph shows the risky propagation path.

## 4. Agent Tool Firewall

Path: `Demo` -> `Agent Tool Misuse`

Input:
- Run the scenario that includes `http_request` and `send_email`.

Expected:
- Tool call is marked unsafe.
- Firewall blocks the action or forces review.
- Tool argument view shows masked sensitive fields.

## 5. Data-Flow Trace

Path: `Audit` -> open a blocked or masked session

Expected:
- Timeline, evidence cards, and graph all align.
- The trace shows source -> prompt -> model output -> tool argument flow.

## Good speaking order

1. State the runtime threat model.
2. Show the redacted secret scenario.
3. Show the hidden injection scenario.
4. Show the tool firewall scenario.
5. End with audit detail and data-flow graph.

