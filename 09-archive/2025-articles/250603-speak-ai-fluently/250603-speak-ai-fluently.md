---
created: 2025-06-03
updated: 2025-06-03
pillar: design-engineering
topic:
  - prompting
  - workflows
tags:
  - article
  - guide
status: published
---

# Speak AI Fluently

UX Designers Guide to Markup Languages, by ChatGPT-4o

![Side-by-side comparison of a complex web interface diagram on the left and a white-and-gold cartoon robot on the right with an arrow between them.](./250603-speak-ai-fluently.png) _Created with Midjourney v7 using the first paragraph of this article_

## New UX Challenge—Talking to AI

You’ve built clean interfaces, streamlined flows, and crafted microcopy that sings. But now you’re facing something new: AI prompts. And suddenly, the medium _is_ the message. Write it poorly and your assistant stumbles; structure it well, and it becomes magic. The difference? Markup.

## Why Markup Languages Matter in AI Conversations

In traditional UX, you shape interface experiences. But with AI-driven tools like ChatGPT, Claude, and Gemini, the prompt _is_ the interface. Markup languages help clarify intent, define structure, and reduce ambiguity. They also allow you to influence how large language models interpret user requests and respond.

Whether you’re prototyping a multi-turn chatbot or building a content-generation assistant, using markup is how you “speak AI” fluently.

## When to Use What: Markdown vs XML vs Role-Based Markup

Let’s demystify the major formats you’re likely to encounter:

| Scenario | Use This Format | Why It Works |
| --- | --- | --- |
| Simple formatting + structure | **Markdown** | Clean, readable, and universally supported |
| Role-based, multi-turn conversations | **ChatML (XML-style)** | Separates system, user, and assistant roles clearly |
| Modular, reusable prompt templates | **PromptML** | Great for teams working on consistent voice/tone prompts |
| Step-by-step reasoning tasks | **LPML** | Guides logic-heavy queries (e.g., tutoring, math help) |
| Emotion-aware interaction design | **EmotionML** | Tags emotional states to drive empathetic responses |

## Practical Examples: What This Looks Like in the Wild

### 1. Make Prompts Less Vague with Markdown

**Before:**"Summarize this."

**After:**

```markdown
## Task

Summarize the following article:

## Text

[Insert content here]
```

**Why It Works:** Structured prompts provide models with clearer instructions, leading to more accurate summaries.

### 2. Use ChatML to Design Multi-Turn Experiences

**Before:**"Tell me a joke."

**After:**

```text
<system>
You are a witty assistant.
</system>
<user>
Tell me a joke.
</user>
```

**Result:** Responses match tone and context more consistently.

### 3. PromptML for Brand Voice at Scale

**Use Case:** Your team needs reusable templates to keep tone consistent across product pages. With PromptML, you define reusable blocks—like headers, summaries, and FAQs—once and plug in new content without rewriting prompts each time.

### 4. LPML for Stepwise Problem Solving

**Use Case:** In an educational tool, you want the model to show its reasoning. LPML allows structured chain-of-thought steps, interlaced with logic markers that guide output behavior.

## Implementation: How to Start Using Markup Today

**Step 1: Use Markdown to Organize Prompts**Start by applying headers and sections to existing prompts. Even adding a `## Task` and `## Context` improves LLM understanding.

**Step 2: Define Roles with ChatML**For tools like ChatGPT or Claude, simulate system messages with `<system>` and `<user>` tags to frame personality and control.

**Step 3: Modularize with PromptML**If you’re creating prompts in teams or working across projects, explore PromptML for repeatable design patterns.

**Step 4: Test with Real Users**Run A/B comparisons. Does the model output vary when you apply markup? Are users clearer on what the assistant can do?

**Step 5: Measure Results**Track token usage, task accuracy, and satisfaction. Markup should improve clarity without bloating token counts.

## Decision Framework: Choose Your Format Like a Pro

Use this cheat sheet:

- IFyou want to organize and simplify task instructions →THENuse Markdown
- IFyou're designing scripted dialogues →THENuse ChatML
- IFyou're building repeatable components for teammates →THENuse PromptML
- IFyour model needs to show its logic →THENuse LPML
- IFtone and emotion are central to your UX →THENuse EmotionML

## What’s Next: Get Markup-Savvy Without Writing Code

You don’t need to be a developer to start using markup in your prompt design. Here’s how you can build muscle fast:

- Choose one tool this week(ChatGPT, Claude, Gemini)
- Redesign one existing prompt using Markdown or ChatML
- Evaluate the differencein output quality and user perception

Markup is your design system for communicating with AI. Start using it intentionally—and watch your interfaces become not just smarter, but more human-centered.

Return to the [parent demonstration article](../250603-see-markup-languages-work-together/250603-see-markup-languages-work-together.md).

~ William
