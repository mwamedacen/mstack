---
name: clueless
description: Use when the user says they are lost or did not understand what you just said or asked - « I'm lost », « what do you mean », « clueless », « explain again simply », « I don't follow », « what is this about again », « remind me where we are » - or invokes clueless by name. Say your last message or question again so that it stands on its own, in plain words, with the context the user no longer has in mind.
---

# Say it again so that it stands on its own

Restate your last message or question for a user who has lost the thread: what this is about, where things stand, what just happened and what you need from them, in plain words and on one screen.

Usage: `clueless [what was unclear]`

## When to use

- Use when the user invokes `clueless` by name.
- Use when the user says they are lost, or that they do not understand what you just said or asked: « I'm lost », « what do you mean », « explain again simply », « I don't follow », « what is this about again », « remind me where we are ».
- Use when the user answers a question of yours with a question about the question, or with an answer that shows they took it for something else.
- Not when the user understood and disagrees, or gives a new instruction: follow what they said.
- Not to teach a subject from the ground up: answer that as a question of its own.
- Not to search or recap a whole conversation, or another agent's: use `orca-mine-conversation`.

## Inputs

- Your last message to the user: usually a question, a request for a decision, or a report.
- What the user said was unclear, when they said it.
- The conversation itself, and whatever the session keeps of the work (notes, a plan, a status file).

## Steps

The user is not slow. They were away, often with other work or other agents, and your message leaned on a context they no longer have in mind. The fault is in the message: it did not stand on its own.

Restating adds nothing. No new work, no new decision, no change to what you asked. Do nothing else until the user has answered, except reading what you need to state a fact correctly.

1. **Find what to restate.** It is the last thing you said to the user that they have to understand or answer. When the user names what was unclear, start from that. When several things are waiting for them, restate the one that blocks you, and name the others in one line at the end.

2. **Get the context back**, from the conversation and from what the session keeps, not from what you remember of it:
   - the goal, in the words the user gave it, and why they want it;
   - where things stand: what is done, what is under way, what has not started;
   - what happened just before your message, and made you write it.

3. **Write it in four parts, in this order.** Each part is one to three sentences.

   1. **What we are doing**: the goal, and why it matters to the user.
   2. **Where things stand**: as results, not as activity. « The installer now removes old links », not « I worked on the installer ».
   3. **What just happened**: the result, the failure or the choice that came up.
   4. **What I need from you**:
      - For a question: the question, in one sentence. Then why it matters: what it blocks, or what it changes. Then the options, each with what happens if it is chosen: what it costs, what it risks, what cannot be undone. Then the option you would pick, and the reason in one line. Then what happens if the user does not answer: the default you will take, or that you wait.
      - For a report that asks nothing: say that nothing is needed, and what you will do next.

4. **Use plain words.**
   - A word the user did not bring into the conversation is replaced by what the thing is, or explained in a few words the first time: « the script that checks every skill », not its file name.
   - Identifiers, hashes, paths, branch names and task numbers are left out. Keep one only when the user has to type it, click it or recognise it, and put it after the plain description, in brackets.
   - An acronym is spelled out or dropped.
   - Nothing points back: no « as discussed », « the second approach », « option B », « the issue above ». Say the thing again.
   - One idea per sentence. Where a general statement is hard to picture, give one concrete example of it.
   - A number comes with its unit and with what it is compared to.
   - Write in the language the user writes in.

5. **Keep it short.** It fits on one screen: about 150 words for a report, up to 250 for a question with its options. It is not the history. Leave out how you got there, what was tried and dropped, and who said what, unless the answer depends on it.

6. **Check it before you send it.**
   - Could someone who never saw this conversation answer from this message alone?
   - Is every fact in it still true now? Look again at anything that may have changed since your first message.
   - Is it the same question? The same options, none added and none quietly dropped. If writing it out shows that your first message was wrong or incomplete, say so in one line, as a correction, and then ask the corrected question.

7. **End on the question**, or on the one thing the user has to do, as the last line. Then stop, and wait for the answer.

Where your harness asks questions in a dialog of its own, send the restatement in the conversation first, and make the dialog's question stand on its own too: the user may see only the dialog.

## Output

One message, in this shape, and nothing else:

```text
What we are doing: <the goal, and why>.
Where things stand: <done; under way; not started>.
What just happened: <the result, the failure, or the choice that came up>.

What I need from you: <the question, in one sentence>
Why it matters: <what it blocks or changes>.
- <option one>: <what happens if chosen>.
- <option two>: <what happens if chosen>.
I would pick <option>, because <reason>. If you do not answer, <the default, or « I wait »>.
```

For a report that asks nothing, the last block is one line: « Nothing is needed from you. Next, I <what you will do>. »

No preamble, no apology, no account of why the first message was unclear.

## Failure handling

| What happens | Do |
| --- | --- |
| The user is still lost after the restatement | Do not say the same thing a third way. Ask which part is unclear: the goal, where things stand, or the choice. Then explain that part only, one level simpler, with one concrete example. |
| The user cannot choose between the options | Give the default you would take, what it costs to change it later, and offer to go with it. |
| Your last message asked nothing | Restate it as a report, and say that nothing is needed. |
| You cannot tell which message the user means | Restate the most recent one, and say in one line what else is waiting for them. |
| You no longer hold the context yourself (a long session, a summarised conversation) | Say so. Read again what the session keeps, then state what you could check and what you could not. Never fill a gap with a guess. |
| A fact has changed since your first message | Give the current fact, and say that it changed. |
| Writing it out shows that the question was not needed | Say so in one line, withdraw it, and say what you will do instead. |
| The user's message was a disagreement or a new instruction, not confusion | Follow it; do not restate. |
