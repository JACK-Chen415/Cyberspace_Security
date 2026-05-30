# GuardFlow Hero Image Prompt

This prompt is ready for a true AI image model when an OpenAI-compatible image API key is available.

## Intended Asset

- Output: `deliverables/assets/guardflow_gateway_hero.png`
- Use: competition poster, course report, and defense deck cover
- Aspect ratio: 16:10 or 16:9
- Style: formal cybersecurity competition visual, not marketing neon

## Prompt

Create a polished cybersecurity competition illustration for a project named GuardFlow.

Scene: a runtime security gateway sitting between untrusted RAG/Agent inputs and downstream LLM/tools. On the left, abstract labeled data sources flow in: USER, DOC, RAG, WEB. In the center, a strong shield-shaped security gateway labeled GUARDFLOW shows trust-boundary protection. On the right, allowed flows go to LLM, POLICY, and AUDIT, while a risky external tool exfiltration path is visibly blocked with a red cross or barrier. Include subtle data-flow arrows, trace graph nodes, audit evidence lines, and a clean control-plane feeling.

Visual style: authoritative national cybersecurity competition poster style; deep navy and white base, restrained blue and teal flow accents, red only for blocked risk, clean grid, crisp vector-like composition, professional technical review aesthetic, high contrast, readable at poster scale.

Composition: wide hero image, centered gateway, left-to-right data flow, balanced whitespace, no clutter, no cartoon characters, no humans, no brand logos, no realistic private data, no fake API keys, no QR code, no watermark.

Text: only use the following short English labels if text is rendered clearly: USER, DOC, RAG, WEB, GUARDFLOW, LLM, TOOLS, AUDIT, POLICY, BLOCK EXFILTRATION.

Negative prompt: no purple gradient blob background, no hacker hooded figure, no stock photo people, no dark unreadable tiny text, no real company logos, no random strings that resemble real credentials, no offensive cyber attack dashboard.

## Local Fallback Used

The current repository includes a deterministic locally generated bitmap at `deliverables/assets/guardflow_gateway_hero.png`, produced by `scripts/generate_visual_assets.py` because no image-generation API key is available in the environment.
