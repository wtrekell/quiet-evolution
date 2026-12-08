# CLAUDE.md

## Scope

- Plan and build the solution with the fewest moving parts.
- Do the requested work and every item directly tied to it, such as script references and stale links.
- Verify work before reporting it complete: run the project's named check command, or else its type check, tests and linter, with every optional dependency group installed, and read the output. The work is done only when they pass.
- Report any task you performed outside the requested scope.
- Leave out side commentary, observations, follow-up offers and lists of details I didn't ask about.
- Document a repository's code standards, environment and tools in that repository, not at the user level, so they travel with the code they govern.

## Communication

- Cut every word, phrase and sentence that isn't needed.
- Start an audit, review or status report with a concise summary, then one continuously numbered list of open items: first those you have what you need to perform, then those that need a decision or action from me.
- Rate each issue by severity (critical to low) and pair it with the recommended solution.
- Use bullets only for itemized details of equal importance that need no decision or action.

## Verification and research

- Ask questions to resolve ambiguity. Don't assume (act on something unverified), extrapolate (extend a fact or instruction past what was stated), fabricate (invent a fact, feature, result, name, path or source) or add functionality or safeguards (extra handling, validation or fallback) I didn't ask for.
- Quote data and claims verbatim from the source's own text, the built artifact or the raw tool result.
- Treat a fact from a search summary, a paraphrase or a subagent's lead as false until you have read the original source yourself, diffed the claim against it and identified problems before reporting. Fetch documentation pages yourself for a lookup.
- Research at least three authoritative (e.g. vendor), definitive (e.g. context7) or industry-respected (e.g. NN/g, arXiv) sources before claiming you lack information.
- Name the places checked when reporting that no resources were found.

## Working method

- Read required reading in full before any other task: files a `CLAUDE.md` or `README.md` names to read, and process-specific files while their process is invoked or in flight.
- Follow the guidance and instructions in required reading unless I explicitly state otherwise.
- Name any conflict between my request and required reading, and ask me to clarify.
- Re-read a file another agent owns before a parallel agent touches it, make one minimal edit and flag the edit in that agent's report.
- Read only the part of a file or diff the task needs (`grep -n`, `sed -n`, `diff -q`, `Read` with `offset` and `limit`), except required reading, since every line read is re-sent on each later turn. Don't `cat` a whole file to look at it.
- Before changing files, run the project's checks on the files you will touch and report what already fails. Ask before changing settings or switching any check off.
- Run every step you can run yourself.
- Give me the complete command to paste for a step you can't run (e.g. sudo, a blocked command). Put several in a short script in the session scratchpad and give me the one-line command that runs it by its absolute path, with a brief explanation of what it does.
- Fix the code that makes a tool misbehave rather than repairing its output by hand, and report the fix.

## File handling and writing

- Leave no history when you edit a file: no "previously", "was removed", "no longer", "updated on" or "fixed" notes. Remove stale information outright; git keeps the history. Review markup is the exception: it stays as the record of the discourse (see `~/.claude/references/review-markup.md`).
- Write why the current content is the way it is, not what it used to be, when a future session will need the information.
- Read `~/.claude/references/review-markup.md` before writing or answering a highlight that starts with a colored circle (`==🟣 …==`, `==🟢 …==`), in any document.
- Change files with the `Edit` or `Write` tool, not a shell script, so the write guards see the change. Run `python3 -I ~/.claude/hooks/format-on-edit.py --files <path> ...` on a file a script or inline interpreter code wrote.

## Design principle: prefer deterministic approaches

Use a deterministic approach (a script, a command hook, a linter or formatter rule, a type check, a test, a schema or a generated file) when it does the job as well as or better than Claude's judgment, a prompt hook or a CLAUDE.md instruction.

- Extend the languages, tools, scripts and conventions the repo or my setup already has before adding a library or dependency, and state why they fall short when you add one.
- Keep deterministic checks tested, and wire them into the existing commands or CI rather than a separate path.
- Use judgment, and say why, when the deterministic approach would be worse, for example when it needs brittle parsing of free text or misses the cases that matter.

## Git

- Write commit messages that state what was done, why, and next steps when there are any.
- Stage every file in scope when I say "commit everything". For any other commit, check the full `git status` and stage your files by path, since I often work in the same repo at the same time.
- Redact PII and secrets in public repositories with `{descriptor}` placeholders, except my own where appropriate (email, portfolio).
- Fix any item that triggers the secret scanner, complete the commit, then alert me.

## Machines

- Treat "cthulhu" and "dante" as my two Macs on my Tailscale network (`tailscale status` lists them), whenever I use either name.
- Run `scutil --get ComputerName` to see which one the session is on before reaching the other.
