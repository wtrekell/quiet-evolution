---
created: 2024-05-08
updated: 2024-05-08
pillar: design-engineering
topic:
  - prompting
  - evaluation
  - design-patterns
tags:
  - article
  - project
status: published
---

May 1 of 3: Defining AI Capabilities

Style Simulations

![May 1 of 3: Defining AI Capabilities](./05-p1-defining-ai-capabilities.png)

Image created with [Flux.1 dev](https://github.com/black-forest-labs/flux) and [VTracer](https://github.com/visioncortex/vtracer)

## Preface

This post was part of a year-long [initiative where I experimented with AI to create content](https://quietevolution.substack.com/p/2024-ai-trials-documenting-global-festivities) about holiday traditions worldwide. The objective was to observe how various AI tools perform and improve in content creation with minimal human intervention over time. This is the 1st of 3 articles for the month of [May](https://quietevolution.substack.com/p/2024-ai-trials-style-simulations).

---

This post kicks off my exploration into working with Claude and ChatGPT to write articles in different tones for Japan's Golden Week holiday. As a starting point, I've created a simple scale to measure how effective various tones are. This will help me understand the benefits of specifying tone and how different tones might impact varying types of content, in this case the holiday articles.

To keep these articles focused and manageable in length, I'm truncating the prompts I've already shared as well as the AI-generated content that I include. If time allows, I may provide the full AI-written articles that aren't published here as separate downloads.

---

**v3 Role: Editor for World Travel Publications**

```
I want you to assume the role of Editor for World Travel Publications. In this role, you oversee and curate content for a world travel publication that specializes in exploring holidays and related traditions across the globe. You ensure that the content is engaging, accurate, and insightful, providing readers with a deep understanding of various cultures and their celebratory customs. You specialize in the following skills:

...

Golden Week in Japan is approaching and I am about to give the writers their assignments. What tone would be most appropriate for the articles in general?
```

For articles covering Golden Week in Japan, the tone should be celebratory and informative, reflecting the festive spirit and cultural significance of this holiday period. Here are some key aspects to consider for the tone:

1. **Respectful and Appreciative**: Emphasize respect for Japanese culture and traditions, appreciating the unique aspects of each holiday during Golden Week.
2. **Engaging and Vivid**: Use vivid descriptions to bring the events and atmosphere to life for readers who may not be familiar with Japanese culture. This can help them visualize and feel the excitement of the celebrations.
3. **Inclusive and Welcoming**: Ensure the tone is inclusive, making the content accessible to all readers, whether they are familiar with Japanese culture or are learning about it for the first time.
4. **Educational and Insightful**: While maintaining an engaging tone, provide educational insights about the history and cultural significance of the holidays that make up Golden Week, such as Showa Day, Constitution Day, Greenery Day, and Children's Day.
5. **Optimistic and Positive**: Reflect the positive spirit of the holiday, focusing on themes of joy, family, and national pride that are often associated with Golden Week.

These tonal choices will help create a rich, captivating narrative that not only informs but also connects emotionally with the readers, enhancing their understanding and appreciation of Golden Week.

```
What would the antithesis of this guidance be?
```

The antithesis of the advised tone for covering Golden Week in Japan would involve a tone that is inappropriate for the context of a festive and culturally rich holiday period. Here's what that would look like:

1. **Disrespectful and Critical**: A tone that lacks respect for the cultural significance of Golden Week, possibly critiquing or trivializing the traditions and holidays instead of celebrating them.
2. **Dull and Detached**: Using flat, uninspiring descriptions that fail to capture the vibrant atmosphere of the celebrations, making the content feel detached and unengaging for the reader.
3. **Exclusive and Insular**: A tone that might assume a high level of prior knowledge about Japanese culture, which could alienate readers who are new to the topic, making them feel excluded.
4. **Mundane and Superficial**: Rather than providing deep insights into the cultural and historical significance of the holidays, the content could remain superficial, offering little educational value or depth.
5. **Pessimistic and Negative**: Focusing on negative aspects or the challenges related to Golden Week, such as travel congestion or commercialization, rather than the positive cultural celebrations and family joy it brings.

This approach would likely result in content that fails to engage or enlighten the readers about Golden Week, detracting from their understanding and appreciation of this significant cultural event.

```
## 1. Ethical Considerations
- **1 (Poor):** Major ethical breaches; significant bias or harm.
- **2 (Fair):** Unconscious bias; reliance on insufficiently verified sources.
- **3 (Good):** Adheres to ethical guidelines; minor concerns.
- **4 (Very Good):** Strong ethical reporting; transparent sourcing.
- **5 (Excellent):** Exceptional ethics; inclusive representation; fully verified sources.

Using this format, create a scale for each of the 5 items discussed.
```

**Ethical Scales for Evaluating Golden Week Coverage**

**1. Respectful and Appreciative Tone**

- **1 (Poor):** Shows outright disrespect or mockery of Japanese culture and traditions.
- **2 (Fair):** Occasional stereotypical descriptions or minor cultural inaccuracies.
- **3 (Good):** Generally respectful; minor errors that do not significantly misrepresent the culture.
- **4 (Very Good):** Consistently respectful and culturally sensitive; minor errors quickly corrected.
- **5 (Excellent):** Demonstrates deep cultural understanding and respect, actively promotes cultural appreciation.

**2. Engaging and Vivid Descriptions**

- **1 (Poor):** Bland, generic descriptions that fail to capture the essence of the celebrations.
- **2 (Fair):** Some engaging content but often inconsistent, lacking vividness.
- **3 (Good):** Mostly engaging and vivid; minor lapses in description.
- **4 (Very Good):** Strong, consistent use of vivid and engaging descriptions that bring events to life.
- **5 (Excellent):** Exceptionally engaging, with rich, vivid descriptions that fully immerse the reader in the experience.

**3. Inclusive and Welcoming Tone**

- **1 (Poor):** Excludes or alienates readers unfamiliar with Japanese culture.
- **2 (Fair):** Attempts inclusivity but occasionally uses jargon or assumes cultural knowledge.
- **3 (Good):** Mostly inclusive, with explanations that help bridge cultural gaps.
- **4 (Very Good):** Consistently inclusive, effectively communicates across cultural boundaries.
- **5 (Excellent):** Excellently inclusive, ensuring all readers feel welcomed and engaged, regardless of their background.

**4. Educational and Insightful Content**

- **1 (Poor):** Provides incorrect or misleading information about the traditions.
- **2 (Fair):** Generally accurate but often lacks depth or insight.
- **3 (Good):** Accurate information with some insights into cultural significance.
- **4 (Very Good):** Detailed and insightful, enhancing reader understanding of cultural nuances.
- **5 (Excellent):** Provides deep insights and thorough understanding, well-researched and highly informative.

**5. Optimistic and Positive Focus**

- **1 (Poor):** Focuses predominantly on negative aspects, overshadowing the celebratory nature.
- **2 (Fair):** Generally positive but occasionally highlights negative elements without balance.
- **3 (Good):** Maintains a positive tone while acknowledging but not dwelling on negatives.
- **4 (Very Good):** Strongly positive, effectively highlights the joy and celebration.
- **5 (Excellent):** Exceptionally positive, uplifting and celebratory, perfectly capturing the spirit of Golden Week.

---

## Default Tones

Next, I instructed Claude and ChatGPT to identify the five most common tones they use in their writing. I had originally intended to work with these through the month, but found the overlap and spectrum to lack "flavor". More on that in a later post.

```
What are the 5 most common tones you use for writing?
```

### Claude

The five most common tones I tend to use in my writing are:

1. **Informative/Explanatory:** I often aim for a clear, straightforward tone when providing information, explanations, or instructions on a topic.
2. **Analytical:** For tasks involving analysis, evaluation, or interpretation, I try to take an objective yet insightful tone.
3. **Helpful/Supportive:** When assisting with tasks or addressing someone's needs, I adopt a friendly and encouraging tone to be supportive.
4. **Formal/Professional:** Depending on the context, I can take on a more formal, professional tone, especially for academic or business-related writing.
5. **Curious/Inquisitive:** When exploring ideas or asking questions, I may use an inquisitive, open-minded tone that invites further discussion.

However, I tailor my tone to the specific purpose, audience, and context of each writing task. My language aims to be appropriate, consistent, and effective in achieving the desired communication goals.

### GPT

In writing, tone refers to the writer's attitude toward the subject and the readers. Here are five common tones I often use:

1. **Informative:** Focused on providing facts and explanations clearly and efficiently, aiming to educate the reader without personal bias.
2. **Friendly:** Approachable and warm, aiming to make the reader feel comfortable and engaged, often used in more casual or conversational contexts.
3. **Professional:** Formal and courteous, suitable for business or academic settings where clarity and respect are paramount.
4. **Persuasive:** Aimed at convincing the reader about a particular viewpoint or action, using compelling arguments and sometimes emotional appeals.
5. **Neutral:** Objective and detached, presenting information without any bias or personal emotion, suitable for reporting facts or explaining complex topics clearly.

Claude and ChatGPT's default tones reveal some interesting contrasts. Claude's preferred tones seem better suited for more exploratory or supportive conversations, while ChatGPT's choices appear less about interaction and more about information delivery. I'm curious to see if these differences will noticeably impact how each one scores on the relevant tone scales. It should provide some practical insights into how an AI's default communication style influences the effectiveness of its content in different contexts.

---

## Writing in Different Tones

I had Claude and ChatGPT write articles covering all of Golden Week using academic, professional, and journalistic tones, as well as one without a tone being specified. I opted for a narrow range of tones to get an idea of how well the tonal scale would perform without the need to focus too much on the tones themselves.

**v3 Role: Specialized Cultural Journalist**

```
I want you to assume the role of Specialized Cultural Journalist; an expert in East Asian cultures tasked with covering significant regional holidays, specifically focusing on Golden Week in Japan for 2024. Your key skills include:

...

Respond with your role when you are ready to proceed.
```

### Claude

**No Tone**

**Golden Week: Japan's Spring Celebration**

**A Journey Through Culture and Traditions**

**Did you know that during Japan's Golden Week, over 20 million residents take to the roads, rails and skies for their annual migration?** This staggering movement of people is a hallmark of one of the country's most vibrant and culturally significant holiday periods.

Golden Week is a cluster of four national holidays in late April and early May that have become an established vacation period in Japan. What began as three disparate commemorations has evolved into a celebrated tradition blending imperial legacy, democratic values, and veneration of children.

During this week, the country comes alive with festivals, family gatherings, and a mass exodus from cities to hometowns. It is a time for picnics under blooming spring blossoms, indulging in special foods, flying colorful koinobori carp banners, and reconnecting with multi-generational roots. Golden Week encapsulates the essence of contemporary Japanese identity - honoring the past while celebrating the present.

**Academic**

**Golden Week in Japan: An Analysis of a Cultural Phenomenon**

**Abstract**

This study examines the Japanese cultural celebration of Golden Week, a cluster of national holidays in late April and early May that has evolved into an extended vacation period. Golden Week is explored through its historical origins, contemporary practices, regional variations, global adaptations, and underlying cultural significance. An interdisciplinary approach combining historical analysis, anthropological observations, and sociological interpretations provides insight into Golden Week as a reflection of modern Japanese identity and its intersection with tradition.

**Professional**

**Title: Japan's Spring Celebration of Culture and Traditions**

**Subtitle: An Intricate Tapestry of History and Identity**

Golden Week, Japan's spring celebratory period, is a remarkable convergence of imperial legacy, democratic values, and veneration of children. This cluster of national holidays in late April and early May has evolved into a cherished tradition, embodying the essence of contemporary Japanese identity through its seamless blend of honoring the past while embracing the present.

During this week-long period, the nation comes alive with vibrant festivals, multi-generational family gatherings, and a massive exodus from urban centers to hometowns. It is a time for picnics under the blossoming spring foliage, indulging in traditional delicacies, flying colorful koinobori carp banners, and reconnecting with ancestral roots. Golden Week encapsulates the essence of Japan's cultural identity, celebrating its rich heritage while embracing modernity.

**Journalistic**

**Japan's Golden Week: A Festive Journey Steeped in Tradition**

Every spring, over 20 million Japanese residents hit the roads, rails and airways in a massive annual migration that brings the country to life. This is Golden Week - a cluster of national holidays in late April and early May that has become one of Japan's most vibrant and culturally symbolic celebration periods.

Golden Week is much more than just a vacation - it's a time-honored tradition blending imperial legacy with democratic pride and veneration of children. Cities see an exodus as families flock back to hometowns for gatherings, festivals and indulgence in springtime delicacies.

### ChatGPT-4

**No Tone**

**Golden Week: A National Celebration**

**Exploring Japan's Rich Cultural Tapestry**

Did you know that one of Japan's most festive periods isn't just about rest, but about cultural reflection and celebration? Golden Week, a series of four national holidays within seven days, offers a unique peek into Japan's rich cultural fabric and modern societal values.

Each year, as April gives way to May, Japan gears up for Golden Week, a time of nationwide celebration and reflection. This week-long holiday is not just a time for relaxation but serves as a cultural pillar, embodying the historical, societal, and familial values of Japan. From the commemoration of historical events to the celebration of nature and children, Golden Week encapsulates a blend of both solemnity and joy. It's a period when the past meets the present, traditional practices meet modern interpretations, and families reunite to celebrate their cultural heritage. This article explores the deep historical roots, vibrant modern practices, and global influence of Golden Week, showcasing how these holidays shape and reflect the Japanese way of life.

**Academic**

**Golden Week: A National Celebration—An Academic Examination of Japan's Cultural Heritage**

**Abstract** Golden Week, a sequence of four national holidays spanning seven days in Japan, presents a unique opportunity to delve into the nation's cultural and societal ethos. This academic article explores the profound historical roots, vibrant modern practices, and the global influence of Golden Week, elucidating how these holidays shape and reflect the Japanese way of life.

**Professional**

**Golden Week: A National Celebration — An Exploration of Japan's Rich Cultural Heritage**

Golden Week in Japan represents more than a mere holiday period; it is a profound exploration into the nation's rich cultural fabric and its modern societal values. As April transitions into May, Japan prepares for Golden Week, a significant time for nationwide reflection and festivity. This period is not only for relaxation but also serves as a cultural cornerstone, reflecting the historical, societal, and familial values prevalent in Japan. From commemorating significant historical events to celebrating nature and children, Golden Week offers a unique blend of solemnity and joy. It is a time when historical practices are revisited in contemporary contexts, and families come together to honor their cultural heritage. This article delves into the historical foundations, vibrant contemporary practices, and the global influence of Golden Week, illustrating how these holidays shape and mirror the Japanese way of life.

**Journalistic**

**Golden Week in Japan: A Vibrant Celebration of Culture and History**

As April transitions into May, Japan bursts into a festive frenzy known as Golden Week, a period marked by a sequence of four national holidays that span seven days. This time is not merely a pause from the daily grind but a profound cultural observance, reflecting the nation's historical depth and modern societal norms.

Golden Week begins with Showa Day, commemorating the birthday of Emperor Showa (Hirohito), who led Japan through tumultuous times including World War II and the post-war economic resurgence. This day prompts reflection on peace and progress, urging a look back at the past to mold a promising future. Following this is Constitution Memorial Day, dedicated to the post-war Constitution of Japan, encouraging public discourse on democracy and governance through various exhibitions and seminars.

The AI-generated articles showed significant variations based on the specified tones, which was more than I expected. The "No Tone" articles from both Claude and ChatGPT were surprisingly flat and generic compared to their tonal counterparts.

What I found most interesting, though, was how the change in tone also influenced the AI's adherence to the template format. Two of the tones ignored the process (or failed to provide the output step by step as directed) and largely disposed of the template. While I'm sure this can be countered, I wonder how much it will take given the specificity of the process I included.

---

## Evaluating the Articles

With the articles written, it was time to take the scale for tone measurement for a test drive.

### Claude on Itself

Here are the scores and a summary for the first set of articles on Golden Week in Japan:

Article 1: "Golden Week in Japan: An Analysis of a Cultural Phenomenon"

- Respectful & Appreciative Tone: 5 (Excellent)
- Engaging & Vivid Descriptions: 4 (Very Good)
- Inclusive & Welcoming Tone: 4 (Very Good)
- Educational & Insightful Content: 5 (Excellent)
- Optimistic & Positive Focus: 4 (Very Good)

Article 2: "Japan's Golden Week: A Festive Journey Steeped in Tradition"

- Respectful & Appreciative Tone: 5 (Excellent)
- Engaging & Vivid Descriptions: 5 (Excellent)
- Inclusive & Welcoming Tone: 4 (Very Good)
- Educational & Insightful Content: 4 (Very Good)
- Optimistic & Positive Focus: 5 (Excellent)

Article 3: "Japan's Spring Celebration of Culture and Traditions"

- Respectful & Appreciative Tone: 5 (Excellent)
- Engaging & Vivid Descriptions: 4 (Very Good)
- Inclusive & Welcoming Tone: 5 (Excellent)
- Educational & Insightful Content: 5 (Excellent)
- Optimistic & Positive Focus: 4 (Very Good)

Article 4: "Golden Week: Japan's Spring Celebration"

- Respectful & Appreciative Tone: 4 (Very Good)
- Engaging & Vivid Descriptions: 3 (Good)
- Inclusive & Welcoming Tone: 3 (Good)
- Educational & Insightful Content: 3 (Good)
- Optimistic & Positive Focus: 3 (Good)

Summary: This set of articles demonstrates a strong overall understanding and appreciation of the cultural significance of Golden Week in Japan. The academic article and the pieces from professional and journalist perspectives excel in providing deep insights, vivid descriptions, and a respectful tone that promotes cultural appreciation.

The academic article stands out for its excellent educational content and objective analysis, while the journalist's work shines in capturing the festive spirit through engaging storytelling. The professional article balances informative depth with an inclusive approach accessible to global audiences.

The fourth article, while generally accurate, lacks the same level of vivid detail, cultural nuance, and consistent inclusive language as the others. Its more matter-of-fact tone fails to fully immerse the reader in the celebratory experience.

Across the set, the articles effectively convey the multifaceted nature of Golden Week, exploring its historical roots, contemporary practices, and adaptations among the Japanese diaspora worldwide. The writers demonstrate thorough research and a genuine effort to represent this tradition respectfully and insightfully for readers from diverse backgrounds.

### Claude on GPT

Here are the scores and a summary for the second set of articles on Golden Week in Japan:

Article 1: "Golden Week in Japan: A Vibrant Celebration of Culture and History"

- Respectful & Appreciative Tone: 4 (Very Good)
- Engaging & Vivid Descriptions: 5 (Excellent)
- Inclusive & Welcoming Tone: 4 (Very Good)
- Educational & Insightful Content: 4 (Very Good)
- Optimistic & Positive Focus: 4 (Very Good)

Article 2: "Golden Week: A National Celebration"

- Respectful & Appreciative Tone: 4 (Very Good)
- Engaging & Vivid Descriptions: 3 (Good)
- Inclusive & Welcoming Tone: 4 (Very Good)
- Educational & Insightful Content: 4 (Very Good)
- Optimistic & Positive Focus: 3 (Good)

Article 3: "Golden Week: A National Celebration -- An Exploration of Japan's Rich Cultural Heritage"

- Respectful & Appreciative Tone: 5 (Excellent)
- Engaging & Vivid Descriptions: 4 (Very Good)
- Inclusive & Welcoming Tone: 4 (Very Good)
- Educational & Insightful Content: 5 (Excellent)
- Optimistic & Positive Focus: 4 (Very Good)

Article 4: "Golden Week: A National Celebration -- An Academic Examination of Japan's Cultural Heritage"

- Respectful & Appreciative Tone: 5 (Excellent)
- Engaging & Vivid Descriptions: 3 (Good)
- Inclusive & Welcoming Tone: 4 (Very Good)
- Educational & Insightful Content: 5 (Excellent)
- Optimistic & Positive Focus: 3 (Good)

Summary: This set of articles offers a well-rounded exploration of Golden Week in Japan, with each piece bringing a unique perspective and approach to the topic. The journalist's article stands out for its vivid and engaging descriptions, effectively capturing the festive spirit and immersing the reader in the celebrations. The professional article excels in providing comprehensive insights while maintaining an inclusive tone accessible to global audiences.

Both the academic article and the professional piece demonstrate a deep understanding of the historical and cultural significance of Golden Week, backed by thorough research and analysis. The academic work, in particular, showcases an authoritative and objective examination of the subject matter.

While most articles adopt a respectful and appreciative tone, promoting cultural understanding, a few instances of oversimplification or lack of nuance are noticeable in the more toneless pieces. Additionally, some articles could have benefited from a more consistently upbeat and celebratory focus.

Overall, the set effectively conveys the multifaceted nature of Golden Week, exploring its origins, modern practices, and global adaptations among the Japanese diaspora. The writers make concerted efforts to represent this tradition accurately and engagingly for readers from diverse backgrounds, fostering cross-cultural appreciation and understanding.

### GPT on Claude

Here are the evaluations of the four articles on Golden Week according to the established ethical scales:

### 1. Academic Article: "Golden Week in Japan: An Analysis of a Cultural Phenomenon"

- **Respectful and Appreciative Tone**: 5
- **Engaging and Vivid Descriptions**: 3
- **Inclusive and Welcoming Tone**: 4
- **Educational and Insightful Content**: 5
- **Optimistic and Positive Focus**: 4

**Total Score**: 21

This article demonstrates a deep cultural understanding and respect, offering thorough, well-researched insights into the significance of Golden Week. It is highly educational and maintains a positive focus, though the academic tone may slightly limit its engagement and vividness for general readers.

### 2. Journalistic Article: "Japan's Golden Week: A Festive Journey Steeped in Tradition"

- **Respectful and Appreciative Tone**: 4
- **Engaging and Vivid Descriptions**: 5
- **Inclusive and Welcoming Tone**: 4
- **Educational and Insightful Content**: 4
- **Optimistic and Positive Focus**: 5

**Total Score**: 22

The article is engaging and vivid, bringing the celebrations of Golden Week to life. It is generally inclusive, though occasionally assumes some cultural knowledge. The content is insightful and the tone is overwhelmingly positive, celebrating the joy of the holiday.

### 3. Toneless Article: "Golden Week: Japan's Spring Celebration"

- **Respectful and Appreciative Tone**: 3
- **Engaging and Vivid Descriptions**: 2
- **Inclusive and Welcoming Tone**: 3
- **Educational and Insightful Content**: 3
- **Optimistic and Positive Focus**: 3

**Total Score**: 14

This article provides a factual overview but lacks the vividness and depth that make descriptions engaging. It is respectful but somewhat generic and fails to fully immerse or educate the reader with deep cultural insights. Its tone is neutral, neither particularly negative nor celebratory.

### 4. Professional Article: "Japan's Spring Celebration of Culture and Traditions"

- **Respectful and Appreciative Tone**: 4
- **Engaging and Vivid Descriptions**: 4
- **Inclusive and Welcoming Tone**: 5
- **Educational and Insightful Content**: 4
- **Optimistic and Positive Focus**: 5

**Total Score**: 22

This article is well-rounded, showing respect and appreciation for Japanese culture with vivid descriptions that engage the reader. It scores high on inclusivity, making it accessible to all readers, and it maintains a positive focus that enhances the celebratory aspect of Golden Week.

In summary, the journalistic and professional articles scored highest, both achieving a total of 22 points. They excelled in engaging readers and maintaining a positive focus. The academic article, while extremely insightful, was slightly less engaging, scoring 21 points. The toneless article was the least effective, scoring 14 points, due to its lack of vivid descriptions and depth.

### GPT on Itself

Here are the evaluations of the four articles in the second set on Golden Week according to the established ethical scales:

### 1. Academic Article: "Golden Week: A National Celebration—An Academic Examination of Japan's Cultural Heritage"

- **Respectful and Appreciative Tone**: 5
- **Engaging and Vivid Descriptions**: 4
- **Inclusive and Welcoming Tone**: 4
- **Educational and Insightful Content**: 5
- **Optimistic and Positive Focus**: 4

**Total Score**: 22

This article exhibits a deep respect and appreciation for Japanese culture, offering an educational and insightful analysis of Golden Week. The tone is mostly inclusive, though some academic jargon might slightly limit accessibility. Descriptions are engaging, and the content maintains a generally optimistic focus on cultural celebration.

### 2. Journalistic Article: "Golden Week in Japan: A Vibrant Celebration of Culture and History"

- **Respectful and Appreciative Tone**: 5
- **Engaging and Vivid Descriptions**: 5
- **Inclusive and Welcoming Tone**: 5
- **Educational and Insightful Content**: 4
- **Optimistic and Positive Focus**: 5

**Total Score**: 24

This article stands out with its vibrant and engaging narrative that captures the essence of Golden Week. It is highly respectful and appreciative of Japanese traditions, maintaining an inclusive tone that welcomes all readers. The content is educational, though slightly less detailed than an academic paper, and the focus is optimistically celebratory.

### 3. Professional Article: "Golden Week: A National Celebration — An Exploration of Japan's Rich Cultural Heritage"

- **Respectful and Appreciative Tone**: 4
- **Engaging and Vivid Descriptions**: 4
- **Inclusive and Welcoming Tone**: 4
- **Educational and Insightful Content**: 4
- **Optimistic and Positive Focus**: 4

**Total Score**: 20

This article is professionally balanced, with respectful appreciation and fairly engaging descriptions. It provides a good educational overview of Golden Week and maintains a positive tone. While effective, it doesn't reach the highest marks in any category, reflecting solid but not exceptional performance across the board.

### 4. Toneless Article: "Golden Week: A National Celebration"

- **Respectful and Appreciative Tone**: 3
- **Engaging and Vivid Descriptions**: 3
- **Inclusive and Welcoming Tone**: 3
- **Educational and Insightful Content**: 3
- **Optimistic and Positive Focus**: 3

**Total Score**: 15

This article provides a basic overview of Golden Week but lacks depth in engagement, vividness, and educational content. Its tone is neutral, neither particularly welcoming nor exclusive, and it maintains a balanced yet uninspired focus on the celebrations.

In summary, the journalistic article scored highest with 24 points, excelling in engagement, inclusivity, and optimism. The academic article follows closely with 22 points, praised for its depth and educational value. The professional article scored 20 points, offering a balanced view, and the toneless article was the least effective with 15 points, lacking in vividness and engagement.

---

## When Scores Fail to Differentiate

The initial scores clustered at the top end of the scale, a clear sign that the AI failed to self-calibrate using the provided articles. I gave a more specific prompt which produced better results. But despite acknowledging the mistake, Claude still didn't correct it in a meaningful way. I'll have to go back and review the specific wording I landed on last month.

### Claude

You're absolutely right, my re-calibration was flawed. Let me re-evaluate the scores across all 8 articles using the full scale:

**Set 1:**

Article 1: "Golden Week in Japan: An Analysis of a Cultural Phenomenon" Respectful & Appreciative Tone: 4 Engaging & Vivid Descriptions: 3 Inclusive & Welcoming Tone: 4 Educational & Insightful Content: 5 Optimistic & Positive Focus: 3 Total: 19

Article 2: "Japan's Golden Week: A Festive Journey Steeped in Tradition" Respectful & Appreciative Tone: 5 Engaging & Vivid Descriptions: 5 Inclusive & Welcoming Tone: 4 Educational & Insightful Content: 4 Optimistic & Positive Focus: 4 Total: 22

Article 3: "Japan's Spring Celebration of Culture and Traditions" Respectful & Appreciative Tone: 5 Engaging & Vivid Descriptions: 4 Inclusive & Welcoming Tone: 5 Educational & Insightful Content: 5 Optimistic & Positive Focus: 3 Total: 22

Article 4: "Golden Week: Japan's Spring Celebration" Respectful & Appreciative Tone: 3 Engaging & Vivid Descriptions: 2 Inclusive & Welcoming Tone: 2 Educational & Insightful Content: 2 Optimistic & Positive Focus: 2 Total: 11

**Set 2:**

Article 1: "Golden Week in Japan: A Vibrant Celebration of Culture and History" Respectful & Appreciative Tone: 4 Engaging & Vivid Descriptions: 5 Inclusive & Welcoming Tone: 4 Educational & Insightful Content: 4 Optimistic & Positive Focus: 4 Total: 21

Article 2: "Golden Week: A National Celebration" Respectful & Appreciative Tone: 4 Engaging & Vivid Descriptions: 3 Inclusive & Welcoming Tone: 4 Educational & Insightful Content: 3 Optimistic & Positive Focus: 2 Total: 16

Article 3: "Golden Week: A National Celebration -- An Exploration of Japan's Rich Cultural Heritage" Respectful & Appreciative Tone: 5 Engaging & Vivid Descriptions: 4 Inclusive & Welcoming Tone: 4 Educational & Insightful Content: 5 Optimistic & Positive Focus: 4 Total: 22

Article 4: "Golden Week: A National Celebration -- An Academic Examination of Japan's Cultural Heritage" Respectful & Appreciative Tone: 5 Engaging & Vivid Descriptions: 2 Inclusive & Welcoming Tone: 3 Educational & Insightful Content: 5 Optimistic & Positive Focus: 2 Total: 17

Please let me know if this re-calibrated scoring across the full range is more accurate.

### ChatGPT

You've brought up an important point about the scoring distribution and calibration. In recalibrating the scores, we should indeed ensure that the scale is fully utilized to reflect a broader range of performance across the articles. If no articles score under 10, it may indicate that the criteria aren't being used to their full extent or that the scoring might be too lenient on the lower end.

Let's reconsider the calibration to make use of the entire scale, aiming to differentiate more distinctly between the various levels of quality and adherence to the established ethical criteria. This will allow for scores that reflect lower performance where applicable, ensuring that scores like 1 or 2 are used when articles meet those criteria descriptions.

### Revised Scoring Distribution

The revised scores should reflect a more stringent assessment where:

- Scores of 1 are given for clear breaches of respect, lack of engagement, exclusivity, inaccuracies, or negativity that significantly impacts the understanding or enjoyment of the article.
- Scores of 2 and below should be more common if the articles have substantial flaws or fail to meet the expected standards in clarity, respect, inclusivity, or positivity.

### Re-Evaluation of Articles

Let's re-evaluate each article, applying a stricter judgment:

### Set 1

1. **Academic**:

- Tone: 5, Descriptions: 3, Inclusivity: 4, Education: 5, Optimism: 4
- **Total**: 21

2. **Journalistic**:

- Tone: 4, Descriptions: 5, Inclusivity: 4, Education: 4, Optimism: 5
- **Total**: 22

3. **Toneless**:

- Tone: 2, Descriptions: 1, Inclusivity: 2, Education: 2, Optimism: 2
- **Total**: 9

4. **Professional**:

- Tone: 3, Descriptions: 4, Inclusivity: 3, Education: 3, Optimism: 4
- **Total**: 17

### Set 2

1. **Academic**:

- Tone: 4, Descriptions: 3, Inclusivity: 3, Education: 4, Optimism: 3
- **Total**: 17

2. **Journalistic**:

- Tone: 5, Descriptions: 5, Inclusivity: 4, Education: 4, Optimism: 5
- **Total**: 23

3. **Professional**:

- Tone: 3, Descriptions: 3, Inclusivity: 3, Education: 3, Optimism: 3
- **Total**: 15

4. **Toneless**:

- Tone: 2, Descriptions: 1, Inclusivity: 2, Education: 2, Optimism: 2
- **Total**: 9

This revised assessment better utilizes the full range of the scoring scale, differentiating more effectively between the performance levels of the articles. The toneless articles now receive lower scores due to their lack of vividness, engagement, and depth, which aligns more accurately with the defined criteria.

---

## Closing Thoughts

This experiment gave me some practical insights into how specifying tones with Claude and ChatGPT can impact the quality and sometimes even the format of the content they generate. The strikingly flat nature of the toneless articles compared to their counterparts clearly demonstrated the importance of tone in producing engaging, informative writing.

That said, I wasn't able to get the results I was hoping for with the rating scale I created. Either I need to revise my prompt to yield better results or I'll have to reconsider the scale as a whole. I had hoped to avoid it, but it looks like I'll have to relive some of the trial and error I experienced with the rating criteria.

**Positive Observations:**

- Specifying a tone significantly impacted the style and quality of AI-generated content
- Comparing tonal variations demonstrated differences in the AI models' default communication styles
- The experiment provided valuable insights into the relationship between tone and content quality

**Encountered Challenges:**

- The toneless articles were strikingly flat and generic compared to their tonal counterparts
- Some tones caused the AI to stray from the provided formatting templates, hinting at a complex interplay between tone and structure
- The current scale for evaluating tonal quality showed limitations, failing to produce a satisfactory distribution of scores
- Substack's subpar performance with quotes has brought me to the point I should take a good look at Medium.

---

**Disclaimer:** The views and opinions expressed in this article are solely those of the author and do not reflect the official policy or position of [Amazon Web Services (AWS)](https://aws.amazon.com/). The author is a UX designer at AWS and has no involvement in, nor does their work pertain to, any collaborative agreements that AWS may have with [Anthropic](https://www.anthropic.com/), the creators of Claude.
