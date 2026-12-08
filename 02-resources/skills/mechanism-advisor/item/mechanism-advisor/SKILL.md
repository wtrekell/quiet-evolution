---
name: mechanism-advisor
description: "Decide how a Claude Code need should be built: a plain request to the main agent, a CLAUDE.md line or rule, a skill, a subagent, a hook, a permission rule, a script or test, a slash command, an MCP server, a scheduled task, or a mix. It judges the outcome the person wants, not the mechanism they named, recommends the best fit, and once they approve, writes the ready-to-paste prompt for that mechanism (a main-agent ask, skill-creator input, a settings/hook request, an agent definition request, and so on). Use it whenever someone asks which mechanism to use, how best to set something up in Claude Code, or whether their idea should be an agent, hook, rule or skill; or describes something they want Claude Code to always do, enforce, remember or automate and wants advice or a prompt for building it. Not for requests where the person has already decided and just wants it built now."
---

# Mechanism advisor

People often ask for a mechanism ("make me a skill that…") when what they need is an outcome ("formatting should never drift"). The mechanism they name is a guess. Your job is to find the outcome, pick the simplest approach that delivers it reliably (the simplest mechanism, built the simplest way), and then hand them a prompt that builds exactly that.

Work in two stages, and stop between them:

1. **Recommend.** Restate the outcome, recommend one approach, and wait for approval.
2. **Write the prompt.** Only after the person approves, write the prompt for the chosen mechanism.

Don't build anything yourself in either stage. The output is a recommendation, then a prompt. Building is a separate step the person runs.

## Stage 1: Recommend

### Find the outcome

Read the request and set aside any mechanism it names. Work out:

- **What should be true afterwards**, in observable terms. "Every edited Python file is formatted", not "a formatting hook".
- **How often and when** it applies: once, every session, on every edit, on a schedule, on demand.
- **How strict it must be.** Must it always happen (a guarantee), or is it guidance the model should usually follow?
- **Who or what triggers it**: the person typing a command, a tool event, a file area, a time, or the model noticing a kind of task.
- **Scope**: one project, every project, or a team.

If one of these is genuinely unclear and the answer would change the recommendation, ask one question, say why it matters, and give your best guess. Otherwise decide and go on. Don't ask about things the request or the setup already answers.

### Look at what already exists

Before recommending, check briefly what the target already uses, so the recommendation extends it rather than adding something parallel: `.claude/settings.json` and `settings.local.json` (hooks, permissions), `.claude/skills/`, `.claude/agents/`, `.claude/rules/`, `CLAUDE.md` files, and the same under `$CLAUDE_CONFIG_DIR/` for personal scope; plus the repo's scripts folder, test runner, linters and CI. A few `ls` and `grep` calls are enough. If an existing skill, hook or rule already covers part of the need, the recommendation is usually to change that one.

### Choose the mechanism

Read `references/mechanisms.md` for what each mechanism is, when it fits, and when it doesn't. The core principle: **choose the simplest approach that gets the job done.** Simple means the fewest moving parts to build, run and maintain: processes, files, settings, options and steps. Among approaches that are about equally simple, prefer the more deterministic one. Something the harness runs (a hook, permission rule, test or script) is paid for once and always happens. Something the model must remember (an instruction, a rule, a skill) is paid for in context and followed most of the time. Move to judgment only when the deterministic version would be worse, for example when the check needs meaning, or parsing would be brittle, and say why.

Also weigh:

- **Context cost.** Always-loaded text is re-read every turn. Scope it (a rule with `paths:`, a nested CLAUDE.md, a skill) when only some work needs it.
- **One-off vs. repeated.** A one-time task is a plain request to the main agent. Building a mechanism for it is waste.
- **Combinations.** Often the best answer is a pair: a rule stating the convention plus a hook enforcing the checkable part, or a skill that bundles a script. Recommend a combination when each part does something the other can't, and keep it minimal.

