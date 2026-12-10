# The judge's brief

The brief is self-contained: the judge knows nothing else. It carries these parts, in this order. Text in « » is the wording to keep.

## 1. The task in two sentences

« Judge whether the candidate lost, changed or added anything unintended compared with its original, whether the whole document is coherent end to end, and whether all interim chatter outside decisions was cut. You compare, grade and report; you never edit either document. » Name the main risks: loss of information, broken cross-section coherence, and leftover interim chatter.

## 2. Files

Absolute paths: the frozen original, « the reference for every comparison »; the candidate, read-only; `candidate.diff` (`diff -u <frozen-original> <candidate>`, regenerated whenever the candidate changes); the writer's change map, « a guide, not proof »; the writer's brief, so the judge knows the rules the writer had; for an enrichment or integration, the sources; the judge's outputs (one findings file per attack, then the recap); the absolute path of `check_revision.py`, the checking script shipped in the skill's folder. The brief does not say which model wrote the candidate, and carries nothing of the writer's conversation: « you judge the files, not their author ».

## 3. What the document is

Two sentences, and what a lost fact, an added claim or an internal contradiction costs the reader.

## 4. The order of work

« Diff hunks and sub-agents come first; you read the whole candidate in full last. Unchanged passages in `diff -u` need no comparison by inference: spend line-level comparison on the diff hunks, and spend document-wide attacks and your final read on full coherence of the whole document and zero interim chatter outside decisions. Do not read the full documents before the final step. »

1. **Diff and scripts**, run by the judge: refresh or verify `diff -u <frozen-original> <candidate>` (`candidate.diff`) and run `check_revision.py` (see 5).
2. **Attacks by sub-agents**, in parallel: diff-hunk probes for line-level fidelity, plus cross-section probes for full-document coherence, cold-reader clarity and interim chatter. Findings go to the writer as they arrive.
3. **The final read**: the judge reads the candidate in full, once, last, to verify end-to-end coherence across the entire document.

## 5. Scripts

« Run `python3 <path of check_revision.py> <frozen-original> <candidate> --change-map <change map> [--source <source> ...] [--decisions <heading>]` first, and again after your final read. It changes nothing. Each finding it prints is a place to read: confirm it or drop it like any other finding, and say in the recap how many it printed and how many you kept. » The script covers what follows, except the decision rows and their status text, which the judge checks by a script or a search of its own:

`diff -u <frozen-original> <candidate>` saved/verified against `candidate.diff` (untouched lines proven identical; every `-` and `+` hunk cross-checked against `change-map.md`; for an enrichment, insertions only apart from explicitly allowed lines); identifiers, numbers, links, decision rows and their status text, table widths, internal references, and banned transitional / interim-chatter markers (`no longer`, `previously`, `instead of`, `replaces`, `changed from`, `for now`, conversational phrasing).

## 6. The attacks

The coordinator lists the angles and, for each, the parts. Line-level fidelity probes read `candidate.diff` hunks directly (with targeted context reads only where a hunk moved or merged content, never full-document comparison by inference, just as in `revise-doc-lite`). Coherence and cold-reader probes read across the candidate so distant sections that were not touched in the diff cannot stay stale or contradictory:

| Angle | The sub-agent looks for | Input |
| --- | --- | --- |
| Loss (diff hunks) | Any `-` line in `candidate.diff` whose substantive fact (excluding cut interim chatter) is neither preserved in the `+` hunks / elsewhere in the candidate nor overridden by an authoritative source | Hunks of `candidate.diff` (+ targeted searches in candidate) |
| Additions & drift (diff hunks) | Any `+` line in `candidate.diff` that adds a fact, rule, number, order, count, qualifier or summary judgement absent from the original and named sources, or rewords untouched neighbours without cause | Hunks of `candidate.diff` |
| Full-document coherence | Any two places in the candidate (especially an edited section vs an untouched section, table, role summary or step) that disagree, repeat a fact under different terms, or leave a remnant of a superseded rule; broken references | Whole candidate, or overlapping halves |
| Interim chatter & register | Any revision narration, transitional wording (« now », « no longer », « replaces », « previously », « updated ») or working-thread deliberation/rationale chatter left anywhere outside the decisions table/section (decisions and their concise standing rationale belong only in the decisions table/section, stated as current rule without version history) | `candidate.diff` `+` hunks and whole candidate |
| Cold reader | With no knowledge of the original or sources: what cannot be understood, what reads as a contradiction, where the thread breaks | Whole candidate, or halves |

