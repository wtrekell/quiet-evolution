---
created: 2024-10-14
updated: 2024-10-14
pillar: design-engineering
topic:
  - evaluation
  - prompting
  - context-engineering
tags:
  - article
  - project
status: published
---

October 2 of 3: The Problem of Diwali—Music and Audience

Measuring Sound

![October 2 of 3: The Problem of Diwali—Music and Audience](./10-p2-the-problem-of-diwali-music-a.png)

Image created with [Flux.1 dev](https://github.com/black-forest-labs/flux) and [VTracer](https://github.com/visioncortex/vtracer)

## Preface

This post was part of a year-long [initiative where I experimented with AI to create content](https://quietevolution.substack.com/p/2024-ai-trials-documenting-global-festivities) about holiday traditions worldwide. The objective was to observe how various AI tools perform and improve in content creation with minimal human intervention over time. This is the 2nd of 3 articles for the month of [October](https://quietevolution.substack.com/p/2024-ai-trials-measuring-sound).

---

## TL;DR

In October Pt 2, I tested outlines from the previous article across 16 variations using different tones. Using existing rubrics, I evaluated these articles to compare outcomes and identify trends, creating a single comprehensive rubric. Professional and neutral tones consistently produced higher-quality content across AI models and templates, though the tone selection remained limited.

---

### AI Models

- Claude 3.5 Sonnet
- ChatGPT-4o
- o1-preview

---

## Goals

- Refine and merge article outlines from prior article
- Consolidate existing rubrics into single prompt
- Identify trends based on author, template, and tone combinations
- Test tones using current materials

---

## Context and Process

Building on [October Pt 1's](https://quietevolution.substack.com/p/2024-ai-trials-october-pt-1) results, I focused on testing tones rather than refining outlines. I directed Claude and GPT-4o to write articles using o1-preview and Claude's outlines, along with finalized guidance and writing guidelines. Each AI generated content in four tones: professional, personal, neutral, and excited, producing 16 articles.

I evaluated the articles using standard editor process with existing rubrics. This approach demonstrated both the impact of different tones and the relationships between AI models, templates, and tones.

---

## AI Assessments of Scoring Trends

After scoring, I tasked each AI editor with analyzing their outcomes and used o1-preview to synthesize all four briefs. This approach eliminated the need to read each brief individually while theoretically offering a comprehensive overview of the results.

When asked for the overall assessment, as you might expect, I received a verbose response and detailed breakdown, which I didn't read but is available in the appendix. The analysis yielded this key conclusion:

Overall, the professional tone emerges as the most effective across various authors and templates, suggesting it enhances credibility and reader trust. Neutral tone also performs consistently well, likely due to its clarity and objectivity. The excited and personal tones offer potential benefits in engagement but may risk lower perceptions of quality if not executed carefully.

Unsurprisingly, the AI's focus on tones wasn't what I was after. I followed up by asking about notable combinations that consistently produced better articles, the AI provided a detailed response available in the appendix.

**In essence, combining a professional or neutral tone with matching author/template pairs (either GPT-GPT or Claude-Claude) has a strong potential to reliably produce higher quality articles.** These combinations leverage the strengths of both the author's writing style and the template's structure, while the professional or neutral tone enhances credibility and clarity.

---

## No Singularities for Me

I've repeatedly considered the challenge of finding a universal set of templates or guidance applicable to multiple AI models. Consistently, I've found that each AI performs best with its self-generated primer content, or strongly favors specific materials. At this point, I accept this limitation, acknowledging my present level of prompting expertise.

---

## Merging Rubrics

I combined the scoring instructions using the same methodology from [October Pt 1](https://quietevolution.substack.com/p/2024-ai-trials-october-pt-1). After validation, I applied the new rubric to reassess the articles. Both editors then evaluated these results.

When I shared the new analyses with o1-preview, I glanced over its verbose response, focusing on the conclusion:

In summary, while the professional tone consistently performs well, the new reviews reveal that the personal tone can also lead to high-quality perceptions, and there may be a growing preference for GPT-authored content. These deviations highlight the importance of considering tone, authoring tools, and audience expectations when aiming to produce high-quality articles.

I'm now shifting focus to Halloween, where I'll apply what I've learned here, test new combinations, and dig deeper into scoring approaches.

---

## Insights & Observations

### The Good

- The experiment revealed clear patterns in tone effectiveness across different AI models.
- Professional tone demonstrated reliable performance in producing authoritative content.

### The Bad

- The excited tone's consistent underperformance was surprisingly disappointing.
- Variations in AI model evaluations and rubrics highlight that content quality assessment remains subjective, even with standard criteria.
- The lack of clear dominance between GPT and Claude in author/template combinations suggests finding a universally optimal approach remains challenging.

### The Ugly

The quest to find the perfect AI-generated content formula, I've stumbled into a linguistic labyrinth where professional is king, neutral is the reliable sidekick, personal is the wild card, and excited is the court jester. The attempt to choreograph a dance for robots - sometimes they waltz gracefully, other times they're doing the Macarena at a funeral. 🤖🪦

---

## Up Next

1. Apply these tone experiments to Halloween-themed content, testing how different voices work with seasonally specific topics.
2. Test dynamic tone-switching within a single article to add a little flavor and, undoubtedly, end up with some incredibly questionable articles.

---

## Additional Tools

The tools behind the articles. No affiliations.

- <u>Arc</u>: Browser supreme
- ChatGPT-4o `*`: Alt text & visualizations
- <u>Midjourney</u> `*`: Article and AI article images
- <u>Rename X</u> `*`: File renaming app for Mac
- <u>Type.ai</u> `*`: Text editor

Paid items indicated by `*`

---

## Appendix

---

## Appendix: Prompts & Responses

### Scoring Trend Analysis Prompt

```
Provide me with a succinct overview of trends specific to author/template, author/tone and author/template/tone.
```

### o1-preview Overall Assessment Prompt

```
I need you, as an experienced researcher on the evaluation of how tone effects the perception of article quality by readers, to take these 4 briefs and tell me what the overall trends are.

For context, these briefs are from 2 reviewers who evaluated a total of 16 articles on the same subject (2 authors * 2 sets of writing guidance * 2 reviewers * 2 sets of evaluation guidance).
```

**1. Professional Tone Consistently Performs Best**

**Across all reviews, articles written in a professional tone consistently received the highest scores.**

- **Review 1 & 2:** Both explicitly state that professional tone articles scored the highest across all author and template combinations.
- **Review 4:** Notes that professional tone consistently performed well, especially in GPT-authored articles using GPT templates.
- **Implication:** A professional tone is universally perceived as enhancing the quality, reliability, and depth of the content, regardless of the author or template used.

**2. Neutral Tone Generally Performs Well**

**Neutral tone articles generally ranked second or third in terms of scores.**

- **Review 2:** Neutral tone articles scored second-highest across both authors.
- **Review 4:** Neutral tone performed exceptionally well in GPT-GPTt templates, scoring up to 9.92.
- **Implication:** A neutral tone is effective in delivering clear and factual information, appealing to readers seeking unbiased content.

**3. Variability in Performance of Excited and Personal Tones**

**The effectiveness of excited and personal tones varies across reviews, indicating inconsistency in how they are perceived.**

- **Reviews 1 & 2:** Excited tone consistently scored the lowest, suggesting it may detract from perceived article quality.
- **Review 3:** Contrarily, excited tone articles scored highly across all templates, indicating high engagement.
- **Review 4:** Excited and personal tones showed variable performance, dependent on content structure and depth.
- **Implication:** The excited and personal tones may resonate differently with readers based on individual preferences, content context, or execution quality.

**4. Author and Template Combinations Yield Mixed Results**

**No single author/template combination consistently outperforms others across all evaluations.**

- **Review 1:** GPT-authored content with GPT templates (GPT-GPT) generally scored higher.
- **Review 2:** Claude-authored articles using Claude templates scored slightly higher.
- **Review 3:** Both C-Ct (Claude-authored with Claude template) and GPT-Ct combinations performed well.
- **Review 4:** GPT-GPTt articles had the highest overall scores, especially in neutral and professional tones.
- **Implication:** The effectiveness of author/template combinations may depend on factors like content alignment with the template and the synergy between writing style and structural guidance.

**5. Professional Tone Shows Less Variability Across Authors and Templates**

**Professional tone articles exhibit consistent high performance regardless of author or template.**

- **Consistent High Scores:** Across different combinations, professional tone maintains high scores with minimal variation.
- **Implication:** Professional tone is a reliable choice for achieving high-quality perceptions, suggesting it effectively meets reader expectations for authoritative content.

**6. Excited and Personal Tones Show Greater Variability**

**Scores for excited and personal tones fluctuate more significantly across different author/template combinations.**

- **Variable Scores:** These tones perform exceptionally well in some cases (e.g., Review 3) and poorly in others (e.g., Reviews 1 & 2).
- **Implication:** The success of excited and personal tones may be context-dependent, influenced by content type, execution, and individual reader or reviewer preferences.

**7. Reviewer Differences Impact Perceived Trends**

**Discrepancies among reviewers highlight the subjective nature of tone perception.**

- **Excited Tone Variance:** Reviews 1 and 2 rate excited tone lowest, while Review 3 rates it highly.
- **Personal Tone Variance:** Personal tone shows the most variability in scores across different combinations in Review 2.
- **Implication:** Individual reviewer biases and interpretations can significantly affect evaluations, emphasizing the need for diverse and standardized assessment methods.

**Overall, the professional tone emerges as the most effective across various authors and templates, suggesting it enhances credibility and reader trust. Neutral tone also performs consistently well, likely due to its clarity and objectivity. The excited and personal tones offer potential benefits in engagement but may risk lower perceptions of quality if not executed carefully.**

### Combinations Prompt

```
Are there no combinations that stand out as having the potential to reliably produce higher quality articles?
```

**Yes, certain combinations do stand out as having the potential to reliably produce higher quality articles based on the trends observed in the four reviews.**

**Key Combinations with High Potential for Quality:**

1. **Professional Tone with Matching Author and Template:**

- **GPT-Authored Content Using GPT Template in Professional Tone (GPT-GPT-Professional):**

- **Review 1:** This combination achieved the highest overall score.
- **Review 4:** GPT-GPTt articles in professional tone received some of the highest scores (up to 9.18).
- **Implication:** Consistent high performance suggests that this combination reliably produces high-quality articles.
- **Claude-Authored Content Using Claude Template in Professional Tone (C-Ct-Professional):**

- **Review 2:** This combination achieved the highest overall score.
- **Review 1:** C-C-Professional was a close second in high scores.
- **Implication:** Similarly, this combination consistently results in high-quality articles.

2. **GPT-Authored Content Using GPT Template in Neutral Tone:**

- **Review 4:** GPT-GPTt articles with a neutral tone achieved the highest overall scores (up to 9.92).
- **Implication:** This combination demonstrates strong potential for producing reliably high-quality articles.

**Summary of Findings:**

- **Professional Tone as a Reliable Enhancer:**

- **Consistent Excellence:** Across all reviews, articles in a professional tone consistently received top scores, regardless of author or template.
- **Reason:** The professional tone likely enhances perceptions of credibility, depth, and authority, which are key components of article quality.
- **Matching Author and Template Amplify Quality:**

- **Synergy Effect:** Articles where the author and template match (e.g., GPT author with GPT template or Claude author with Claude template) tend to perform better.
- **Evidence:**

- **Review 1 & 2:** Both highlight higher scores for matching author/template combinations.
- **Review 4:** GPT-GPTt combinations, especially in neutral and professional tones, achieved the highest scores.
- **Reason:** The alignment between the author's writing style and the template's structural guidance may enhance coherence and readability.
- **Neutral Tone Also Performs Well with GPT Combinations:**

- **High Scores in Neutral Tone:** GPT-GPTt articles in a neutral tone achieved exceptionally high scores in Review 4.
- **Implication:** For content requiring objectivity and clarity, this combination is highly effective.

**Conclusion:**

- **Reliable Combinations Identified:**

- **GPT-GPT-Professional:** Stands out across multiple reviews for producing high-quality articles.
- **C-Ct-Professional:** Also consistently produces high-quality content.
- **GPT-GPT-Neutral:** Excels particularly in delivering clear and unbiased information.
- **Strategic Recommendation:**

- **Utilize Professional Tone:** Prioritize a professional tone to enhance perceptions of quality.
- **Match Author with Template:** Leverage the synergy of matching authors and templates to maximize coherence and effectiveness.
- **Consider Neutral Tone for Objectivity:** Especially when using GPT authoring and templates, neutral tone can achieve exceptional results.

**In essence, combining a professional or neutral tone with matching author/template pairs (either GPT-GPT or Claude-Claude) has a strong potential to reliably produce higher quality articles.** These combinations leverage the strengths of both the author's writing style and the template's structure, while the professional or neutral tone enhances credibility and clarity.

---

## o1-preview followup

```
I've received 2 new reviews, I would like you to compare/contrast them with your findings on the first 4 reviews to identify any significant deviation in the trends.
```

Upon reviewing the two new evaluations (Reviews 5 and 6), I have compared their findings with those from the initial four reviews to identify any significant deviations in the trends.

**Comparison of Findings and Significant Deviations:**

**1. Performance of Professional Tone**

- **Consistent with Previous Findings:**

- **Review 5:** Confirms that the professional tone scores highest for both GPT and Claude authors, aligning with earlier reviews where the professional tone consistently performed best.
- **Review 6:** Also notes strong performance for the professional tone, especially in providing thorough analysis and cultural insight.
- **No Significant Deviation:** The professional tone continues to be the top performer across most reviews.

**2. Performance of Neutral Tone**

- **Generally Consistent, with Minor Variation:**

- **Review 5:** Neutral tone ranks second after the professional tone, consistent with earlier findings.
- **Review 6:** Neutral tone is reliable for factual accuracy but lacks emotional engagement compared to personal and professional tones.
- **Minor Deviation:** Review 6 emphasizes the neutral tone's lack of emotional engagement more than previous reviews, which could explain slightly lower engagement scores.

**3. Performance of Personal Tone**

- **Significant Deviation Identified:**

- **Earlier Reviews:** Personal tone had variable performance and was generally ranked below professional and neutral tones.
- **Review 6:** Personal tone consistently performed best, praised for emotional resonance, cultural sensitivity, and engagement.
- **Implication:** This suggests that the personal tone may be more effective than previously concluded, especially in contexts where emotional engagement is valued.

**4. Performance of Excited Tone**

- **Generally Consistent with Previous Findings:**

- **Review 5:** Excited tone consistently scores lowest across all combinations, aligning with earlier reviews that found it underperforms.
- **Review 6:** Notes that while the excited tone is engaging, it often lacks depth and cultural sensitivity, leading to lower scores.
- **No Significant Deviation:** The excited tone continues to underperform relative to other tones.

**5. Author and Template Combinations**

- **Deviation Noted in GPT vs. Claude Performance:**

- **Earlier Findings:** No clear dominance between GPT and Claude authors or templates; matching author and template sometimes enhances quality.
- **Review 5:** GPT-authored content consistently scores higher than Claude-authored content across all tones and templates, indicating a preference for GPT-authored articles.
- **Review 6:** Suggests that both GPT and Claude articles perform well, especially in personal and professional tones, consistent with earlier findings of no clear dominance.
- **Implication:** Review 5 introduces a significant deviation by highlighting GPT-authored content as superior, which contrasts with earlier reviews.

**6. Impact of Tone Across Author/Template Combinations**

- **Consistent Trends with Some Variations:**

- **Review 5:** Highest-scoring combination is GPT author, GPT template, and professional tone.
- **Review 6:** Personal and professional tones perform best across all templates, regardless of author, suggesting that tone may have a stronger impact than author/template combinations.
- **Implication:** The effectiveness of certain tones may outweigh the influence of the author or template used.

**7. Reviewer Subjectivity**

- **Consistent Observation:**

- Differences in reviewer evaluations, particularly regarding the personal tone in Review 6 and the author preference in Review 5, highlight the subjective nature of assessing tone and quality.

**Summary of Deviations Identified:**

- **Personal Tone's Strong Performance in Review 6:**

- **Deviation:** Contrary to earlier findings where the personal tone had variable or lower performance, Review 6 finds it consistently performing best.
- **Implication:** Personal tone may be more effective in engaging readers and conveying cultural sensitivity than previously thought.
- **Preference for GPT-Authored Content in Review 5:**

- **Deviation:** Earlier reviews did not establish a clear preference between GPT and Claude authors, but Review 5 shows GPT-authored content consistently scoring higher.
- **Implication:** There may be a trend or bias favoring GPT-authored articles in terms of perceived quality.

**Conclusion:**

- **Overall Consistency:**

- The professional tone remains the most reliable for high-quality articles across reviews.
- The excited tone consistently underperforms due to lack of depth and oversimplification.
- **Significant Deviations:**

- **Personal Tone:** Review 6's high performance of the personal tone suggests its effectiveness in certain contexts, particularly where emotional engagement and cultural sensitivity are important.
- **Author Preference:** Review 5's preference for GPT-authored content indicates a potential shift or bias that was not evident in earlier reviews.
- **Implications for Content Creation:**

- **Consider Audience and Context:** The strong performance of the personal tone in Review 6 suggests tailoring tone to the content's purpose and audience can enhance quality perception.
- **Re-evaluate Author/Template Strategies:** The preference for GPT-authored content in Review 5 may warrant further investigation to understand the underlying reasons and whether this trend is consistent across broader evaluations.
- **Need for Further Analysis:**

- Additional data and context, such as the subject matter of the articles and the criteria used by reviewers, could help explain these deviations and inform more effective content strategies.

**In summary, while the professional tone consistently performs well, the new reviews reveal that the personal tone can also lead to high-quality perceptions, and there may be a growing preference for GPT-authored content. These deviations highlight the importance of considering tone, authoring tools, and audience expectations when aiming to produce high-quality articles.**

---

**Disclaimer:** The views and opinions expressed in this article are solely those of the author and do not reflect the official policy or position of [Amazon Web Services (AWS)](https://aws.amazon.com/). The author is a UX designer at AWS and has no involvement in, nor does their work pertain to, any collaborative agreements that AWS may have with [Anthropic](https://www.anthropic.com/), the creators of Claude.
