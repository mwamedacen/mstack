---
name: orca-report
description: Use when the user invokes orca-report by name, or asks an agent running in Orca to report, give a status or send an update to its parent (orchestrator, coordinator, lead) while it keeps running, or when the parent asks for a status, or when a brief says to report at a milestone. To report and be closed, use orca-request-close instead.
---

# Report to the parent

Send your parent a short status by Orca mail, then carry on with your work.

Usage: `orca-report [what to report on, or anything to add]`

## When to use

- Use when the user invokes `orca-report` by name, or asks you, an agent running in Orca, to report, give a status or send an update to your parent while you keep running.
- Use when your parent asks for a status, or when your brief says to report at a milestone.
- Not to be closed: nothing here closes you, ends your work or releases a dispatch. To report and be closed, use `orca-request-close`.

## Inputs

- The `orca` command only (the skill `orca-cli` says which executable that is on Linux or WSL).
- What to report on, or anything to add, if the request gave it.

## Steps

### 1. Find your parent

The first that applies:

1. Your prompt gave you a Run and a Dispatch ID: your parent is `run:<run_id>`.
2. Your brief, or the agent that gave you your work, named a terminal to report to: your parent is that handle. Check that it is there: `orca terminal show --terminal <handle> --json`.
3. Neither: ask the user which agent to report to.

A Run you created yourself (`orca orchestration run-current`) is your own mailbox, not your parent's. A tab's title proves nothing.

### 2. Write the report

Go back over the conversation, from its first message, for all you were asked, promised or proposed. The report says where things stand, not how you got there: a few lines your parent reads at a glance, one short sentence per piece of work, with the link, commit or file that holds the detail. What you already reported is one sentence in all, or left out.

Write it to a temporary file, in the shape given under Output.

### 3. Send it, then carry on

```sh
orca orchestration send --to <parent> --subject "Report: <your work, in a few words>" --body-file <file> --json
```

- **A worker with a Dispatch ID:** send it as above. Never send `worker_done` for a report: that ends your dispatch.

Tell the user in one line that the report is sent and to whom. Then go back to your work where you left it. Do not wait for the parent's answer unless the report asks it for a decision you cannot work without; then say so to the user and end your turn.

## Output

The report, sent to the parent:

```text
<The user | You> asked me for a report. <or: Report at <milestone>.>

Done: <results since the start, or since the last report>
In progress: <what runs or is being worked on, and what is next>
Unverified: <each claim above that you did not check yourself, and where it comes from; or nothing>
Failed or skipped: <each check that failed, and each check that never ran, with the reason; or nothing>
Needs a decision: <nothing, or one lettered line per decision>
A. <the question, in one sentence>. Pick: <your choice>. Changes: <what it changes>. Risk: <what can go wrong>. From: <the user | you>
B. <…>
Blocked: <what stops you and what would unblock it; or nothing>
Session: <your harness and session id>
```

- **Who asked:** « The user » only if the user typed it in your tab. A request that came by Orca mail is your parent's: « You ». A milestone your brief set: « Report at … ».
- **Session:** the name of your L1 harness and the id of your own session, as your L1 harness exposes it (often an environment variable; see Harness notes). If you cannot find yours, leave the line out.
- **Unverified:** a claim is verified only when you checked it yourself in this session, on the thing itself: you ran the test, read the file, saw the pull request's state. What a sub-agent, a worker or a tool's summary told you, what you assumed, and what was true earlier and you did not check again are unverified: name each one and its source (« tests pass, per the worker's report »). Do not move a claim to « Done » to make the report look finished.
- **Failed or skipped:** every check, test, build or review that failed and is not fixed, and every one that you were asked for, or that the work calls for, and that never ran, each with its reason (« lint not run: no config in the repo »). A check that still runs goes under « In progress ».
- **Needs a decision:** one line per decision, lettered from A in each report, so that the parent can answer with a letter (« A: yes. B: the second option. »). Each line has the question, your pick, what the pick changes and its risk, and who decides. Always give a pick: a question without one hands the whole work back. A decision still waiting from an earlier report is written again in full, with its new letter.
- Leave out an empty line rather than writing « nothing » in every one, except « Unverified », « Failed or skipped » and « Needs a decision », which the parent always reads: write « nothing » there.
- Never put a token, password or secret in the report.

To the user: one line saying that the report is sent, and to whom.

## Failure handling

| What happens | Do |
| --- | --- |
| The send fails | Do only what the command prints, and tell the user. |
| No parent can be found | Ask the user which agent to report to. Do not guess from a tab's title. |
| The terminal your brief named is not there | Tell the user, and ask which agent to report to. |
| The report asks for a decision you cannot work without | Say so to the user and end your turn; otherwise never wait for the parent's answer. |

## Harness notes

- **Claude Code:** the session id is in `$CLAUDE_CODE_SESSION_ID`; the user invokes this skill as `/orca-report`.
- **Codex:** the session id is in `$CODEX_THREAD_ID`; the user invokes this skill as `$orca-report`.
- **Other harnesses:** use whatever session identifier lets the session be resumed; leave the Session line out when there is none.
