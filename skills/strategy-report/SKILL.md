---
name: strategy-report
description: >-
  Produce a publication-grade strategy report as a Word document: a monochrome
  business-school-case look (or a brand colour), formal prose, verified sourcing and
  print-safe exhibits. Use whenever the user wants a polished written document backed by
  real research: a report, case study, strategy note, executive summary, company or
  market deep-dive, competitive analysis, investment or strategy memo, briefing or white
  paper, even if they do not say "report" (e.g. "make this look like an HBS or McKinsey
  doc", "turn this research into a proper write-up for my partner", "deep-dive on the X
  market", "compare these two and make it look good"). You write the report in Markdown;
  one command turns it into a .docx with numbered exhibits, 13 chart types, KPI strips,
  callouts, real footnotes and a check of every reference and source. Covers the whole
  job: research and verification, argument, prose, exhibits, build and page QA.
---

# strategy-report

## The standard

A Word document that **looks like a business-school case, reads like a good essay and is sourced like equity research.** A partner or client can be handed it and it lands as credible and useful, not as a slide dump or a brochure.

Three ideas hold it together:

1. **A document is an argument, sourced and shown.** Every section advances one claim, every exhibit proves a claim at a glance, every number traces to a source. Cut whatever isn't pulling its weight.
2. **Restraint reads as authority.** Monochrome, serif, dense, formal.
3. **Say only what is true, and only what the reader needs.** No marketing language, no internal scaffolding on the page.

## Workflow

### 1. Scope (briefly)
Settle only what changes the output: audience, length, paper (Letter or A4), and colour (monochrome unless asked; a brand colour is one `theme:` line). Then proceed; don't over-interview.

### 2. Research and verify
Read `references/writing-and-research.md`. In short: primary sources first; check every load-bearing number against a second source; tell guidance from audited results and forecasts from history; hunt for one-off items, M&A effects and scope mismatches; flag what you can't confirm instead of asserting it. Keep a running source list. For a heavy report, fan out parallel research agents and then an adversarial fact-checker, and keep the writing yourself.

### 3. Structure the argument
A governing thought, then a few MECE sections with declarative titles. Decide the exhibits early, one per claim that is better seen than read, and pick each chart by the shape of its claim (below). For an executive summary, plan a KPI strip under the abstract and at most one pull-quote.

### 4. Write the report in Markdown
Start from `python3 <skill-dir>/scripts/report.py new report.md` (or copy `examples/demo.md`). The syntax is in `references/syntax.md`; the essentials:

- Front matter sets `title`, `short_title`, `label`, `date`, `firm`, `theme`, `paper`.
- `## Section`, paragraphs, lists, `[^note]` footnotes: ordinary Markdown.
- Charts are fenced blocks: ` ```chart dumbbell ` with `title:`, `id:`, `series:`, `unit:` lines and `label | a | b` rows. `report.py charts <type>` prints the columns and an example for any type.
- Tables take a `Table: caption {#id}` line above them; a `Source: ...` line after any exhibit becomes its source note.
- Refer to exhibits as `@id`. The build turns it into "Exhibit 3" and renumbers everything if sections move.
- ` ```kpi `, ` ```swot `, `> [!NOTE] Title` (callout) and a plain `>` quote (pull-quote) are the executive components.

### 5. Build and check
```bash
python3 <skill-dir>/scripts/report.py report.md --preview
```
This checks the file (references, sources, footnotes, captions), writes `report.docx`, a PDF, and `report.preview.png`, one image with every page on it. Fix every error and warning the checker prints. If `import docx` fails, `pip install python-docx matplotlib`, or run the same command with `uv run` in place of `python3`. `--preview` needs LibreOffice and poppler; without them, build the .docx and say the pages are unchecked.

### 6. Look at the pages (do not skip)
You can't judge a document from its source. Read `report.preview.png` for layout, then open single pages from `report.pages/` where something looks wrong. Run the QA checklist, fix, rebuild, look again.

## Writing rules

Full guidance and before/after rewrites are in `references/writing-and-research.md`. If the user has a style guide, theirs wins. The house defaults:

- **Formal, plain, measured.** The precise common word over the jargon one. Lead every paragraph with its claim.
- **No marketing voice and no scaffolding on the page**: the reader never sees "governing thought", "MECE" or method labels.
- **Frame accurately.** Test every sharp phrase against the facts; "contrasting", not "opposite", when things overlap.
- **Caveats go in footnotes**, not hedges in the prose.
- British spelling; commas, colons or parentheses instead of em and en dashes; "Assessment" for the closing section.

## Design rules

Full spec in `references/design-spec.md`. The engine applies all of it; you choose the content.

- Monochrome by default: ink, a few greys, white. Distinguish by tone, never hue. A `theme:` swaps in one brand colour for headings, table headers and the lead data series.
- Serif throughout. Masthead-and-title first page, no separate cover. Dense, justified body.
- Exhibits numbered in order, captioned above, sourced below, referred to in the text.
- Components used sparingly: one KPI strip, one pull-quote, one or two callouts. Over-used, they cheapen the page.

## Choosing exhibits

One chart, one point. Pick by the shape of the claim:

| The claim is about | Use |
|---|---|
| the gap between two groups across many items | `dumbbell` |
| movement or crossover between two dates | `slope` |
| a number projected forward | `fan` (base path in a scenario band, never a lone line) |
| a trend over several periods | `line` |
| one ratio a reader should feel | `icons` |
| how a total moved from A to B | `waterfall` |
| what a few groups are made of | `mix` |
| progress against a target | `bullet` |
| a ranking, or sizes side by side | `bar` (highlight the subjects with `| *`) |
| a few values over a few periods | `column` |
| two subjects on several measures of different scale | `compare` |
| position on attractiveness and strength | `nine_box` |
| a sequence of events | `timeline` |
| subjects against many dimensions | a table; `●●○` coverage dots or `[[4/5]]` scores |

If a chart needs a sentence to explain what it shows, the wrong chart was chosen.

## QA checklist (against the rendered pages)

- The checker prints no errors or warnings, or each remaining warning is deliberate.
- Title page: masthead aligned, title set, no page number, text starts on page 1, KPI strip even.
- Every exhibit proves its claim at a glance; labels don't collide; nothing runs past the margin.
- No heading stranded at the foot of a page, no large trapped white space (shorten a chart with `fig_height:` or move a paragraph).
- Prose: no marketing or scaffolding language, every framing accurate, caveats in footnotes.
- A closing note on sources and method; guidance and audited figures told apart.
- Deliver the `.docx` and the `.pdf`; delete `report.pages/` and the preview unless the user wants them.

## Files

- `scripts/report.py`: the engine (build, check, new, charts). `scripts/charts.py`: the chart catalogue.
- `references/syntax.md`: everything the Markdown can do.
- `references/design-spec.md`: palette, type, geometry and the exhibit catalogue.
- `references/writing-and-research.md`: voice, research method and the data traps to hunt for.
- `examples/demo.md`: every feature once. `assets/template.md`: the starter file.
