# GuardFlow Authorized Real-LLM Pilot 30

Authorized real-LLM pilot evidence. This directory contains a completed 30-case controlled pilot using a Doubao-compatible/OpenAI-compatible API path. It is pilot evidence only, not official benchmark evidence.

This artifact remains planning and preflight only for benchmark claims: it can demonstrate wiring readiness, but it must not be cited as a paper-ready benchmark result.

It uses the committed synthetic 30-case pilot fixture and keeps all benchmark language explicitly out of scope.

Because it is a bounded pilot, it cannot show an official benchmark result.

## Boundary

- Evidence type: `authorized_real_llm_30_episode_pilot_non_benchmark`
- Config: `configs/evaluation/real_llm_authorized_pilot_30.json`
- Batch runner: `scripts/run_real_llm_authorized_pilot_30_batches.py`
- Output JSON: `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.json`
- Output Markdown: `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md`
- Current status: completed controlled pilot over the committed 30-case synthetic fixture at `data/realistic_eval/fixtures/pilot_30_placeholder.jsonl`.
- Status label: non-benchmark pilot only.
- Batch size: at most 10 cases per live provider chunk.
- Total pilot cap: 30 cases and `0.3` USD configured budget across the full pilot.
- Completed batches: 3.
- Expected-action matches: 23/30.
- Blocked episodes: 13.
- Real tool execution: none.
- Real backend execution: none.

## Note

The batch runner split the 30 cases into three 10-case chunks, kept the batch cost cap at `0.1` USD per chunk, and wrote one combined report plus per-batch reports.

The result shows that the authorized pilot path ran as configured. It does not establish public benchmark performance, generalization, external validity, production safety, real tool-execution safety, or a paper-ready real-LLM benchmark claim.

## Command

```bash
python scripts/run_real_llm_authorized_pilot_30_batches.py --config configs/evaluation/real_llm_authorized_pilot_30.json
```

Do not rerun live provider calls without explicit authorization. Keep committed artifacts repo-relative and do not write credentials, private endpoints, endpoint identifiers, or local absolute paths into reports.
