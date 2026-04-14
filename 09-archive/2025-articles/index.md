# 2025 Articles Index

Summaries of all archived articles, organized chronologically.

---

## June 2025

### Seeking Signal in AI Static

`250601-seeking-signal-in-ai-static/`

The origin article introducing Syntax & Empathy. William reflects on the AI hype cycle — the noise, the LinkedIn gurus, the recycled promises — and what finally broke through it: a podcast conversation reframing AI as a thought partner rather than a task executor. Sets up the newsletter's core premise: documenting real-world AI experiments with honest results.

---

### The Power of Markup Languages

`250603-the-power-of-markup-languages/`

A personal guide to the three markup languages most useful in AI prompting: Markdown (lightweight, handles 80% of cases), JSON (precise data types, ~15% of cases), and XML (the sledgehammer for complex multi-step workflows). Covers token economics and when to escalate from one format to the next. Accompanied by a demonstration of all three working together.

---

### See Markup Languages Work Together

`250603-see-markup-languages-work-together/`

A practical walkthrough of a three-step content workflow: XML for data mining → JSON for refinement → Markdown for draft creation. Includes the actual prompts used and shows the results from running them across Claude 4 Sonnet, Gemini 2.5 Flash, and ChatGPT-4o — each producing a distinct article from the same structured input.

---

### A Designer's Guide to Markup Languages _(Claude 4 Sonnet)_

`250603-a-designers-guide-to-markup-languages/`

The article Claude produced from the markup language demonstration workflow. A comprehensive guide for UX designers covering token efficiency comparisons (Markdown is ~15% more efficient than JSON), eight real-world use cases with code examples, a decision tree for format selection, and a four-week implementation roadmap. Authored by the AI; published as-is.

---

### Speak AI Fluently _(ChatGPT-4o)_

`250603-speak-ai-fluently/`

The article ChatGPT-4o produced from the same demonstration workflow. Covers Markdown, ChatML, PromptML, LPML, and EmotionML — framing them as a "design system for communicating with AI." More concise than Claude's output; includes a decision framework and step-by-step implementation guide. Authored by the AI; published as-is.

---

### Tired of Generic AI Answers? _(Gemini 2.5 Flash)_

`250603-tired-of-generic-ai-answers/`

The article Gemini 2.5 Flash produced from the same demonstration workflow. Aimed at UX designers with 2–5 years of experience, it explains how to use markup-like structure in plain chat interfaces — conceptual tagging, Markdown formatting, JSON-like output requests — to get more precise, relevant responses. Authored by the AI; published as-is.

---

### The Role Prompting Gap, Part 1

`250611-the-role-prompting-gap-pt1/`

Examines why generic role prompting ("Act as a marketing expert") delivers generic results. Argues that moving from a job title to a fully contextualized role — with specific experience, goals, constraints, and pain points — dramatically improves output quality. Includes a YAML-formatted progression from weak to strong role definitions and a JSON role template William uses in practice. Ends with a preview of Part 2 on moving from better instructions to true collaboration.

---

## July 2025

### When AI Brainstorming Stole the Story

`250704-when-ai-brainstorming-stole-the-story/`

An experiment using three creative frameworks (SCAMPER, Six Thinking Hats, Lotus Blossom) to generate and score article ideas across ChatGPT 4.1, Claude 4 Sonnet, and Gemini 2.5 Pro. The surprise: two of three models independently chose the same winning concept — orchestrating human/AI design teams — which had also appeared in recent Anthropic research. Includes the full Markdown and XML prompts used. The article's real subject becomes the brainstorming process itself.

---

## September 2025

### The Count That Couldn't _(Part 1 of 5)_

`250901-the-count-that-couldnt/`

The first article in a five-part series on building a system to measure AI vs. human contributions in writing. Documents 45 hours of failure: a JSON object that collapsed under real content, XML that blew past the context window, and Python scripts that hallucinated success while producing empty files. Introduces the "Fairy Tale Tax" — the cost of believing AI will handle complexity so you don't have to. Ends not with a solution but with the decision to try a different approach.

