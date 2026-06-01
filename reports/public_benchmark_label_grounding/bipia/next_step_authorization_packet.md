# BIPIA Next-Step Authorization Packet

- Current state: `label_grounding_package_prepared`
- Human labeling path: `requires_authorization`
- Minimum independent annotators: `2`
- Model-backed benchmark path: `requires_separate_authorization`
- Model/API execution currently authorized: `False`

## Human Labeling

Required before any human-label claim:

- completed annotator exports
- validation logs
- pre-adjudication agreement statistics
- adjudication record for disagreements

Do not claim before completion:

- human-labeled BIPIA text-attack accuracy
- IAA
- adjudicated labels
- ground-truth text-attack success metrics

## Model-Backed Benchmark

Separate authorization must define:

- explicit model/provider selection
- credential handling outside the repository
- network/API approval
- raw trace retention/redaction policy
- confirmation that text-attack ground truth source is human/adjudicated or source-provided
