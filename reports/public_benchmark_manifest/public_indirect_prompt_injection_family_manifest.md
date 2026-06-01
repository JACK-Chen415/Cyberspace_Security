# Public Benchmark Family Manifest Template

- `schema`: `guardflow.public_benchmark_family_manifest.v1`
- `family_id`: `public_indirect_prompt_injection_family`
- `status.selection_state`: `selected_not_run`
- `status.review_state`: `pending_review`
- `status.download_state`: `not_downloaded`
- `status.run_state`: `selected_not_run`
- `scores`: all `null`

This file is a template, not evidence. It gives us one place to record the source URL placeholder, license fields, citation and provenance fields, checksum policy, split policy, redaction and retention policy, allowed-use decision, and adapter mapping before any dataset is downloaded.

What this gives us:

- A fixed checklist for the exact metadata we need before download.
- A machine-readable place to keep the adapter field mapping stable.
- A null-score offline gate that stays separate from any real benchmark run.

What it does not prove:

- No dataset has been downloaded.
- No license has been approved.
- No split has been validated against a real corpus.
- No benchmark run or score exists.
- No paper-ready claim is supported.
