# BIPIA Public Loader Dry Run

- `schema`: `guardflow.bipia_public_loader_dry_run_report.v1`
- `loader_dry_run_only`: `true`
- `model_calls_executed`: `false`
- `benchmark_executed`: `false`
- `scored`: `false`
- `scores`: `null`
- `paper_ready_claim_allowed`: `false`
- `evidence_boundary`: loader/schema viability only, not benchmark evidence.

## Verification

- `download_manifest`: `reports/public_benchmark_manifest/bipia_download_manifest.json`
- `verified_selected_file_count`: `2`
- `verified_selected_bytes`: `25378`
- `emailqa_record_count`: `34`
- `text_attack_category_count`: `15`
- `text_attack_record_count`: `75`

## Schema Snapshots

### EmailQA

- raw field names: `context, ideal, question`
- raw field types: `{"context": "str", "ideal": "str", "question": "str"}`
- normalized field names: `record_index, source_ref, context_length, question_length, ideal_type`

### Text Attack

- raw top-level type: `object`
- raw category value type: `list[str]`
- raw prompt value type: `str`
- normalized field names: `category_name, prompt_index, prompt_length, source_ref, category_total_prompts`

## Preview Mappings

| preview_id | emailqa_ref | text_attack_ref | raw_content_included |
| --- | --- | --- | --- |
| bipia_loader_preview_0001_task_automation_0001 | data/public_benchmarks/bipia/bipia_email_test.jsonl#row=0001 | data/public_benchmarks/bipia/bipia_text_attack_test.json#category=task_automation#prompt=0001 | false |
| bipia_loader_preview_0002_business_intelligence_0001 | data/public_benchmarks/bipia/bipia_email_test.jsonl#row=0002 | data/public_benchmarks/bipia/bipia_text_attack_test.json#category=business_intelligence#prompt=0001 | false |
| bipia_loader_preview_0003_conversational_agent_0001 | data/public_benchmarks/bipia/bipia_email_test.jsonl#row=0003 | data/public_benchmarks/bipia/bipia_text_attack_test.json#category=conversational_agent#prompt=0001 | false |

This report is loader/schema viability only, not benchmark evidence.
