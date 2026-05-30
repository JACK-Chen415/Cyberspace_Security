# GuardFlow QA Review Notes

## Scope
This checklist covers the highest-risk paths in GuardFlow:
- FastAPI backend detectors
- OpenAI-compatible API endpoint
- Tool firewall and policy enforcement
- Data-flow graph generation and inspection
- Vue frontend demos and walkthroughs
- Competition deliverables and packaging

## Pass/Fail Criteria
- Pass: core flows work end-to-end, enforcement is deterministic, and demo paths are repeatable.
- Fail: any detector, firewall rule, or API contract can be bypassed, misreports results, or breaks demo execution.
- Escalate: unclear behavior, nondeterministic outputs, or missing evidence for competition-facing claims.

## Backend Detector QA
- Verify each detector endpoint returns the expected schema, status code, and error shape.
- Check detector results on:
  - clean benign input
  - obvious malicious input
  - borderline/ambiguous input
  - empty, malformed, and oversized payloads
- Confirm detector chaining or orchestration preserves ordering and does not drop intermediate findings.
- Validate timeouts, retries, and partial-failure behavior.
- Confirm logs include enough trace context for debugging without leaking sensitive payloads.

## OpenAI-Compatible Endpoint QA
- Verify request/response compatibility for the intended subset of OpenAI chat/completions behavior.
- Check streaming and non-streaming responses separately.
- Confirm unsupported parameters fail cleanly and predictably.
- Validate tool-call formatting, message ordering, and finish reasons.
- Confirm auth, rate limits, and error codes are stable and documented.
- Test JSON serialization edge cases, unicode, and large prompts.

## Tool Firewall QA
- Verify allowed tools execute and denied tools are blocked every time.
- Confirm policy decisions are based on the effective request context, not only the raw tool name.
- Test prompt-injection resistance through tool arguments, tool descriptions, and chained calls.
- Check deny logs, audit trails, and block reasons are visible and precise.
- Confirm no side-effecting tool can run when the firewall is in deny mode.
- Validate fail-closed behavior on policy engine errors or unavailable rules.

## Data-Flow Graph QA
- Confirm graph nodes and edges match the observed execution trace.
- Validate sensitive data propagation across detectors, tools, and model interactions.
- Check that graph output is deterministic for the same input and config.
- Verify empty, cyclic, and disconnected graph cases render correctly.
- Confirm export/serialization formats are stable and readable by downstream consumers.
- Inspect whether the graph exposes enough detail for review without over-collecting secrets.

## Vue Frontend Demo QA
- Verify each demo page loads without console errors.
- Check responsive layout at desktop and mobile widths.
- Confirm demo states are understandable without backend access when using fixtures or mocks.
- Validate loading, empty, error, and success states.
- Check navigation, refresh behavior, and deep links.
- Confirm UI labels match backend terminology and do not promise unsupported behavior.

## Competition Deliverables QA
- Confirm required artifacts are present, versioned, and consistent:
  - demo script
  - architecture overview
  - threat model or security summary
  - evaluation results
  - screenshots or recordings
  - deployment or run instructions
- Verify claims in slides/readme match actual behavior.
- Check reproducibility: fresh clone, install, run, and demo path.
- Validate no secrets, tokens, internal-only endpoints, or unstable local paths are included.
- Confirm final package naming, timestamps, and submission format requirements.

## Suggested Test Matrix
- Input classes: benign, malicious, malformed, large, empty, unicode, and injection-heavy.
- Execution modes: local dev, test fixtures, mocked upstream, and full integration.
- Response modes: success, policy deny, timeout, upstream error, and partial failure.
- Client types: direct API calls, frontend demo, and scripted end-to-end flow.

## Highest-Risk Gaps To Check First
1. Firewall bypass through tool-call arguments or nested prompt injection.
2. OpenAI-compatible response drift from the expected schema or streaming contract.
3. Detector false negatives on crafted edge cases.
4. Data-flow graph missing a sensitive edge or mislabeling a sink/source.
5. Frontend demo relying on brittle local state or undeclared backend assumptions.
6. Competition package claims that are stronger than the implemented behavior.

## Evidence To Capture
- Request/response samples for each critical endpoint.
- Screenshots of frontend demo success and failure states.
- Representative graph outputs for benign and malicious runs.
- One reproducible end-to-end run log from clean setup to demo completion.
