---
session: "{{session id}}"
project: "{{working directory}}"
branch: "{{git branch}}"
started: "{{YYYY-MM-DD HH:MM TZ}}"
ended: "{{YYYY-MM-DD HH:MM TZ}}"
turns: "{{kept turns}} ({{user turns}} user)"
transcript: "{{path to the session's transcript}}"
log: "{{path to the session's log}}"
---

<!--
Template: a report on the work done in one session, written beside or apart from its transcript (transcript-template.md). clean_session.py does not write it; a skill that reuses the session parsing renders it.
{{…}} fields are filled by that skill's script from the session log. {{stamp}}, {{name}}, {{title}} and kept turns are defined in transcript-template.md; {{user turns}} counts the user turns among the kept turns.
The transcript and log paths are relative to the root of the repository the report is written in.
Sections holding a "Claude:" comment are written by Claude after reading the transcript.
This comment is not written to the output.
-->

# {{title}}

## Goal

<!-- Claude: what the user set out to do, in their words, one to three sentences. -->

## Outcome

<!-- Claude: what was done and what state it was left in. Lead with the result. -->

## Decisions

<!-- Claude: each decision made in the session, by whom, and why. One bullet each. -->

## Open items

<!-- Claude: what was left unfinished or unverified, one bullet each. "None" when nothing is open. -->

## Files changed

{{one bullet per path, relative to the project, with how it changed: written, edited ×n, moved to, copied to, trashed, linked, created (mkdir), written by redirect}}

## Commands run

{{one bullet per Bash command description, or its first line when there is no description, with a count when repeated}}

## Commits

{{one bullet per git commit: subject line}}

## Skills used

{{one bullet per skill or slash command invoked}}

## Subagents

{{one bullet per subagent: description, type, model, and a relative link from the report to its transcript file}}

## Questions and answers

{{one bullet per question Claude asked: question → answer chosen}}
