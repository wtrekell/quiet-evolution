---
created: 2025-11-02
updated: 2025-11-02
pillar: design-engineering
topic:
  - evaluation
  - workflows
  - prompting
tags:
  - article
  - project
status: published
---

# Victory in a New Venue

The Solution That Finally Counted: Google Colab

![Illustration of a robot facing a large orange and purple line chart with sharp data fluctuations, symbolizing AI pipelines, measurement, and reproducible transparency.](./251102-victory-in-a-new-venue.png)
*Artwork created with Figma and Midjourney v7*

This is the fourth in a series documenting my attempts to build a system that tracks human versus AI contributions in writing. After learning to collaborate rather than command, I discovered the missing piece wasn’t better prompts or smarter models. It was letting the AI specify the right environment to actually execute what it promised.

• Part 1: [The Count That Couldn’t](https://quietevolution.substack.com/p/ai-fairy-tax-vague-prompts-hallucinations)
• Part 2: [Algorithmic Theatre](https://quietevolution.substack.com/p/ai-sycophancy-browser-failures)
• Part 3: [Crash Course in Collaboration](https://quietevolution.substack.com/p/ai-collaboration-crash-course)
• **Part 4: Victory in a New Venue**
• Part 5: [Not Magic, Beyond Measure](https://quietevolution.substack.com/p/ai-collaboration-beyond-measure)

> TL;DR:After five failed attempts across three languages, moving to Google Colab opened doors I didn’t know existed. I’d never even heard of it before. A mysterious cell ran for 90 minutes and delivered 3,647 lines of analysis with fourteen decimals of precision. Consistent and reproducible. The solution wasn’t better prompts or smarter code. It was letting the AI specify the right venue, then learning that segmentation, visibility, and patience aren’t obstacles to collaboration. They’re what makes it work.

## Python’s Laboratory

I’d already paid the tuition. Python scripts that produced empty CSVs. HTML interfaces that couldn’t actually analyze anything. Semantic similarity scores that changed every time I blinked. Each failure had taught me something, but none had produced what I actually needed.

> Then Claude asked, “Have you considered running this in Google Colab?”

I hadn’t considered it because I didn’t know it existed. Twenty minutes later, I was staring at what looked like Google Docs had a baby with a Jupyter Notebook.

### Cell by Cell

The notebook let me split scripts into stages. What would’ve been multiple files and undoubtedly exponential failures with my previous approach. By now, I’d learned to request complex or long items in pieces. I was effectively making the AI work in steps rather than spitting out a not-so-comprehensive artifact.

I watched as Claude transformed from code generator to educator. It wasn’t just solving my problem. It was ensuring I understood the solution.

Claude produced a Python scripts, some  twice the size of anything I’d received before, each designed to run in its own cell in the notebook followed by a request for confirmation.

Each function included what it did, in some cases it would add why it mattered. After months of black-box solutions, I had a patient tutor explaining every step. This was acknowledging the actual complexity of the problem and helping the dope that showed up with a silly little script understand the purpose of the code.

### And Then, Secret CELL 11

Up to this point every cell ran for less than a minute. Each followed by a brief confirmation upon completion, checkpoints in the process, tidbits for human verification that all was well.

```text
#CELL 10: QUICK EXECUTION FOR EXISTING DATA
```

Prior cells had been monolithic in comparison to what I’d been punished with time and time again. Cell 10 was a fraction by comparison, a meager 34 lines of code. Then there was an inconspicuous cell.

A mere 3 lines of code. No title in CAPS. No explanation. **No warning.**

```text
combined_results, footer_metrics = run_complete_analysis_from_existing(
    article_versions, preprocessor
)
```

I still don’t know Python, but I know you don’t have to be able to read or write it to see the hints at its purpose. I don’t know that I would’ve picked up on `run_complete_analysis` then but I see it plain as day now.

The cell ran past a minute, the spinner kept spinning, and nothing happened. Then it whispered “🔍 Analyzing draft → refined, Analyzing 87 vs 61 sentences...” a few minutes later and it whispered a little bit more “🔍 Analyzing refined → edited, Analyzing 61 vs 98 sentences...” After 20 minutes I started cleaning my office.

> I’d paid my taxes in full, and the Fairy finally delivered...an hour and a half later.

When the results appeared, the moment was anticlimactic to say the least. The question had been answered in a concise and meaningful way. Results that I failed to copy from the notebook.

For the sake of completeness, I used The Count That Couldn’t to provide the following.

```text
📊 Attribution Summary:
  Total sentences in final: 91

  Origin Distribution:
    edited: 60 sentences (65.9%)
    new_in_final: 26 sentences (28.6%)
    refined: 3 sentences (3.3%)
    draft: 2 sentences (2.2%)

  Modification Levels:
    high_similarity: 9 sentences (9.9%)
    medium_similarity: 15 sentences (16.5%)
    low_similarity: 41 sentences (45.1%)
    new_content: 26 sentences (28.6%)

💾 Complete analysis saved: /content/output/the-count-that-coudnt_complete_analysis.json
📊 Footer metrics saved: /content/output/the-count-that-coudnt_footer_metrics.json
```

I was underwhelmed, but there was JSON.

## Fourteen Decimals of Overkill

When I started, I’d requested data for visualizations and a subset of that data for charts I could add at the end of the articles. The JSON for the footer looked like the information provided in Colab. Checkpoint data from steps 1 and 2, slightly more satisfying at 86 lines.

> Spoiler: it turns out the article was about using Mermaid AI, not markup.

Then there was the complete dataset. An overwhelming 3647 lines documenting every calculation, every metric, everything needed to identify errors. Every sentence from every version of the article with the relevant data.

**Lines 130-141**

```text
      “detailed_analysis”: [
        {
          “source_index”: 0,
          “source_sentence”: “Mermaid Mapping: Charting My Content Creation Workflow\n\nHow AI-assisted diagramming illuminated my process and paradoxically made it more human\n\nI set out to create a visual diagram of my content workflow—a seemingly straightforward task”,
          “best_match”: {
            “index”: 0,
            “lexical”: 0.17050707785339678,
            “semantic”: 0.8208606839179993,
            “combined”: 0.49568388088569804,
            “target_sentence”: “Mermaid AI: A Tool Trial for Diagramming\n\nTesting the capabilities of AI-assisted diagram creation\n\nTL;DR: When I decided to try Mermaid AI for diagramming my content creation workflow, I was simply curious to see if it would be beneficial”
          }
        },
```

**Lines 743-753**

```text
      “detailed_analysis”: [
        {
          “source_index”: 0,
          “source_sentence”: “Mermaid AI: A Tool Trial for Diagramming\n\nTesting the capabilities of AI-assisted diagram creation\n\nTL;DR: When I decided to try Mermaid AI for diagramming my content creation workflow, I was simply curious to see if it would be beneficial”,
          “best_match”: {
            “index”: 0,
            “lexical”: 0.4705279444460853,
            “semantic”: 0.8537111282348633,
            “combined”: 0.6621195363404743,
            “target_sentence”: “Mermaid AI: A Tool Trial for Diagramming\n\nTesting the capabilities of AI-assisted diagram creation\n\nTL;DR: What began as a simple test of Mermaid AI for diagramming evolved into a revealing exploration of human-AI collaboration”
          }
```

**Lines 1484-1495**

```text
      “detailed_analysis”: [
        {
          “source_index”: 0,
          “source_sentence”: “Mermaid AI: A Tool Trial for Diagramming\n\nTesting the capabilities of AI-assisted diagram creation\n\nTL;DR: What began as a simple test of Mermaid AI for diagramming evolved into a revealing exploration of human-AI collaboration”,
          “best_match”: {
            “index”: 0,
            “lexical”: 0.5566687671556464,
            “semantic”: 0.9299373626708984,
            “combined”: 0.7433030649132724,
            “target_sentence”: “Mermaid AI Test Run\n\nTesting the capabilities of AI-assisted diagram creation\n\n## TL;DR:\n\nMy Mermaid AI test became a study of human-AI collaboration”
          }
        },
```

**Lines 2063-2074**

```text
    “detailed_analysis”: [
      {
        “source_index”: 0,
        “source_sentence”: “Mermaid Mapping: Charting My Content Creation Workflow\n\nHow AI-assisted diagramming illuminated my process and paradoxically made it more human\n\nI set out to create a visual diagram of my content workflow—a seemingly straightforward task”,
        “best_match”: {
          “index”: 0,
          “lexical”: 0.20689374730565077,
          “semantic”: 0.6455597877502441,
          “combined”: 0.42622676752794747,
          “target_sentence”: “Mermaid AI Test Run\n\nTesting the capabilities of AI-assisted diagram creation\n\n## TL;DR:\n\nMy Mermaid AI test became a study of human-AI collaboration”
        }
      },
```

An archive that’s precise to the point of absurdity. A summary of the data, the actual data, an index of the data, and more. Fourteen decimals on every data point. Everything I’d need to be AI-readable so I can use these numbers again later.

I ran the same article through three more times and got consistent results. All fourteen decimal points, every time.

> “I think I love you right now,” I typed. “Now let’s talk visuals.”

Complete, reliable transparency.

## The Fairy Tale Tax

I came up with a Python script that worked. It had a “statistically acceptable level of variance,” but it worked. I paid the Fairy Tale Tax several times:

- Blindly following an AI producing code I couldn’t read that failed time and time again.
- Expecting AI to deliver what I couldn’t really define because I heard what I wanted.
- Repeated frustration that resulted in me giving up more than once.
- And then some.

This time the tax wasn’t about believing in magic or thinking it would simply work out because I was using AI. It was about learning that having a vast amount of information at your fingertips might qualify as intelligent, but it doesn’t make you smart. Understanding how to use that vast amount of knowledge does.

> The only real tax when working with AI is the “Fairy Tale Tax.” It’s the belief that AI will take care of everything so you can live happily ever after.

The “AI Tax” evolved but didn’t disappear. Instead of compound interest on failed systems, it became the systematic cost of maintaining reliable collaboration between humans and AI. Oversight, verification, and quality assurance aren’t obstacles to efficiency. They’re what makes AI assistance trustworthy.

## Why Colab Changed Everything

**Environment determines possibility.**The right infrastructure doesn’t guarantee success, but the wrong one guarantees failure. Using ill-suited technologies meant fighting installation issues, missing dependencies, and cryptic errors. Moving to purpose-built infrastructure removed obstacles I didn’t know existed. Sometimes the solution isn’t better code.

**Segmentation prevents cascade failure.**Monolithic scripts fail monolithically. When several hundred lines break, everything breaks. Split into cells, failure becomes diagnostic rather than catastrophic. Each checkpoint isolates problems before they compound. What looked like organization turned out to be risk management.

**Patience requires visibility.**Waiting becomes tolerable when you can see progress. Black boxes breed anxiety while progress messages build trust. The difference between “frozen” and “processing” isn’t technical. It’s psychological. Even a spinning icon that whispers occasionally beats silent uncertainty.

**Consistency enables confidence.**Results that vary aren’t wrong, but they’re hard to trust. Fourteen decimal places of overkill beats two decimal places of uncertainty. Reproducibility isn’t about perfection. It’s about knowing your measurements measure the same thing and provide reliable results.

## The Foundation That Almost Wasn’t

In total, I’ve spent about 60 hours across five attempts, producing four failed implementations, three paradigm shifts, two working solutions, and one uncomfortable truth: sometimes the answer you get is less important than discovering you’ve been asking the wrong question.

I finally have what I originally asked for. It has cells to measure trends over time and produces visualizations so you don’t have to read a fourteen decimal dataset to make sense of it. It’s version 1.3.

That’s where the final article begins.

## Appendix

A meager 86 lines of checkpoint data.

```text
{
  “checkpoint_name”: “steps_1_2”,
  “timestamp”: “2025-06-14T16:03:47.536178”,
  “article_metadata”: {
    “article_name”: “markup-languages”,
    “input_path”: “/content/drive/MyDrive/Google Drive/syntaxandempathy/30-articles/ai-vs-human”,
    “processing_timestamp”: “2025-06-14T16:03:47.523436”,
    “versions_found”: [
      “draft”,
      “refined”,
      “edited”,
      “final”
    ],
    “validation_status”: “passed”,
    “validation_results”: {
      “has_draft”: true,
      “has_final”: true,
      “missing_required”: [],
      “versions_found”: [
        “edited”,
        “draft”,
        “refined”,
        “final”
      ],
      “is_valid”: true
    }
  },
  “processing_summary”: {
    “draft”: {
      “character_count”: 5535,
      “word_count”: 863,
      “sentence_count”: 47,
      “paragraph_count”: 29,
      “avg_sentence_length”: 115.40425531914893,
      “avg_paragraph_length”: 188.93103448275863
    },
    “refined”: {
      “character_count”: 7213,
      “word_count”: 1128,
      “sentence_count”: 60,
      “paragraph_count”: 31,
      “avg_sentence_length”: 117.88333333333334,
      “avg_paragraph_length”: 230.74193548387098
    },
    “edited”: {
      “character_count”: 7479,
      “word_count”: 1066,
      “sentence_count”: 45,
      “paragraph_count”: 35,
      “avg_sentence_length”: 141.24444444444444,
      “avg_paragraph_length”: 211.74285714285713
    },
    “final”: {
      “character_count”: 6258,
      “word_count”: 892,
      “sentence_count”: 42,
      “paragraph_count”: 38,
      “avg_sentence_length”: 117.54761904761905,
      “avg_paragraph_length”: 162.73684210526315
    }
  },
  “validation_results”: {
    “has_draft”: true,
    “has_final”: true,
    “missing_required”: [],
    “versions_found”: [
      “edited”,
      “draft”,
      “refined”,
      “final”
    ],
    “is_valid”: true
  },
  “article_summary”: {
    “article_name”: “markup-languages”,
    “input_path”: “/content/drive/MyDrive/Google Drive/syntaxandempathy/30-articles/ai-vs-human”,
    “versions_count”: 4,
    “validation_status”: “passed”,
    “file_sizes”: {
      “draft”: 5667,
      “refined”: 7301,
      “edited”: 7575,
      “final”: 6327
    }
  }
}
```

~ William
