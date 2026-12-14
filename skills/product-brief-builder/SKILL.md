---
name: product-brief-builder
description: Turn product images, product pages, raw UGC footage notes, selling points, and restrictions into a factual reusable TikTok Shop product brief. Use when preparing a product before creating TikTok video styles, English scripts, storyboards, prompts, or creative variants.
---

# Product brief

Build a factual source of truth before writing creative. Do not invent specifications, age ranges, results, certifications, compatibility, prices, or product features.

## Collect

Request only missing essentials:

- Product name and TikTok Shop product-page link or copy
- Main image, detail images, and available raw footage
- Audience/market, language, and target video length
- Verifiable selling points and play/function demonstrations
- Claims, scenes, people, logos, and words to avoid
- CTA and any disclosure requirements

## Produce

Return a compact `PRODUCT_BRIEF` with these sections:

1. **Facts** — exact product, included items, demonstrated functions, verified specifications.
2. **Assets** — main image, detail images, footage inventory and usable moments.
3. **Audience & positioning** — configurable; do not assume children even for toys.
4. **Proof hierarchy** — strongest visual proof first, then supporting details.
5. **Restrictions** — unverified claims, safety limits, likeness/brand restrictions, forbidden visuals.
6. **Creative inputs** — 3–5 hookable tensions or moments grounded in the material.
7. **Open questions** — facts that must be confirmed before use.

Use `confirmed`, `inferred`, or `unknown` labels for every nontrivial claim.

## Guardrails

- Use real product assets as the identity reference; require explicit approval before generating altered product visuals.
- Separate adult purchaser from child participant. Do not target or persuade children directly.
- Flag health, educational, safety, comparative, scarcity, and performance claims for verification.
- Keep the brief reusable across UGC, product showcase, and later performance analysis.
