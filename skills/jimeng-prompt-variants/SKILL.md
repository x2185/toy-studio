---
name: jimeng-prompt-variants
description: Convert a TikTok product storyboard into JiMeng video-generation prompts, reference-asset instructions, negative constraints, and a meaningful 20-video variation matrix. Use before manually generating in JiMeng or preparing future JiMeng API tasks.
---

# JiMeng prompts and variation matrix

Turn each storyboard shot into a clear generation brief. This skill writes prompts only; do not submit paid generation tasks without the user's explicit confirmation.

## Prompt construction

For each AI-assisted shot, output:

- **Purpose and duration** (normally 4–10 seconds)
- **Reference assets** and their role: product identity, appearance, setting, motion, or end frame
- **Positive prompt**: subject, exact product, action, setting, framing, camera movement, lighting, style, vertical 9:16
- **Continuity locks**: product color, shape, logo/text, included parts, hand/scale, and transition in/out conditions
- **Negative constraints**: extra accessories, changed labels, warped geometry, unreadable text, extra fingers, duplicate product, unrelated brands, unsafe use
- **Acceptance checks** before using the clip in an edit

Use concise English prompts unless the target interface requires Chinese. Never claim a real person endorsed the product. Do not ask for copyrighted characters, deceptive packaging, or unsafe child behavior.

## Create 20 genuine variants

Build a matrix of **5 creative routes × 4 structural variants**. Each variant must change at least two of: hook, proof sequence, first image, footage mix, narrator angle, caption angle, CTA, setting, or edit rhythm.

For each variant provide:

- ID, route, hook, proof emphasis, footage mix, CTA
- The first-shot prompt and any changed-shot prompt
- Why it differs from the other variants
- Whether it is safe to make with existing assets or requires new footage

Preserve factual claims and the product identity across every variation. Generate short clips for assembly; do not assume a single 30-second generation is available.
