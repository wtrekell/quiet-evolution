# Implementation patterns

The cost patterns (`patterns.md`) ask how much the work cost. These ask whether the work was built on the right mechanism. A session that relies on the model to remember a rule, redo a calculation or pick the right tool pays for that judgment every time, and is wrong some of the time. A mechanism the harness runs is paid for once and is never forgotten.

## Choosing a mechanism

The enforcement ladder, its order and the limits of each rung are in `mechanisms.md`, section "Ladder". Rung 1 is the most deterministic, and moving up the ladder means moving toward it.

Before recommending a mechanism, look at what the target already uses (its settings, `.claude/hooks/`, scripts folder, test runner, CI, languages) and extend that. Name the existing file the change goes into. A new tool or library needs a reason.

## 8. An instruction doing a rule's job

**What it looks like.** A written instruction ("never commit without asking", "always run the formatter", "don't touch `user/`") that the session broke, nearly broke, or had to be reminded of. Or an instruction that a hook already enforces, so the prose is paid for every turn with no benefit.

**Signals.**

- The person's messages marked as corrections. Group them by the rule they point to. One correction can be noise. The same correction twice, or in two sessions, is a pattern.
- Interruptions, with the tool call they cut off.
- Hook `deny`/`block` counts. A hook that blocks the same action several times in a session means the instructions never told the agent the rule up front, or the hook's message doesn't say what to do instead.
- Instructions in force: a CLAUDE.md line restating what a hook enforces.

**Fix.** Move the rule up the ladder: a permission rule when no judgment is involved, a hook when it needs logic, a test when it is a property of the files. Keep a one-line instruction only if the agent needs to plan around the rule, and make the hook's block message say what to do instead. Remove prose that a hook makes redundant.

**Worse when** the rule needs context the hook can't see, such as intent ("don't refactor what wasn't asked for"). Keep that as an instruction, and sharpen its wording from the correction's own words.

## 9. Judgment doing a script's job

**What it looks like.** The agent writes an inline Python or shell program to parse, count or check something; or runs the same chain of commands by hand each time; or reads files to verify a count, a format, a link or a citation that a script could check.

**Signals.**

- Inline scripts, especially the same fingerprint in more than one transcript.
- Repeated command shapes, especially across transcripts.
- One turn per unit (cost pattern 1) on a mechanical check.
- Failed commands that repeat with small changes: the agent is debugging an ad hoc procedure that should exist once, tested.

**Fix.** Bundle the script in the skill's `scripts/` or the repo's tools folder, with a test. Have the instruction call it and act only on what it reports. For a check that must always run, wire it into a hook or the test suite instead of an instruction.

**Worse when** each case needs reading for meaning, or the parsing would be brittle (free text with no stable format). Keep the judgment, and give it a script that narrows the input first.

## 10. The wrong tool or agent for the step

**What it looks like.**

- A subagent dispatched for a lookup the main conversation could do in one or two calls; or several subagents covering the same ground.
- No subagent where one would keep a large exploration out of the main context.
- A subagent that inherits the session's largest model for mechanical work.
- A subagent return far larger than the caller needed.
- Deferred tools loaded one ToolSearch at a time, when one call could load them all.
- Shell `sleep` loops polling for something the harness would report when done.
- Identical calls repeated: the agent lost track of what it already had.
- Shell used to read or search files when the project's setup expects the dedicated tools (or the reverse, where the user prefers shell). Judge this against the user's stated preference, not a default.

**Signals.** The "Tool and agent choice" section, read against the dispatch prompts and the cost script's scorecard.

**Fix.** Name the right tool or agent type in the instruction that dispatched the wrong one, with the reason. Set `model:` on agent definitions. Tell the dispatch prompt what to return and how short. Replace polling with a background run or a monitor.

**Worse when** the "wrong" choice bought something: a subagent that looked expensive but kept 100K of exploration out of a long main conversation is the right choice.

## 11. An instruction in the wrong place

**What it looks like.** A long section of an always-loaded CLAUDE.md that only one task or one folder needs. A procedure written into CLAUDE.md instead of a skill. The same rule in two files, possibly worded differently. Instructions that conflict.

**Signals.** "Instructions in force": size × turns re-sent for each file, and which sessions actually used the area the section covers. A nested CLAUDE.md that loaded late in the session (from turn N) shows the scoped mechanism working.

**Fix.** Move the section up the ladder to where it loads only when needed: a nested CLAUDE.md, a rule with `paths:`, a skill, or a reference file a skill points to. Merge duplicates into one place. Resolve conflicts by asking the user which wins.

**Worse when** the section is short and most sessions need it. A move saves little and adds a file to keep in step.

## 12. Automation that adds friction

**What it looks like.** A hook that errors, runs slowly on every call, or blocks things it shouldn't. Permission prompts on commands that are always approved. A Stop hook that forces continuation repeatedly.

**Signals.** Hook `errors` and non-zero exits; probable permission prompts and denials in the cost script; hook blocks the person then overrode.

**Fix.** Repair the hook (and add a test for the case that broke it). Add the always-approved commands to the permission allowlist. Narrow a hook's matcher so it runs only where it matters.

**Worse when** the prompt is the point: a command that should stay a human decision.

## 13. Knowledge rediscovered every session

**What it looks like.** Each session spends its opening turns finding the same things: where the logs live, which script to run, how the repo is laid out, the same `ls` and `grep` to orient.

**Signals.** The same command shapes and file targets at the start of several transcripts (`transcript_cost.py --overlap`, and the cross-transcript shapes here).

**Fix.** Write the answer once where it loads when needed: a line in the project CLAUDE.md, a README, a skill's reference file, or a script that prints it.

**Worse when** the fact changes often. Then a script that looks it up beats a written answer that goes stale.

---

## When the deterministic fix is worse

Say so, and keep the judgment, when:

- the check needs meaning, not form (does this quote support this claim?);
- the input has no stable format, so a parser would be brittle;
- the case happens once and won't recur;
- the mechanism costs more to maintain than the judgment costs to run.

A recommendation to move something up the ladder must name the evidence (a measured count from the transcript, or a quoted instruction) and the existing file or mechanism it extends.
