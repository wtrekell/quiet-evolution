# Claude Design Preview

## Anthropic's new design tool ate my chatbot

![A stylized white graphic of the Claude bug character with two rectangular eyes, centered against a solid dark blue-grey background.](260415-claude-design.png) Artwork created using Figma, Flux.1D, and my reMarkable

Anthropic’s new design research preview turned my Figma file into a working system and a downloadable prototype. It also mangled my logo no matter how many times I corrected it, couldn’t find the fonts it was missing, and let me spend real money finding its limits.

During onboarding it reads your codebase and design files and builds a design system, so everything after that comes out in your colors, type, and components and Claude creates the draft version. Then you refine through conversation, inline comments, direct edits, or sliders it generates for you.

## The brand identity

My brand identity comes down to four foundational pieces: a color palette, a type pairing, a brandmark, and a wordmark. Those are the elements a tool that rebuilds your brand has to get right. It got every one at least partly wrong. Cleaning them up took more rounds than everything else in the file combined.

### The color palette

My file explicitly names colors by their role: primary, secondary, and accent. The tool merged secondary and accent into one bucket of five and invented its own color names instead of using mine and created “fog,” which doesn’t exist in my system. Pacific Teal landed as a primary and Cedar as an accent, so it wasn’t all lost. Some of the mess was mine, I had left a stray purplish color in the file that shouldn’t have been there.

![Primary color palette swatches for Pacific Teal, Sage, Fog, Cream, and Ink.](img/fog.png)

![Accent color palette swatches for Pacific Light, Thistle, Cedar, Sun, and Pop Magenta.](img/mask.png)

I use magenta as a background when I’m working with masks. It’s a bright signal that’s impossible to miss. When I still see magenta, I know I’m not done. The file even labels that color “mask.” But the tool filed it in the palette as a brand color anyway. It couldn’t tell a marker from a swatch, even with the label right there.

### The missing fonts

My system uses two fonts. Both are open source and available on GitHub. The tool noticed it didn’t have them and stopped, telling me it was missing those fonts rather than running a basic search for files that are readily available. Once I found them and handed them over, it used them without complaint.

A tool that reads your design files during onboarding, that lives inside a company whose other products search and fetch constantly, declined to look up two files it knew were missing. In this context, on this task, it treated “I don’t have that” as a stopping point instead of a starting one. Worth watching whether that changes, because the difference between a tool that stops and a one that looks for what it needs is the differentiator between tool and collaborator.

### The brandmark

My brandmark is a little chat-bubble robot built from a Q monogram, with the E as his sidekick. The first rendering was better than I expected at the shape level and wrong in the details. The corrections went in circles for a while, and every circle came back to a mask. I’d point at what was wrong, it would reprocess, and it’d get closer.

![Five logo mark variations comparing q-bot icon details on light and dark backgrounds.](img/the-tongue.png)

> **Me: **The brand mark is missing mask on the descender of the Q and the mask of the middle arm of the E is wrong.
>
> **Claude:** Let me re-examine the Figma reference carefully to understand the Q descender mask and the middle E arm.

The session chat shows you how much work the tool did to get there. When it finally worked through the Q, its notes traced the masks for the “drip: and “hook”…

> **Claude: **Q descender: the tongue has a rounded top-right corner (curves inward toward the Q frame) and a flat top-left edge that continues the Q’s inner wall. AND there’s a masked cut at the very top — a small inner shape hollowed out (appears to be a tiny rectangular notch at the top of the tongue, creating the “mouth drip” effect). Actually looking again: the top of the tongue reads as if it’s a rounded-rect stroke with the inside slightly visible = the top shows a small arc shape.

> **Claude: **E middle arm: Currently I have a rectangle with rounded right corners. In the reference, the middle arm is much shorter and notched — it’s a mini “hook” shape, not a plain bar. Looking closely: it starts from the spine, juts right, and has a rounded right end. The LEFT side is also shorter than the outer arms — it doesn’t span the full spine width.
>
> ![Quiet Evolution speech bubble logo with q-bot and letter E.](img/logo.png)

Once I told it the result was off, it could reason through the construction in detail. What it couldn’t do was see, on its own, that the shape it rendered didn’t match the shape in the file. Fluent in the terms, quick to correct once you point it out, but unable to see what a practiced eye catches at a glance.

### The wordmark

The wordmark is where the missing fonts mattered most. A wordmark is type set once and frozen, so when a face that isn’t yours renders, you notice immediately. “Quiet” came out first in italics, in a different weight, in a weird spot.

Once the tool had the real

![Quiet Evolution brand lockups showing horizontal logo and wordmark layouts on light and dark backgrounds.](img/workdmark.png)

fonts and recognized the letterform masks, the mark and the wordmark settled into a lockup that looked close. The spacing wasn’t exactly right, but for a down-and-dirty prototype, it was better than you’d expect.

## Burning tokens

Somewhere in the logo rounds I noticed I was burning tokens, and noticing changed how I worked. I’d been running several fixes in parallel, going down a list saying fix this, and this, and that, then back to the top to wait. That’s a good way to work and a fast way to spend.

The tokens were free at first, part of the preview, so it was fine to burn them. Then they ran out. I kept going and paid the overage out of pocket.

The product’s pitch is that it gives designers room to explore widely, because normally you have to ration exploration for lack of time. But the rationing didn’t go away. It just moved. Instead of rationing exploration against the clock, I was rationing it against a token budget, and I could feel the budget the way you feel a taxi meter. There were fixes I skipped purely because I didn’t want to spend the tokens to chase them. That’s a real constraint on a tool whose main promise is that you’ll stop holding back.

## The prototype

Once the system reached a state I could live with, I gave it the spec for a small app I use as a running example in another project and asked it to build a prototype. It returned a long list of directions to explore, which was a nice start. Some of that range was probably driven by what the tool wanted to show off rather than my prompt, but the breadth was useful.

![Desktop screenshot of the SketchSpark web app displaying a four-option UI design results view alongside an AI chat interface and a floating style tweaks panel.](img/prototype.png)

Then I switched the start screen to dark mode and the accessibility went straight down the drain. The major text elements had contrast problems, and the links and titles were hard to read.

The generative settings panel mostly held up, but several secondary elements didn’t. It’s the kind of thing a designer catches in the first few seconds, yet Claude was ready to ship it anyway.

Fixing it is where the pen tool showed promise. I circled the elements I wanted to address, left a comment on the links that were failing, and it acted on exactly those. Mark up the screen, leave a note, watch it change. Even setting aside the current state of the product, that interaction is solid.

The prototype did well for something that isn’t even a V1. It didn’t match Claude Code at the pure build, but it wasn’t trying to.

### The handoff to Claude Code

At the end, I downloaded the prototype as a standalone HTML file. It works offline with no external dependencies, fonts and resources inlined. It also gave me a predefined link to hand to Claude Code when I’m ready to build for real, which is the handoff the launch promised and the part that felt most finished.

## Claude Design, unmasked

The rough edges ran from a brandmark it never quite nailed to contrast it broke in dark mode. And the token meter slapped a price tag on the kind of open-ended exploration the product is built to encourage.

Despite the issues, it’s amazing what it was able to do, regardless of the issues. It read a real Figma file, assembled most of a design system, got my brandmark close after enough corrections, took feedback from a pen tool the way a colleague would, and returned a working prototype with a clean path to code. For a research preview, that’s a solid foundation to build on while the rest gets fixed.

What stuck with me is how it kept missing the masks. The clever parts came easily, while the core elements of the brand (color roles, typography, the mark itself) are where it stumbled. Those are the pieces it couldn’t afford to get wrong.

\~ William
