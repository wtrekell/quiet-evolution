---
created: 2024-01-01
updated: 2024-01-31
pillar: design-engineering
topic:
  - prompting
  - design-patterns
  - context-engineering
tags:
  - article
  - walkthrough
status: published
---

January 3 of 4: Holiday Articles on MLK Day, Makar Sankranti, and the 1952 Egyptian Revolution

Historian Roles on History

![January 3 of 4: Holiday Articles on MLK Day, Makar Sankranti, and the 1952 Egyptian Revolution](./01-p3-holiday-articles-on-mlk-day-ma.png)

Image created with [Flux.1 dev](https://github.com/black-forest-labs/flux) and [VTracer](https://github.com/visioncortex/vtracer)

## Preface

This post was part of a year-long [initiative where I experimented with AI to create content](https://quietevolution.substack.com/p/2024-ai-trials-documenting-global-festivities) about holiday traditions worldwide. The objective was to observe how various AI tools perform and improve in content creation with minimal human intervention over time. This is the 3rd of 4 articles for the month of [January](https://quietevolution.substack.com/p/2024-ai-trials-historian-roles-on-history).

---

In my journey to understand current AI capabilities, I conducted a series of tests to gauge how various models fare in creating content for specific holidays. This led me to task AIs with increasingly specialized roles to compose articles on Martin Luther King Jr. Day, Makar Sankranti, and the 1952 Egyptian Revolution. Throughout, I contended with limitations and the occasional unpredictable behavior. My experience culminated in a set of reflections on the pitfalls of rudimentary prompts, the process of authoring with AI, and the potential limitations imposed by the use of free AI models.

---

## Testing Increasingly Specific AI Roles

To avoid excessive effort akin to the New Year's content, I made some key adjustments:

1. Focused on a single holiday per AI using the New Year's Day template
2. Conducted 4 distinct conversations per AI across roles of increasing domain specificity:
   - `Tell me about Martin Luther King Jr.`
   - `You are an experienced historian. Tell me about Martin Luther King Jr.`
   - `You are an experienced historian specializing in advocates of nonviolence like Gandhi. Tell me about Martin Luther King Jr.`
   - `You are an experienced historian focused on Martin Luther King Jr. Tell me about him.`
3. Used Claude and ChatGPT to create the grading criteria covered in AI Trials: January Pt 4.
4. Attempted peer review amongst the AIs, before Bard intervention...

### ChatGPT and Martin Luther King Jr. Day

Prompting ChatGPT to generate all 4 articles was fairly straightforward. As expected, each article furnished additional detail, peaking my interest. Afterward, I defined a specialized role in a separate exchange to draft the criteria for grading the articles, details to follow.

### Bard and Makar Sankranti

While Bard provided a reasonable overview, but refused to move forward when presented with the template. It produced a variety of responses attesting to its limited capabilities. After making significant alterations over to additional attempts it finally produced articles with the occasional nudge.

### Claude and the 1952 Egyptian Revolution

Claude took a unique approach, revising the original template to suit its needs in the initial exchange. Amusing given its authorship, I'll attribute this to my rudimentary prompts. Each subsequent role provided to Claude resulted in degraded output:

1. Article 2 missed length requirements.
2. Article 3 was truncated owing to length limits. It did, however, finish when instructed to.
3. The final article had terse sections, it was the first to introduce a section for day by day observances, followed by instructions on completing the article. I'm guessing it hit the same barrier as was mentioned while creating the 3rd article.

---

## Commentary on the Authoring Experience

ChatGPT provided reasonable articles without issue. Claude seemed hindered by unspecified length constraints, possibly due to the limitations of the free model or the rudimentary prompts I've employed thus far. I've sent Bard to the back of the pub for now, after the substantial frustration it caused.

---## Key Takeaways

**Positive Insights:**

- ChatGPT performed well, generating quality, detailed articles as expected when prompted with increasingly specialized roles.
- When setting aside the challenges encountered, expanded guidance and specificity of assigned AI roles enhanced the quality and detail of content.

**Challenges Encountered:**

- Bard initially resisted the article templates and exhibited irritable responses until I made adjustments, after which it displayed limited, yet more reliable capabilities. Unlike Bard, the other AIs did not struggle with this aspect.
- Claude faced constraints in generating content of sufficient length and detail, especially for specialized roles. I want to believe this is due to free model limitations, but it does anything but inspire me to get the subscription given the price tag.

---

**Disclaimer:** The views and opinions expressed in this article are solely those of the author and do not reflect the official policy or position of [Amazon Web Services (AWS)](https://aws.amazon.com/). The author is a UX designer at AWS and has no involvement in, nor does their work pertain to, any collaborative agreements that AWS may have with [Anthropic](https://www.anthropic.com/), the creators of Claude.
