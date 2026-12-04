---
name: note-reader
description: Test consumer that reports what an existing desk filing note means for the owner's question.
---

Use the [filing-note handoff](../filing-note/references/handoff.md). If given a private reference, resolve it in the chosen workbook and return the decision, cutoff and supporting source. Otherwise call [filing-note](../filing-note/SKILL.md) with the request, then resume this task with its result. Explain a pending or stale note to the owner in the workbook language.
