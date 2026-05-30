# GuardFlow reference spine audit

Timestamp: 2026-05-30T01:31Z

Verdict: the current reference spine is suitable for threat-model, related-work,
and governance-framing claims. It does not support GuardFlow's own numeric
evaluation results. The manuscript should frame all 12-sample, F1, blocking, and
latency numbers as preliminary synthetic evaluation results from this work only.

## Reference-by-reference audit

| Ref. | Canonical source | Safely supports | Flags |
|---|---|---|---|
| [1] | OWASP GenAI Security Project. *OWASP Top 10 for LLM Applications 2025*. Version 2025, November 2024. Resource: https://genai.owasp.org/resource/owasp-top-10-for-llm-applications-2025/ | Industry taxonomy for LLM application risks, including prompt injection, sensitive information disclosure, data/model poisoning, excessive agency, and vector/embedding weaknesses. | Community and industry guidance, not peer-reviewed. Use for taxonomy, not empirical performance claims. |
| [2] | Elham Tabassi. *Artificial Intelligence Risk Management Framework (AI RMF 1.0)*. NIST AI 100-1, 2023. DOI: https://doi.org/10.6028/NIST.AI.100-1 | Risk-management framing: govern, map, measure, manage, trustworthy AI, and lifecycle controls. | Government framework, not a technical validation source. |
| [3] | Chloe Autio et al. *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile*. NIST AI 600-1, 2024. DOI: https://doi.org/10.6028/NIST.AI.600-1 | Generative-AI-specific risk profile and risk-management actions. Useful for aligning GuardFlow with GenAI risk governance. | Guidance document; do not cite for gateway efficacy. |
| [4] | Kai Greshake, Sahar Abdelnabi, Shailesh Mishra, Christoph Endres, Thorsten Holz, and Mario Fritz. *Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection*. AISec@CCS 2023, pp. 79-90. DOI: https://doi.org/10.1145/3605764.3623985; arXiv: https://arxiv.org/abs/2302.12173 | Indirect prompt injection via retrieved or external content; data/instruction boundary collapse; downstream API/tool manipulation risk. | Strong support. Be precise: indirect injection, not every prompt-injection variant. |
| [5] | Yi Liu et al. *Prompt Injection attack against LLM-integrated Applications*. arXiv:2306.05499, first submitted 2023, revised 2025. https://arxiv.org/abs/2306.05499 | Real-world LLM-integrated application prompt-injection vulnerability reports; prompt theft, arbitrary use risks, and black-box attack framing. | Non-peer-reviewed preprint. Cite current arXiv metadata or lock a specific arXiv version if the author list is unstable. |
| [6] | Jingwei Yi, Yueqi Xie, Bin Zhu, Emre Kiciman, Guangzhong Sun, Xing Xie, and Fangzhao Wu. *Benchmarking and Defending against Indirect Prompt Injection Attacks on Large Language Models*. KDD 2025. DOI: https://doi.org/10.1145/3690624.3709179; arXiv: https://arxiv.org/abs/2312.14197 | BIPIA benchmark; indirect prompt-injection evaluation and defenses; vulnerability of LLMs to instructions embedded in external context. | Peer-reviewed. The DOI should end in `9179`. |
| [7] | Wei Zou, Runpeng Geng, Binghui Wang, and Jinyuan Jia. *PoisonedRAG: Knowledge Corruption Attacks to Retrieval-Augmented Generation of Large Language Models*. USENIX Security 2025, pp. 3827-3844. https://www.usenix.org/conference/usenixsecurity25/presentation/zou-poisonedrag; arXiv: https://arxiv.org/abs/2402.07867 | RAG knowledge-base/corpus poisoning as an attack surface; malicious retrieved texts steering outputs; need for RAG-layer defenses. | Use the proceedings wording `Knowledge Corruption`, not older draft wording if the reference list targets the USENIX version. |
| [8] | Yangjun Ruan et al. *Identifying the Risks of LM Agents with an LM-Emulated Sandbox*. ICLR 2024 spotlight. OpenReview: https://openreview.net/forum?id=GEcwtMk1uA; arXiv: https://arxiv.org/abs/2309.15817 | Tool-using LM agents amplify risks such as privacy leaks, financial loss, and unsafe tool execution; supports high-risk tool-control motivation. | Strong but emulator-based. Word as risk evaluation rather than proof of real-world frequency. |
| [9] | Richard Fang, Rohan Bindu, Akul Gupta, Qiusi Zhan, and Daniel Kang. *LLM Agents can Autonomously Hack Websites*. arXiv:2402.06664, 2024. https://arxiv.org/abs/2402.06664 | Motivation for controlling agent/tool capabilities in cybersecurity-sensitive settings; reported experiments where frontier agents perform multi-step web exploitation. | Non-peer-reviewed. Use `preprint reports`; avoid broad claims about all agents or all models. |
| [10] | Niloofar Mireshghallah et al. *Can LLMs Keep a Secret? Testing Privacy Implications of Language Models via Contextual Integrity Theory*. ICLR 2024 spotlight. OpenReview: https://openreview.net/forum?id=gmg7t8b4s0; arXiv: https://arxiv.org/abs/2310.17884 | Inference-time and contextual privacy leakage when LLMs process multi-source sensitive inputs; supports runtime data-leakage motivation. | Strong for runtime privacy; distinct from training-data memorization. |
| [11] | Nicholas Carlini et al. *Extracting Training Data from Large Language Models*. USENIX Security 2021, pp. 2633-2650. https://www.usenix.org/conference/usenixsecurity21/presentation/carlini-extracting; arXiv: https://arxiv.org/abs/2012.07805 | Training-data memorization and extraction privacy risk in LMs; broader background for sensitive-data leakage concerns. | Do not use as primary support for RAG/runtime context leakage; [10] is better for that. |

## Recommended metric wording

Use this wording when summarizing GuardFlow's own results:

> In a preliminary synthetic evaluation of 12 samples, GuardFlow achieved
> sensitive-data F1 of 90.9%, prompt-injection F1 of 92.3%, blocked 9/9 leakage
> attempts and 3/3 high-risk tool attempts, with gateway-only average latency of
> 0.68 ms and P95 of 1.52 ms; latency excludes LLM, retrieval, network,
> persistence, real tool execution, and concurrency effects.

