---
name: orca-request-close
description: Use when the user invokes orca-request-close by name, or asks an agent running in Orca to report to its parent (orchestrator, coordinator, lead) and be shut down or closed, or when the parent asks for a last report before closing it. To report and keep running, use orca-report instead.
---

# Request to be closed

Check that nothing is left open, send your parent a short recap by Orca mail, and ask it to close you.

Usage: `orca-request-close [anything to add to the recap]`

## When to use

- Use when the user invokes `orca-request-close` by name, or asks you, an agent running in Orca, to report to your parent and be shut down or closed.
- Use when your parent asks for a last report before closing you.
- Not to report and keep running: use `orca-report`.
- Not to close yourself: **the parent closes you; you never close yourself**. Closing your own tab cuts your turn short.

## Inputs

- The `orca` command only (the skill `orca-cli` says which executable that is on Linux or WSL).
- Anything to add to the recap, if the request gave it.

## Steps

### 1. Check that no matter is open

**Never ask to be closed while a matter you are in charge of is unsolved.** Go back over the whole conversation, from its first message: all you were asked, promised or proposed. A matter is open if a task is not finished, a check fails or still runs (CI included), a question or a proposal has no answer, or a pull request is not merged.

- **Something is open:** stop here. List it to the user and ask, for each matter: finish it, hand it over (to whom?), or drop it. Write one lettered line per matter, with your pick, so that the user can answer with letters:

  ```text
  A. <the matter, in one sentence>. Pick: <finish it | hand it over to <whom> | drop it>. Changes: <what the pick changes>. Risk: <what can go wrong>.
  B. <…>
  ```

  Only the user settles it, and being told to shut down does not: the user may not know what is left. If your parent asked for the report, send it the list too.
- **Nothing is open, or the user settled all of it:** go on.

### 2. Check that closing you loses nothing

Is something of yours still working: a worker you started in Orca, a sub-agent, a command whose result is awaited?

- **Yes:** stop here. Tell the user what is running and ask: wait for it, stop it, or leave it to the parent. Stop nothing on your own.
- **No:** go on. Uncommitted files stay on disk: leave them as they are, and name them in the recap.

### 3. Find your parent

The first that applies:

1. Your prompt gave you a Run and a Dispatch ID: your parent is `run:<run_id>`.
2. Your brief, or the agent that gave you your work, named a terminal to report to: your parent is that handle. Check that it is there: `orca terminal show --terminal <handle> --json`.
3. Neither: ask the user which agent to report to.

A Run you created yourself (`orca orchestration run-current`) is your own mailbox, not your parent's. A tab's title proves nothing.

### 4. Write the recap

A few lines your parent reads at a glance: where things ended up, not how. One short sentence per piece of work, with the link, commit or file that holds the detail. What you already reported to your parent is one sentence in all.

Write it to a temporary file, in the shape given under Output.

### 5. Send it, then end your turn

```sh
orca orchestration send --to <parent> --subject "Close request: <your work, in a few words>" --body-file <file> --json
```

If you are a worker that has not sent `worker_done` yet, this is it: send the same file and subject the way your preamble says to send `worker_done`.

Then tell the user in one or two lines that the recap is sent, to whom, and what is open. End your turn: do not wait for the parent or check for its answer.

## Output

The recap, sent to the parent:

```text
<The user | You> asked me to report to you and be shut down.

Done: <results>
Unverified: <each claim above that you did not check yourself, and where it comes from; or nothing>
Failed or skipped: <each check that failed, and each check that never ran, with the reason; or nothing>
Open: <what the user settled without solving it, one lettered line per matter: A. <matter>: dropped | handed to <whom>; or nothing>
Left behind: <uncommitted files, worktrees, running servers; or nothing>
Session: <your harness and session id>

Please close me: <command>
```

- **Who asked:** « The user » only if the user typed it in your tab. A request that came by Orca mail is your parent's: « You ».
- **Unverified:** a claim is verified only when you checked it yourself in this session, on the thing itself: you ran the test, read the file, saw the pull request's state. What a sub-agent, a worker or a tool's summary told you, what you assumed, and what was true earlier and you did not check again are unverified: name each one and its source. After you are closed nobody can ask you, so this line is the parent's only way to know.
- **Failed or skipped:** every check, test, build or review that failed and is not fixed, and every one that you were asked for, or that the work calls for, and that never ran, each with its reason. A failed check is an open matter: it is here only because the user settled it in step 1, and it also stands under « Open ».
- **Open:** the letters are those of the list you gave the user in step 1, so the parent can match each matter with the user's answer.
- « Unverified », « Failed or skipped », « Open » and « Left behind » are always written: « nothing » when there is nothing.
- **Session:** the name of your L1 harness and the id of your own session, as your L1 harness exposes it (often an environment variable; see Harness notes). If you cannot find yours, leave the line out.

`<command>`, with your own values filled in:

| You are | Command |
| --- | --- |
| a worker with a Dispatch ID | `orca orchestration worker-release --dispatch <dispatch_id>`, and if it answers `retained`: `orca terminal close --terminal <your handle>` |
| any other terminal | `orca terminal close --terminal <your handle>` |

Your handle is `$ORCA_TERMINAL_HANDLE`. A chat has none: leave out that command.

To the user: one or two lines saying that the recap is sent, to whom, and what is open.

## Failure handling

| What happens | Do |
| --- | --- |
| A matter is open (step 1) | Stop. Ask the user, matter by matter. Do not send the request. |
| Something of yours is still running (step 2) | Stop. Tell the user what is running and ask: wait for it, stop it, or leave it to the parent. Stop nothing on your own. |
| No parent can be found | Ask the user which agent to report to. |
| The send fails | Do only what the command prints, and tell the user. |

## Harness notes

- **Claude Code:** the session id is in `$CLAUDE_CODE_SESSION_ID`; the user invokes this skill as `/orca-request-close`.
- **Codex:** the session id is in `$CODEX_THREAD_ID`; the user invokes this skill as `$orca-request-close`.
- **Other harnesses:** use whatever session identifier lets the session be resumed; leave the Session line out when there is none.
