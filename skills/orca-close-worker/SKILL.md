---
name: orca-close-worker
description: Use when the user invokes orca-close-worker by name, or asks a session that leads other agents in Orca (orchestrator, coordinator, lead) to shut down, close or retire one of them, or when one of its workers sends a close request.
---

# Close a worker

As a lead, close one of your workers in Orca once the user has said so, its recap is in, nothing is open and nothing is running.

Usage: `orca-close-worker <worker>`

## When to use

- Use when the user invokes `orca-close-worker` by name, or asks you, a session that leads other agents in Orca, to shut down, close or retire one of them.
- Use when one of your workers sends a close request (subject « Close request: … », or « Shutdown request: … » from a worker that runs the skill under its earlier name).
- Not to write the worker's recap: **the user decides that it closes, and its own skill, `orca-request-close`, writes the recap**. Do not question the worker or read its files to write one yourself.
- Not for an agent that asks to be closed: that agent uses `orca-request-close`.

## Inputs

- The `orca` command only (the skill `orca-cli` says which executable that is on Linux or WSL). The worker may run in another L1 harness than yours.
- The worker. Its row in `orca worktree ps --json` gives its state and its `orcaSessionId`: the one of `agents[]` whose `paneKey` is `<tabId>:<leafId>` from `orca terminal show --terminal <handle> --json` (`address` can be empty).

## Steps

### 1. Have the user's word

- **The user asked you:** go on.
- **The worker says the user asked:** check it, recaps get this wrong. In `orca agent read orca_session_id:<orcaSessionId> --limit 100 --json`, find the user asking for it. Your own brief and the lines « You have 1 orchestration message » also show as `user`: they are agents' words.
- **Anything else:** ask the user, and stop here until the answer.

### 2. Have its recap

You have it if the worker sent a close request (subject « Close request: … », or « Shutdown request: … » from a worker that runs the skill under its earlier name) or `worker_done`. If not, ask for it:

```sh
orca orchestration send --to <dispatch:id, or its handle> --type dispatch --subject "Last report before I close you" --body "The user asked me to close you. Please run the skill orca-request-close (<absolute path of its SKILL.md>) and report to me: <your run:id or handle>." --json
```

`<absolute path of its SKILL.md>` is the `SKILL.md` in the folder of the `orca-request-close` skill, beside this skill's folder (`../orca-request-close/SKILL.md`, resolved to an absolute path): the worker may run in an L1 harness that has not loaded the skill, and can then read the file.

End your turn: Orca wakes you when the recap comes.

### 3. Check that no matter is open

**Never close a worker while a matter it is in charge of is unsolved.** Compare its recap with all you gave it. A matter is open if it stands under Open, or if you gave it to the worker and the recap does not say it is solved.

- **Something is open:** do not close. List it to the user and ask, for each matter: the worker finishes it, someone takes it (who?), or it is dropped. Being told to close the worker does not settle it: the user may not know what is left. Meanwhile, keep a dispatched worker from closing by itself after `worker_done`: `orca orchestration worker-keep-open --dispatch <dispatch_id>`.
- **Nothing is open, or the user settled all of it** (here, or in its tab: check as in 1)**:** go on. What someone takes is handed over before you close.

### 4. Check that nothing is running

The recap arrives just before the worker's turn ends: first run `orca terminal wait --terminal <handle> --for tui-idle --timeout-ms 60000`.

It is at rest if its row says `state: done`, no row has its `paneKey` as `parentPaneKey`, its screen (`orca terminal read --terminal <handle> --screen`) shows no background shell or sub-agent still running (each L1 harness words this differently; see Harness notes), and its recap names none.

### 5. Save what closing loses

- **Scratch files the recap points to** (under `/tmp` or another temporary folder): copy them where your mission keeps its work. Never copy a token or a secret.
- **Its session id**, to resume it: the recap's Session line. Without one, `orca search "<a sentence of its brief>" --sort newest --limit 3 --json` gives `sessionId` and `resumeCommand`. Check the title and folder, then note it where you keep track of your workers.

### 6. Close it

| The worker is | Command |
| --- | --- |
| dispatched (a Dispatch ID) | `orca orchestration worker-release --dispatch <dispatch_id>`, and if it answers `retained`: `orca terminal close --terminal <handle>` |
| any other terminal | `orca terminal close --terminal <handle>` |
| any other chat | none: ask the user to close its tab |

It is gone when `orca terminal show --terminal <handle> --json` says `connected: false`; a closed terminal still answers.

Then its worktrees. Remove one only if its branch is merged, `git status --porcelain` is empty there and no other agent works in it: `orca worktree rm --worktree path:<path> --json`, or `git worktree remove <path>` if Orca answers `selector_not_found`; never `--force`. Leave and list the others.

### 7. Tell the user

As under Output.

## Output

To the user, at most five lines, from the recap: what the worker finished, what is open, what is left and where (saved files, worktrees), and its session id. Leave out the checks that passed.

## Failure handling

| What happens | Do |
| --- | --- |
| You do not have the user's word (step 1) | Ask the user, and stop until the answer. |
| The worker stops without sending its recap (it wants the user's own go, or sits on a prompt) | Tell the user to answer in its tab, or to invoke `orca-request-close` there the way that L1 harness invokes skills (see Harness notes). Never type in its terminal. |
| A matter is open (step 3) | Do not close. Ask the user, matter by matter; keep a dispatched worker open with `worker-keep-open`. |
| Something is still running (step 4) | Tell the user what is running, and ask: wait, or close anyway. Closing kills it. |
| You cannot tell from its screen whether something runs | Ask the user before closing. |
| A worktree is not merged, not clean, or used by another agent | Leave it and list it. Never `--force`. |

## Harness notes

These describe the worker's harness, which may differ from yours.

- **Claude Code:** the user invokes the worker's skill as `/orca-request-close`; a running background shell shows on screen as « 1 shell ».
- **Codex:** the user invokes it as `$orca-request-close`; a running background shell shows as « 1 background terminal running ».
- **Other harnesses:** read the worker's screen for any sign of a running command or helper agent; when you cannot tell, ask the user before closing.