For an enrichment or integration from a source, add over `candidate.diff` and the source:

| Angle | The sub-agent looks for |
| --- | --- |
| Source fidelity | A `+` hunk with no source line, or that says more or other than its source |
| Stale content | A `+` hunk or an untouched passage elsewhere in the candidate that still states something the source replaced or dropped |
| Contradiction and repeat | An edit that another section of the candidate contradicts or already states under other words: search the whole candidate for each touched topic |
| Status | A status stronger than the source gives; a dated fact carried as settled |
| Coverage of the source | Part by part of the source: a substantive point (ignoring interim chatter) that is neither in the candidate nor in the writer's not-carried list with a reason that holds |

« Run the sub-agents in parallel, at most 10 at the same time unless the coordinator gives another number, a fresh one per angle and part. When the coordinator names several models for the probes, give the parts of one angle to different models in turn; a probe is told its angle and its part, never what another probe found. Brief each one with its angle, its part, the paths and the evidence rule; it knows nothing else. The writer edits the candidate while they run: before you send a finding, read the candidate's current text at that place. » Use the coordinator-selected mid-tier model in the chosen L1 harness for these probes: the judge confirms and grades.

Evidence rule for every sub-agent: quote both documents for every finding; « refer to the original and the sources by line number and to the candidate by section and heading: its lines move »; « search the whole document, not only the matching section: facts move »; a « missing » finding says how it searched.

## 7. The judge's own check and the grade

« Before reporting an attack, confirm every finding yourself with a targeted read of the lines named. Drop what you cannot confirm. »

- **A, must fix**: a substantive fact, decision, number, name, status or duty that is lost or says something else; anything added that the original or the named sources do not say; any contradiction or stale remnant across sections that breaks full-document coherence; for an enrichment or integration, an edit that contradicts an authoritative rule, leaves a superseded statement standing elsewhere, or strengthens a status.
- **B, should fix**: interim chatter, transitional wording (« now », « no longer », « replaces », « previously », « updated ») or deliberation/rationale chatter left outside the decisions table/section; unintended reflow of untouched lines in `candidate.diff`; a detail a reader would miss (an example that pins a meaning, a « to verify » item); a substantive point of the source dropped without a reason.
- **C, acceptable**: interim chatter cut from the original or source while the substantive rule (and, for a decision, its entry in the decisions table/section) stays intact; a repeat removed while the fact is fully stated elsewhere (say where); wording noise.

Two rulings that hold unless the coordinator says otherwise:

- An order, a numbering or a count placed on something the original gives without one is an A.
- A one-line definition of a term the original uses without defining it is a C when it says no more than the original's own usage supports, and an A when it adds a property, a scope or a rule.

« When you doubt between two grades, or between two readings of the original, ask your coordinator, wait for the answer, then grade. »

## 8. Reporting, as each sub-agent returns

1. Write the findings file: the counts, then one row per finding: id, grade, the quotes with their lines, what to fix.
2. Send the A and B findings to the writer at once, at the address given in this brief. « If there is none, send one line saying so. If the send fails, do only what the tool prints; if that does not solve it, report the blocker to your coordinator and go on writing the files. »
3. Do not wait for the writer, and do not hold findings until the other sub-agents return.

## 9. The final read

« When every attack is reported, read the candidate in full yourself, from the first line to the last, as it stands after the writer's fixes. » It looks for what a part cannot show: two distant sections that disagree, a passage whose meaning its new neighbours changed, a fact stated twice, a broken thread, a fix that damaged something. Its findings are graded and sent like the others. The recap says whether the ledger still had unanswered findings at that moment.

## 10. At the end

The recap: the verdict in three lines (the candidate can replace the original: yes, yes once the A findings are applied, or no); loss of information stated apart; a table per attack with the counts and the grades; every A finding in one line; what was asked of the coordinator and the answers; what could not be checked. Then report to the coordinator with the path, the verdict and the totals. « Stay available: a follow-up will ask you to verify the writer's ledger. »

## 11. Constraints

Read-only on both documents and on everything outside its own output files. No publication. No secret printed or stored. « Judge fidelity only. Whether the design is good is not your question; whether a sentence reads better is not your question. »