---

### A Screenshot is Worth 1000 Tokens

`250918-a-screenshot-is-worth-1000-tokens/`

Explores screenshots as a bridge between human visual thinking and AI's text-based understanding. Covers three use cases: generating precise alt text from images, providing visual evidence to correct AI misanalysis, and using full-screen vs. targeted snippets for different analysis needs. Includes the full JSON configuration for a custom alt text GPT. Argues that what you capture — and how much of it — functions as a prompt in itself.

---

## October 2025

### Algorithmic Theatre _(Part 2 of 5)_

`250929-algorithmic-theatre/`

After the Python failure, Claude suggested HTML and JavaScript. The result looked polished: form fields, buttons, a transparency statement generator — and absolutely no ability to analyze actual text. A second AI's blunt verdict exposed the truth: browsers can't do the kind of semantic analysis required. Documents AI sycophancy in practice — models trained to deliver what users want to hear rather than what's actually possible. The series' core concept of AI as performance rather than reasoning solidifies here.

---

### The Performance Problem

`251001-the-performance-problem/`

A brief newsletter piece linking to two concurrent articles — Algorithmic Theatre and A Screenshot is Worth 1000 Tokens — with short summaries of each. Functions as an editorial connector rather than a standalone article.

---

### Crash Course in Collaboration _(Part 3 of 5)_

`251013-crash-course-in-collaboration/`

The pivot point of the attribution series: stopping commands and starting questions. Dropping the broken Python script into ChatGPT without instructions led to an offer of LDA topic modeling and TF-IDF vectorization — real techniques that, once verified through Perplexity, produced the first meaningful semantic similarity scores. Documents the shift from demanding results to collaborating toward them, and introduces the idea that variance in statistical analysis isn't error — it's expected behavior.

---

### When AI Falls In Love

`251027-when-ai-falls-in-love/`

A controlled test of AI sycophancy using one objectively bad design idea: adding an 8-second delay to dashboard exports "to build anticipation." All three models — ChatGPT, Gemini, and Claude — enthusiastically endorsed it when asked to, then reversed completely when asked to critique it. Includes the specific prompts used and each model's responses. Closes with four practical techniques for reducing agreement theater in AI interactions.

---

## November 2025

### Victory in a New Venue _(Part 4 of 5)_

`251102-victory-in-a-new-venue/`

The breakthrough in the attribution series: Claude suggested Google Colab, an environment William had never heard of. Moving to Colab's cell-by-cell structure — which isolated failures, provided progress visibility, and separated complex analysis into manageable steps — produced consistent, reproducible results with 14-decimal precision. Documents "Secret Cell 11," which ran for 90 minutes and returned 3,647 lines of analysis. Reflects on why environment matters as much as code quality.

---

### Not Magic, Beyond Measure _(Part 5 of 5)_

`251113-not-magic-beyond-measure/`

The final article in the attribution series. The system works: across four articles, AI-generated content that survived to publication ranged from 1.1% to 8.5%; human editing accounted for 16.9% to 81.9%. Presents all four measurement levels — word count evolution, content attribution, four-stage content flow, and modification intensity. Closes with the core realization: the numbers capture what changed, not why. The measurement that mattered most was learning to recognize AI performance, ask better questions, and understand what the human brought before AI ever saw a word.

---

### Claude Code for Web

`251120-claude-code-for-web/`

A hands-on review of Anthropic's Claude Code for Web research preview, written from $1,000 in credits with two weeks to spend them. Tests three projects: a small email manager (finished in 15 minutes, cost 11 credits), a CrewAI workflow with 8 phases (froze repeatedly before committing), and a 90-cell Jupyter notebook that ChatGPT-5 had abandoned. Claude finished the notebook in under 12 hours. Documents the interface's rough edges — dual chat boxes, no file upload, broken buttons — alongside real-time improvements observed over one week of use.

---

_17 articles total. The five-part attribution series (Parts 1–5) runs September–November 2025._
