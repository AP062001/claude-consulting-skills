---
name: your-skill-name
description: >-
  One paragraph on what this skill produces and when Claude should use it. Name the
  phrases people actually type ("turn this into a board memo", "make me a deck for the
  steering committee"), and say what it is not for if another skill covers that.
---

# Your skill name

## What this produces

The finished output in two or three sentences, and the bar it has to clear (who reads it, what they need to be able to do with it).

## Workflow

1. Scope: the few questions that change the output (audience, length, format). Ask only those.
2. Research or inputs: where the facts come from and how they are checked.
3. Build: the steps and the scripts in `scripts/` that do them.
4. Check: how the output is verified before it is handed over (render it, count words, rerun the numbers).

## Rules

The handful of rules that make the output good. Keep them short and specific.

## Files

- `references/...`: longer guidance Claude reads when it needs it.
- `scripts/...`: runnable code, with a demo that works on placeholder data.
