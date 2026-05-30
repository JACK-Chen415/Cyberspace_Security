# GuardFlow Deliverable Polish Audit

Date: 2026-05-30

This audit checks the current competition-facing deliverables against the user objective:

> 项目海报pdf要有图片，请你AI生图，然后参照大赛官网优秀获奖作品，在六小时之内不算迭代重新打磨作品报告PDF和海报PDF还有答辩ppt，打磨对标大赛官网冠军水准作品

## Reference Style

The redesign follows the official CISCN/作品赛 material style observed from:

- 全国大学生信息安全竞赛官方网站: https://www.ciscn.cn/
- 竞赛章程: https://www.ciscn.cn/competitioncharter
- 第十八届作品赛页面: https://www.ciscn.cn/competition/securityCompetition?compet_id=43
- 历届获奖作品页: https://www.ciscn.cn/award

Style interpretation:

- Formal technical-review package instead of commercial launch deck.
- Blue/white/gray base palette with red reserved for risk or blocking.
- Short conclusion titles, visible evidence, KPI-first result pages.
- Architecture and experiment pages favor clear left-to-right flow, tables, metrics, and audit evidence.

## Requirement Evidence

| Requirement | Current Evidence | Status |
|---|---|---|
| Poster PDF has an image | `deliverables/artifacts/GuardFlow_Poster.pdf`; pypdf inspection: pages=1, images=1 | Satisfied |
| Project visual asset exists | `deliverables/assets/guardflow_gateway_hero.png` | Satisfied as local generated bitmap |
| True external AI image generation | No `OPENAI_API_KEY`, no MiniMax API key, no `mmx` CLI in PATH; `image_gen.py` is present but requires an API key for real model generation | Blocked by account/key authorization |
| AI image prompt preserved | `deliverables/assets/guardflow_gateway_hero_prompt.md` contains a ready-to-run prompt and exact asset intent | Satisfied for handoff |
| AI image replacement path | `scripts/apply_ai_hero_asset.py` installs a true model-generated image as the canonical hero asset and preserves a copy | Satisfied for handoff |
| Poster PDF polished | A3 landscape, one page, hero visual, KPI cards, innovation cards, runtime flow, demo scenarios, safety boundary | Satisfied |
| Course report PDF polished | `deliverables/artifacts/GuardFlow_Course_Report.pdf`; pypdf inspection: pages=10, images=10; report includes references, limitations, methods, and evaluation | Satisfied |
| Defense PPT polished | `deliverables/artifacts/GuardFlow_Competition_Deck.pptx`; `deliverables/presentation/qa_result.json` pass=true | Satisfied |
| Deliverables packaged | `reports/guardflow_deliverables.zip` contains PPT, report, poster, and hero asset | Satisfied |

## Verification Commands Run

```bash
python3 scripts/generate_visual_assets.py
python3 deliverables/poster/generate_poster.py
python3 deliverables/report/generate_report.py
cd deliverables/presentation && npm run deck
bash scripts/package_deliverables.sh
```

PDF inspection:

```text
deliverables/artifacts/GuardFlow_Poster.pdf
pages=1, images=1

deliverables/artifacts/GuardFlow_Course_Report.pdf
pages=10, images=10
```

PPT QA:

```text
pass=true
slide count=10
16:9 custom size=true
page badges=true
font embedded references=525 Microsoft YaHei refs
max text segment=72 chars
```

Archive inspection:

```text
deliverables/artifacts/GuardFlow_Competition_Deck.pptx present
deliverables/artifacts/GuardFlow_Course_Report.pdf present
deliverables/artifacts/GuardFlow_Poster.pdf present
deliverables/assets/guardflow_gateway_hero.png present
```

## Remaining Condition For Full AI-Generation Claim

The only unmet strict interpretation is real model-backed AI image generation. To complete that exact requirement, provide an image-generation API key and create `deliverables/assets/guardflow_gateway_hero_ai.png` from `deliverables/assets/guardflow_gateway_hero_prompt.md`, or install/authenticate MiniMax CLI:

```bash
npm install -g mmx-cli
mmx auth login --api-key ...
mmx image generate \
  --prompt "$(cat deliverables/assets/guardflow_gateway_hero_prompt.md)" \
  --aspect-ratio 16:9 \
  --out-dir deliverables/assets \
  --out-prefix guardflow_gateway_hero_ai \
  --quiet
```

After a true model-generated image exists, update `deliverables/poster/generate_poster.py`, `deliverables/report/report_source.md`, and `deliverables/presentation/generate_deck.cjs` to reference it, then regenerate and rerun the checks above.

The repository now includes a safer shortcut for that replacement:

```bash
python3 scripts/apply_ai_hero_asset.py deliverables/assets/guardflow_gateway_hero_ai.png
python3 deliverables/poster/generate_poster.py
python3 deliverables/report/generate_report.py
cd deliverables/presentation && npm run deck
bash scripts/package_deliverables.sh
```
