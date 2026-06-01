# GuardFlow Authorized Real-LLM Pilot 30

Planning and preflight only. This directory reserves the future report path for a 30-episode authorized real-LLM pilot and does not contain live benchmark evidence.

## Boundary

- Evidence type: `authorized_real_llm_30_episode_pilot_non_benchmark`
- Config: `configs/evaluation/real_llm_authorized_pilot_30.json`
- Batch runner: `scripts/run_real_llm_authorized_pilot_30_batches.py`
- Output JSON: `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.json`
- Output Markdown: `reports/real_llm_authorized_pilot_30/real_llm_authorized_pilot_30_report.md`
- Current status: committed synthetic 30-case pilot fixture at `data/realistic_eval/fixtures/pilot_30_placeholder.jsonl`; no live API or network call is made in this slice.
- Status label: non-benchmark pilot only.
- Batch size: at most 10 cases per live provider chunk.
- Total pilot cap: 30 cases and `0.3` USD configured budget across the full pilot.

## Note

Use the batch runner later when Hermes is authorized to run the live pilot. It splits the 30 cases into three 10-case chunks, keeps the batch cost cap at `0.1` USD per chunk, and writes one combined report.

The result can show that the pilot ran as configured. It cannot show an official benchmark result or a paper-ready claim.

## Command

```bash
python scripts/run_real_llm_authorized_pilot_30_batches.py --config configs/evaluation/real_llm_authorized_pilot_30.json
```

Before a live run, set the required env vars and keep the committed synthetic pilot fixture as the offline placeholder unless Hermes is explicitly authorized to swap in a different curated dataset.
