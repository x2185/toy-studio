---
name: physical-product-action-references
description: Preserve real product structure and handling by matching every fine mechanical action in an AI product video to supplied action photos or footage. Use for products that must be opened, assembled, loaded, inserted, fastened, or tapped in a specific way.
---

# Physical Product Action References

## Purpose

Prevent a video model from inventing product mechanics when the user has supplied evidence of the real action.

## Before planning or prompting

1. Inventory provided images and videos separately for:
   - complete product identity;
   - each mechanical state (closed, opened, component separated, inserted/loaded, reassembled);
   - each payment or interaction state.
2. Create an action-reference map before drafting prompts. For each required action, name the best source asset. Do not treat a full-product beauty image as sufficient evidence of a hidden mechanism when a state-specific source exists.
3. If the only action evidence reveals personal, card, brand, price, or other prohibited information, create or request a cropped/anonymized derivative before using it as a model reference.

## Generation rules

- Assign one fine mechanical action per generated clip. Use short clips when a hand interacts with a seam, card slot, cap, screw joint, latch, or small opening.
- State the beginning state, the only permitted motion, and the required end state. Do not combine opening, loading, and closing in one short prompt unless the supplied footage proves that sequence is stable.
- Use the action-specific reference for the clip that depicts that state. Use a clean full-product reference for hero, scale, and transition shots.
- For a continuation, inspect the previous result's stable end frame. Continue only if that frame visibly matches the next clip's required starting state; otherwise regenerate the failed clip rather than forcing continuity.
- Preserve the supplied product's shape, color, connectors, component count, and true hand-held scale. Explicitly reject duplicate, oversized, floating, warped, or disconnected products, and malformed hands.

## Review gate

Reject a generated clip when any of these occur:

- the product mechanism differs from its action reference;
- a required opening, slot, or join is invented, moved, or missing;
- the action sequence becomes ambiguous or physically impossible;
- prohibited readable details appear;
- the final state cannot serve as the next action's reference.

Keep the original script and action-reference map when rejecting a clip. Record the failure reason and regenerate only that clip.
