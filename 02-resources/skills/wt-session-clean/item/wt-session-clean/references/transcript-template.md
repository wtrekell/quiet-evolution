<!--
Template: the layout of the transcript clean_session.py writes to <root>/.sessions/{{stamp}}-{{name}}/{{name}}.md, and of each subagent file in its agents/ folder. A skill that reuses this format may write the files elsewhere.
{{…}} fields are filled by the script from the session log:
- {{stamp}}: YYMMDD-hhmmss, the local time of the first kept turn.
- {{name}}: the session title in kebab case (from /rename, else the one Claude Code generates, else the first words of the first user turn), or --name.
- {{title}}: --title, else {{name}} in words.
- {{config}}: Claude Code's configuration folder, $CLAUDE_CONFIG_DIR when set, else ~/.claude.
- A kept turn is one written to the transcript, after any --drop.
Blocks between REPEAT and END REPEAT repeat as described. Blocks between IF and END IF appear only when their condition holds.
rules.md lists what each block keeps, drops and links.
This comment block is not written to the output.
-->

# {{title}}

<!-- REPEAT for each kept turn, in order -->

## User — {{YYYY-MM-DD HH:MM TZ}}

{{everything the user typed; slash commands as typed; `! command` for shell commands}}

<!-- IF the user answered a question Claude asked; REPEAT for each question -->

**Q:** {{question Claude asked}}\
**A:** {{the answer chosen}}\
**Notes:** {{notes the user added; this line only when there are notes}}

<!-- END IF -->

## Assistant — {{YYYY-MM-DD HH:MM TZ}}

{{the assistant's words, headings pushed down two levels, with each tool call where it happened:}}

<!-- IF the assistant called a tool; REPEAT for each tool call, in order with its words -->

**Tool use:** {{what it did, e.g. edited `a.md`}} (`{{tool name}}`)

{{its input in fenced blocks: ```bash for a shell command, the file's language for a written file, ```diff for an edit, ```json for the fields left over}}

<!-- IF Claude Code saved the file before the call changed it -->

**File history:** `{{path}}`, version {{n}}, {{HH:MM:SS}}, backed up as `{{config}}/file-history/{{session}}/{{backup}}` {{or: ": new file, nothing to back up"}}

<!-- END IF -->

**Tool result:** {{or **Tool result (error):**}}

{{its output in a fenced block: the file's language for a read, ```json for JSON, ```text otherwise}}

<!-- END IF -->

<!-- IF the assistant started a subagent; REPEAT for each subagent -->

→ **Subagent:** [{{agent description}}](agents/{{agent}}.md)

<!-- END IF -->

<!-- IF a subagent's report came back; REPEAT for each report -->

← **Report from** [{{agent description}}](agents/{{agent}}.md)

<!-- END IF -->

<!-- END REPEAT -->

<!--
Subagent file: agents/{{agent}}.md, beside the transcript
-->

# {{agent description}}

Subagent, depth {{n}}, started by [the main session](../{{name}}.md). `{{agent type}}`, model `{{model}}`.

<!-- REPEAT for each exchange, in order -->

## Main agent — {{YYYY-MM-DD HH:MM TZ}}

{{the prompt it was given, or a later message}}

## Subagent — {{YYYY-MM-DD HH:MM TZ}}

{{what it said, with its tool calls, file history and results as above}}

<!-- END REPEAT -->

## Subagent report — {{YYYY-MM-DD HH:MM TZ}}

{{what it handed back}}
