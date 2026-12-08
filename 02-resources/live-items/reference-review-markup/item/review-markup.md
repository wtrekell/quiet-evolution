# Review markup

The owner marks passages for review, and agents answer them, with Obsidian highlights that start with a colored circle. This file is the single definition of the markup for every repository and vault. Templates and other documents link here instead of restating it.

```markdown
==🟣 Text of the marked passage.==
```

## Colors

| Color | Marker | Meaning |
| --- | --- | --- |
| Purple | `==🟣 …==` | The owner's input, which is both protected and how the owner comments on documentation. It holds a comment, a question, a requested change, a decision, or content the owner added or changed. It is kept to inform portfolio case studies and further audits and reviews. Do not alter it unless the owner explicitly instructs it. An instruction to alter the file that holds the passage is not an instruction to alter the passage. |
| Green | `==🟢 …==` | An agent's answer to a purple passage or to a user note. It is protected like purple, for the same reasons: together they document the discourse. |
| Red | `==🔴 …==` | Critical severity, or three overlapping review issues. See [[#Red, orange and yellow]]. |
| Orange | `==🟠 …==` | High severity, or two overlapping review issues. See [[#Red, orange and yellow]]. |
| Yellow | `==🟡 …==` | Medium severity, or one review issue. See [[#Red, orange and yellow]]. |
| Blue | `==🔵 …==` | To be defined. |

## Red, orange and yellow

These colors are the agent's indicators to the owner; the owner does not use them. A file uses them in one of two ways.

When documenting severity:

| Severity | Markup                      |
| -------- | --------------------------- |
| Critical | `==🔴 …==`                  |
| High     | `==🟠 …==`                  |
| Medium   | `==🟡 …==`                  |
| Low      | `**…**`, bold with no color |

When auditing or reviewing a file for the owner, the agent marks each issue on the passage it affects, and the color counts the separate issues that overlap there:

| Issues on the passage | Markup     |
| --------------------- | ---------- |
| One                   | `==🟡 …==` |
| Two                   | `==🟠 …==` |
| Three                 | `==🔴 …==` |

The response that reports the audit or review complete includes a concise numbered list of the marked issues. Each item gives the issue's line number in the file and states the issue in no more than 10 words.

## Protection

Every colored highlight is protected, because together the highlights document the discourse between the owner and agents, and the owner may need any of them later. An agent never removes or alters one; the owner does. The one change an agent may make is escalation: a 🟡 mark becoming 🟠 or 🔴, or a 🟠 mark becoming 🔴, with the rest of the mark unchanged, when another issue overlaps the passage. When the issue a review mark flags is fixed, the mark stays and the agent adds a green answer saying what was done. Low severity is plain bold, so it carries no protection.

The `feedback-guard.py` hook enforces this for the `Write`, `Edit`, `MultiEdit` and `NotebookEdit` tools.

## Finding the owner's passages

List every highlight and its line with `grep -n '==' <file>`, which also catches the owner's plain `==…==` selections. Read about 20 lines around each passage with `Read` and `offset` and `limit`, and after editing re-read only the edited range. A long document read whole for each round of comments is re-sent on every later turn.

## Green answers

An answer has the form `==🟢 YYMMDD-HHmmss: what was done, [[link to the work]]==`. The timestamp tells the owner which session answered and in what order.

- In a file that is not a user note, the answer goes on the line after the purple passage, separated by a blank line.
- In a table cell, the purple passage and its answers are joined with `<br><br>`, purple first, then each answer in time order.
- In a user note, the answer goes after the owner's text, at the end of the file, and quotes the first words of the passage it answers. The owner's text stays verbatim.
- A later answer to the same passage is added after the earlier one, with its own timestamp.

## Documents that need the owner's review

This list grows as the owner adds to it.

| Document | Where the owner's passages go |
| --- | --- |
| Proposals (`type: proposal`, from the proposal template) | Unattached notes in `Owner comments`; responses to a decision in the `Response` cell of `Decisions` |
| User notes, such as the `user-notes/` folder in tycho | Anywhere in the note; answers go at the end of the file |
| Files that other documents use, such as Evolve notes | On the passage itself; it is protected from change |

## Open questions

- The meaning of blue.
- Whether `status: proposed` in frontmatter should be the deterministic test for "needs the owner's review".
