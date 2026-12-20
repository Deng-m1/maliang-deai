# Maliang De-AI for Dify

Scan AI writing patterns across **5 domains** (fiction, articles, academic papers, marketing copy, technical docs; ZH/EN/JA/KO), verify **Fact-Lock v2** anchors after any LLM rewrite, and optionally polish Chinese prose with the **Maliang Dedicated Chinese De-AI API v1** — directly inside Dify workflows, chatflows, and agents.

- **Source repository:** https://github.com/Deng-m1/maliang-deai
- **API documentation & free web trial:** https://maliangwriter.com/developers/de-ai/
- **Simplified Chinese README:** [readme/README_zh_Hans.md](readme/README_zh_Hans.md)

## Verified Benchmark Results (30-Chapter Same-Window Chinese Evaluation)

Across 30 synthetic multi-model Chinese chapters evaluated under the same external Chinese AI detector window (Dec 2026, zero real user drafts):

| Approach | AI + Suspected AI Share | Confirmed AI Score | 0.0% Confirmed AI Rate | 100% Human Rate | Avg Human Share | Exact Numbers & Faithfulness |
|---|---:|---:|---:|---:|---:|---:|
| Raw Multi-Model Drafts | **98.7%** (53.9% AI + 44.8% Suspected) | 53.9% | 2 / 30 (6.7%) | 0 / 30 (0.0%) | 1.3% | 30 / 30 |
| General LLM DIY Prompt Skill | **97.2%** (29.1% AI + 68.2% Suspected) | 29.1% | 7 / 30 (23.3%) | 0 / 30 (0.0%) | 2.8% | 28 / 30 (2 errors) |
| **Maliang De-AI API v1 + Fact-Lock** | **2.6%** (**0.0%** AI + 2.6% Suspected) | **0.0%** | **30 / 30 (100.0%)** | **25 / 30 (83.3%)** | **97.4%** | **30 / 30 (100%)** |

- **Offline zero-key scanner calibration** (618 synthetic AI vs 300 human chapters): **ROC-AUC = 0.9589**, **91.4%** AI recall (score >= 28), **0.3%** human high-risk false positive (score >= 55), **96.0%** post-rewrite drop to `low` (`< 28`).

## Tools Included

| Tool | Execution | API Key Required | What It Does |
|---|---|---|---|
| **Scan AI Tics** (`scan_ai_tics`) | Local offline | No | Scans ZH/EN/JA/KO text across 5 domain profiles (`fiction`, `article`, `academic`, `marketing`, `tech`) and returns `style_signal_score` (0–100), risk tier, confidence, matched phrases, rhythm metrics, and priority paragraphs. |
| **Extract Fact-Lock Anchors** (`extract_fact_lock`) | Local offline | No | Extracts domain-aware protected anchors (numbers, citations, LaTeX math, fenced/inline code, CLI flags, prices, URLs, headings, dialogue quotes) before an LLM rewrite node. |
| **Verify Fact-Lock Diff** (`verify_fact_diff`) | Local offline | No | Audits `original_text` vs `rewritten_text` to verify `fact_pass`, missing/added anchors, before/after `style_signal_score` delta, and optional unified diff. |
| **Estimate Chinese De-AI Credits** (`deai_quote`) | Cloud API (`maliangwriter.com`) | Optional (`maliang_api_key`) | Quotes credits (40 credits / 1,000 non-whitespace Chinese chars, 25 minimum) and checks account balance before rewriting. |
| **Rewrite Chinese Prose** (`deai_rewrite`) | Cloud API (`maliangwriter.com`) | Optional (`maliang_api_key`) | Submits Chinese prose (30–100,000 non-whitespace chars) to Maliang De-AI API v1 with `Idempotency-Key`, polls until completion, and runs local Fact-Lock v2 audit automatically. |

## Setup & Credentials

1. Install **Maliang De-AI** from the Dify Marketplace.
2. Open the plugin provider configuration:
   - **Local offline mode (free, zero outbound calls):** Leave `maliang_api_key` empty and click Save. `scan_ai_tics`, `extract_fact_lock`, and `verify_fact_diff` are ready immediately.
   - **Cloud Chinese De-AI mode (optional):** Create an API key (`ml_sk_...`) at [maliangwriter.com/developer/api-keys](https://maliangwriter.com/developer/api-keys) (free accounts include **1,000 credits/month** ≈ 25,000 Chinese chars) and paste it into `maliang_api_key`.
3. Add the tools to any Dify Workflow, Chatflow, or Agent:
   - **Recommended Dify Workflow loop:** `scan_ai_tics` → `extract_fact_lock` → LLM or `deai_rewrite` → `verify_fact_diff`.

## Connection Requirements

- **Local tools:** None (100% in-memory Python standard library).
- **Optional cloud tools:** HTTPS egress to `https://maliangwriter.com/api/v1/external/v1/*`.
- **Quota & language scope for cloud API:** Simplified and Traditional Chinese prose (`30–100,000` non-whitespace chars), 40 credits per 1,000 chars (25 credits minimum per job), with automatic full credit restoration on failed jobs. Non-Chinese text returns HTTP 422 before deducting credits; for English/Japanese/Korean drafts, pair `scan_ai_tics` + `extract_fact_lock` + your Dify LLM node + `verify_fact_diff`.
