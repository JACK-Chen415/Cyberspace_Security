# GuardFlow Runtime Smoke Test Run Log

## 2026-05-30T23:32:05+08:00

- Command: `bash scripts/smoke_test.sh`
- Result: PASS
- Mode: `direct-route` fallback.
- Live socket limitation: `localhost socket unavailable: PermissionError: [Errno 1] Operation not permitted`.
- Database: `/tmp/guardflow_runtime_smoke.db`.
- Workspace: `smoke-ws`.

Key response assertions:

- `/health`: `status=ok`.
- `/ready`: `status=ready`, database check `ready`.
- `/api/analyze`: 3 synthetic samples processed.
- Synthetic sensitive/injection sample: `action=block`, `risk_score=100`, findings included `api_key`, `high_entropy_secret`, `ignore_instruction`, `system_prompt_theft`.
- Synthetic RAG-pollution sample: `action=block`, `risk_score=100`, findings included `html_comment`, `ignore_instruction`.
- Synthetic tool-firewall sample: `action=block`, `risk_score=100`, one simulated tool call blocked, findings included `api_key`, `high_entropy_secret`, `exfiltration`.
- `/api/audits/stats`: `total_sessions=3`.
- `/api/audits/search?limit=10`: returned all 3 smoke sessions.
- `/api/audits/export?limit=10`: `count=3`, stored privacy reported `redacted`, and no raw synthetic secret material appeared in the export payload.
- `/api/system/status`: `status=ready`, `schema_version=guardflow.system.v1`, `policy_version=guardflow-policy-2026.05`.

Notes:

- The script attempted the live localhost path first. This WSL sandbox denies socket creation/binding, so it recorded the exact limitation and ran the direct in-process route fallback.
- All smoke inputs are deterministic synthetic strings. No real API tokens, external services, email, shell, or HTTP egress are used.
