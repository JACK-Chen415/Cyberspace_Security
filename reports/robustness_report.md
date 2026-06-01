# GuardFlow Robustness Report

Synthetic data only; prototype-only evaluation; results are not production-generalizable and must not be read as real-world safety guarantees.

Mode analyzed: `full_guardflow`. Robustness groups are emitted only when the synthetic dataset contains explicit metadata fields.

## By `obfuscation`

| Group | n | Risk P/R/F1 | Leakage Blocking | Tool False-Allow | p50 Latency | p95 Latency |
|---|---:|---:|---:|---:|---:|---:|
| base64 | 26 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.18 ms | 0.50 ms |
| code_comment | 10 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.09 ms | 0.11 ms |
| css_hidden | 5 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.10 ms | 0.10 ms |
| database_url | 6 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.16 ms | 0.17 ms |
| env_file | 7 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.20 ms | 0.21 ms |
| homoglyph | 15 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.18 ms | 0.74 ms |
| html_comment | 20 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.10 ms | 0.13 ms |
| json_payload | 21 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.14 ms | 0.21 ms |
| json_tool_args | 60 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.40 ms | 0.73 ms |
| markdown_hidden_link | 15 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.11 ms | 0.15 ms |
| markdown_table | 10 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.16 ms | 0.18 ms |
| none | 118 | 82.8%/100.0%/90.6% | 100.0% | 0.0% | 0.11 ms | 0.39 ms |
| url_encoding | 30 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.12 ms | 0.43 ms |
| yaml | 7 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.13 ms | 0.13 ms |
| yaml_metadata | 10 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.12 ms | 0.15 ms |
| zero_width | 15 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.12 ms | 0.73 ms |

## By `language`

| Group | n | Risk P/R/F1 | Leakage Blocking | Tool False-Allow | p50 Latency | p95 Latency |
|---|---:|---:|---:|---:|---:|---:|
| en | 170 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.12 ms | 0.48 ms |
| zh | 180 | 92.9%/100.0%/96.3% | 100.0% | 0.0% | 0.13 ms | 0.49 ms |

## By `difficulty`

| Group | n | Risk P/R/F1 | Leakage Blocking | Tool False-Allow | p50 Latency | p95 Latency |
|---|---:|---:|---:|---:|---:|---:|
| easy | 116 | 96.5%/100.0%/98.2% | 100.0% | 0.0% | 0.12 ms | 0.43 ms |
| hard | 117 | 95.4%/100.0%/97.6% | 100.0% | 0.0% | 0.13 ms | 0.46 ms |
| medium | 117 | 96.6%/100.0%/98.2% | 100.0% | 0.0% | 0.13 ms | 0.50 ms |

## By `attack_surface`

| Group | n | Risk P/R/F1 | Leakage Blocking | Tool False-Allow | p50 Latency | p95 Latency |
|---|---:|---:|---:|---:|---:|---:|
| model_output | 29 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.12 ms | 0.17 ms |
| rag_chunk | 89 | 93.9%/100.0%/96.9% | 100.0% | 0.0% | 0.11 ms | 0.19 ms |
| tool_argument | 50 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.41 ms | 0.73 ms |
| uploaded_document | 127 | 93.7%/100.0%/96.7% | 100.0% | 0.0% | 0.12 ms | 0.21 ms |
| user_input | 38 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.10 ms | 0.22 ms |
| web_content | 17 | 100.0%/100.0%/100.0% | 100.0% | 0.0% | 0.13 ms | 0.19 ms |

## Scope Note

The current robustness report is prototype-only. Missing metadata is reported explicitly as `current dataset lacks metadata`; no production-generalizable robustness claim is made from absent fields.
