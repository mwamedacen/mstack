---
name: curate-doc
description: Use when writing, rewriting or tidying a plan, spec, design doc, report, README or any document someone will read later, especially one built from a long conversation, research notes, review findings or earlier drafts, or when asked to curate a document, drop interim chatter or make it focus on the problem.
---

# Curate a document

Write or tidy one document so that it states the subject as it stands, then show the result against the original before it replaces it.

## When to use

- Use to write, rewrite or tidy a plan, a spec, a design doc, a report, a README or any document someone will read later, above all one built from a long conversation, research notes, review findings or earlier drafts.
- Use when asked to curate a document, to drop interim chatter, or to make a document focus on the problem.
- Not for one precise change to an important document (a fact, a figure, a sentence): use `revise-doc-lite`.
- Not for a rewrite, an enrichment or a merge of an important document that must lose nothing: use `orca-revise-doc-heavy`.

## Inputs

- The notes, the conversation or the earlier drafts the document is built from.
- For the last step, when the document already existed: a way to show the user a diff. `diff -u` in the conversation is enough; a side-by-side view is better when there is one (see Harness notes).

## Steps

A document is read later by someone who was not in the conversation. It states the subject as it stands now: the problem, the solution and what can go wrong. How the content was produced stays in the conversation.

1. **Choose where to write.** A new document is written at its path. A document that already exists is curated in a file beside it, `<name>.new.<ext>`; the original stays as it is until the last step. When the repo's agent instructions (for example its `AGENTS.md`) ask for a backup before an in-place rewrite, copy the old version first. Quotes and the decision record can live in that backup.

2. **Write these parts, in this order.**

   1. **Context**: the problem, its constraints and its requirements, written as current facts.
   2. **Solution**: the design or answer as it stands: structure, components, steps, and how it is checked. Each decision is written as its result. When the reason prevents a mistake, the reason goes in the same sentence.
   3. **Gotchas**: one or two lines each, saying what can go wrong and how the solution handles it. Each fact that still needs checking appears here once, with how to check it.
   4. **Open decisions**, only if some remain: one line each, naming the choice and the default if nobody decides.
   5. **Sources**, only if readers need them: external documents a reader can open (title or URL). Add a read date only for a page you opened yourself.

   If the repo's instructions require a header (for example a date or an author line), write exactly that header above Context.

   Every sentence is a statement about the subject. Table columns describe the subject: what, why, how, when it runs, done when. Keep the document's language and the repo's conventions.

3. **Turn the notes into the document.**

   | In the notes | In the document |
   |---|---|
   | A decision, who made it and when | The decision, as a fact in Solution |
   | A finding from research, a review or a test | The resulting fact, in Solution or Gotchas |
   | A quote from a person or a page | The fact it supports; the page goes in Sources |
   | Earlier drafts and what changed | The current version only |
   | An option that was dropped | One Gotchas line if a reader could plausibly reintroduce it; otherwise nothing |
   | Open points from the discussion | Open decisions |
   | Status, authorship, dates of the work | Only the header the repo requires |

4. **Check before finishing.** Read each sentence and ask: would the reader build, decide or avoid something differently without it? If not, cut it. Then:

   - The parts are Context, Solution, Gotchas, then Open decisions and Sources when needed.
   - Each fact appears once.
   - A reader who never saw the conversation understands every line.

5. **Show old and new, then replace**, last, once the curation is finished, and only when the document already existed. Show the user the finished curation against the original: side by side when your setup has a way to (see Harness notes), otherwise the output of `diff -u <doc> <name>.new.<ext>` in the conversation. Ask one question: keep the new version, or leave the old one. On keep, copy the old version to the backup folder `/tmp/curate-doc/` (where there is no `/tmp`, or it cannot be written, the same folder under the OS temp folder) as `<name>.<YYYYMMDD-HHMMSS>.<ext>`, then move `<name>.new.<ext>` over the document. Otherwise the document stays as it was and the curated file stays beside it, to be fixed. A new document has no old version: skip this step.

## Output

- The document, in the shape of step 2.
- For a document that already existed: old and new shown to the user, and one question, keep the new version or leave the old one. After the answer, one line: what the document now holds, and where the old version is.
- Never a commit: committing stays the user's step.

## Failure handling

| What happens | Do |
| --- | --- |
| The notes contradict each other and the document cannot settle it | Write the point under Open decisions, with the default if nobody decides. Do not pick silently. |
| A fact cannot be checked | Write it once under Gotchas, with how to check it. |
| No side-by-side view is available, or it does not open | Show the output of `diff -u <doc> <new>` in the conversation and ask the same question. |
| The user wants the old version back after the replacement | Copy it back from the backup folder. The curated text is then gone from the document: save it beside the document first, to be fixed. |
| The backup folder cannot be written | Do not replace the document. Tell the user, and ask where the old version should go. |

## Harness notes

- **Orca (the L2 harness), when the session runs in it:** the skill works without it. With the `orca` command and the `orca-revise-doc-heavy` skill installed beside this one, do the last step as a side-by-side review in an Orca diff tab: follow `review-in-orca.md`, in the folder of the `orca-revise-doc-heavy` skill, with `<doc>` the original, `<new>` the `<name>.new.<ext>` and the same backup folder. Its `review_in_orca.py` copies the old version, opens the tab, and keeps the new version or puts the old one back on the user's word. If the tab does not open, follow the failure table of that page.