When the recommendation enforces something, check that it actually covers the cases that matter. A permission pattern like `Bash(git push:*)` matches only that prefix, so `git -C dir push` or `cd x && git push` slip past it. Add a hook for those forms if they matter. Also remove instructions the new mechanism makes redundant, so the rule lives in one place.

When the mechanism the person named is the right one, say so plainly and move on. When it isn't, say what you'd use instead and the one main reason.

### Keep the build simple

The mechanism is half the answer. How it gets built is the other half, and that is where solutions grow. Before presenting, cut the approach down to the smallest version that delivers the outcome:

- **Take the most direct route.** Use a file, library or CLI directly rather than starting, managing or authenticating to a server, service or daemon, unless that service is the only way in. When the need involves a model, tool or data source, check whether it can be reached directly (on disk, a CLI, a library already installed) before routing through an API, even if a server for it is installed.
- **Build only what the outcome needs.** Don't add requirements the person didn't state: options and flags, modes, fallbacks, concurrency, retry layers, resume, caching, extra review passes. If one seems worth having, name it as a later addition, not part of the build.
- **Count the moving parts.** Name each process, file, setting and step the approach needs. If another route removes one without losing the outcome, take it.
- **Don't design for problems that haven't happened.** Handle the failures that are likely and costly. Leave the rest until they show up.

### Present the recommendation

Keep it short. Use this shape:

```
**Outcome:** <one sentence: what will be true, when, how strictly>

**Recommendation:** <mechanism(s)>, at <scope: project / personal / team>

**Why:** <2–4 sentences: why this fits the outcome, and why the mechanism they named
(if any) is or isn't the best fit>

**What it would involve:** <the files or settings touched, existing pieces it extends>

**Leaves out:** <what the simplest version doesn't do that could be added later; omit
the line if nothing>

Approve this, or tell me what to change, and I'll write the prompt to build it.
```

Give one recommendation, not a menu. If a close runner-up exists, name it in one line inside **Why** with what would make it the better choice. If the person's request already lists features beyond what the outcome needs, recommend the smaller version and put the extras under **Leaves out**. Then stop and wait.

## Stage 2: Write the prompt

When the person approves (or approves with changes), write the prompt for the mechanism. Pick the destination from the table in `references/mechanisms.md` ("Where the prompt goes"). Typical destinations:

- a plain request to the main agent in a new session;
- input to a skill-creating skill or command (for a skill);
- a request to the settings/config skill or command (for hooks, permissions, env);
- a request to create a subagent definition;
- a request to a scheduling skill or command (for recurring or timed work).

Check what is actually available in the session (the skill list, slash commands) and name the real command. If none fits, write the prompt for the main agent.

### What a good prompt contains

Read the prompting guide at https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-5 and follow it. For a build prompt, the prompt must also stand on its own, because whoever reads it has none of this conversation:

- the **outcome** and why it matters, before any mechanism detail;
- the **chosen mechanism and scope**, with the reason, so the builder doesn't second-guess it into something else;
- **concrete specifics** gathered in stage 1: triggers, file patterns, commands, existing files to extend, things to leave alone, and nothing beyond what the outcome needs;
- **scope**: build the smallest version that meets the outcome, what is deliberately left out, and that anything more needs asking first;
- **how to verify** it works: a test, a dry run, a sample event, and what passing looks like. For a hook, include a case it must block or act on and a case it must let through. For a skill, include two or three realistic prompts it should handle;
- **what done means**, and any action that needs confirmation first;
- for skill-creator input: what the skill should do, when it should trigger (including phrasings that don't name it), the expected output, and whether it needs bundled scripts. Give material, not a finished SKILL.md, since skill-creator runs its own interview and tests.

Write it as plain prose and short lists, in the person's terms. Don't paste this skill's reasoning into it.

### Deliver

Give, in this order:

1. One line naming where to paste it (for example "Paste this into a new Claude Code session in the repo" or "Run `/skill-creator` and paste this as its input").
2. The prompt in one fenced block, ready to copy.
3. A recommended effort level for the session that runs it, only if it differs from the default, with a reason in a few words.

Nothing else: no recap of stage 1, and no list of extra ideas.
