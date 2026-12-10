# strategy-report design specification: HBS-academic report (extended)

The aim is a document indistinguishable in feel from a Harvard Business School case: monochrome, serif, dense, quietly authoritative. strategy-report keeps that discipline and adds a wider, still-monochrome exhibit repertoire plus three native "executive" components. `scripts/report.py` applies everything in this file; it is here so you know what the engine does and can judge the rendered pages against it. If a real case PDF is available, open it and calibrate against it.

Everything below is monochrome unless a brand colour is requested (section 10).

## Table of contents
1. Palette
2. Typography
3. Page geometry (US Letter)
4. The masthead-and-title first page
5. Running header and footer
6. Section headings and body
7. Native executive components (new)
8. Exhibits: conventions and the full catalogue (extended)
9. Tables
10. Brand colour (only if asked)

---

## 1. Palette (monochrome)

Distinguish elements by tone, not hue.

| Role | Hex |
|---|---|
| Ink (primary text, dark series, emphasis) | `#1A1A1A` |
| Dark (secondary text, axis labels, totals) | `#333333` |
| Mid grey (second data series, source notes) | `#666666` |
| Grey (muted labels) | `#808080` |
| Light grey (peers, empty marks, connectors) | `#C9C9C9` |
| Faint (zone tints, scenario bands) | `#E8E8E8` |
| Row tint (alternating table rows) | `#F4F4F4` |
| Rule (hairlines, gridlines) | `#BFBFBF` |
| Table header fill | `#2B2B2B` |
| White | `#FFFFFF` |

A two-series comparison is **ink vs. mid-grey**. A "highlight one among many" chart is **ink for the highlighted, light-grey for the rest**. Never more than this. To distinguish a filled from an open marker (dumbbell, slope), use a solid ink dot against a white dot with a mid-grey ring, not two greys.

## 2. Typography

- **One serif family throughout**: Georgia (universal, polished, dense).
- Sizes (Word half-point units in parentheses):
  - Title: ~19pt bold (38)
  - Section heading: ~13pt bold (26)
  - Sub-heading (bold italic): ~11pt (22)
  - Body: ~11pt (22)
  - Exhibit caption: ~9.5pt; "Exhibit N" bold, title italic (19)
  - Source note / footnote: ~8pt italic grey (15-16)
  - KPI big number: ~22pt bold (44); its label ~8pt grey (16)
  - Pull-quote: ~13pt italic dark (26)
- Hierarchy comes from **weight and size, never colour**.

## 3. Page geometry (US Letter)

- US Letter by default (`paper: letter`, 8.5 × 11 in) or A4 (`paper: a4`). Margins 1 in all round, bottom ~0.875 in. Content width 6.5 in on Letter, 6.27 in on A4; tables span it exactly.
- Body paragraphs: **justified**, first-line indent ~250, line ~254, space-after ~80. Dense, like a book.
- Charts embedded ~6.0 in wide; nine-box and slope narrower (~4.9 in) and centred.

## 4. The masthead-and-title first page

No separate cover. The first page is the title page *and* the start of the text.

Top to bottom: greyscale logo top-left (~1.7 in) with a right-aligned bold spaced-caps reference label (e.g. `STRATEGY NOTE` or `EXECUTIVE SUMMARY`); a right-aligned date line in spaced caps grey; a gap; the prepared-by line in spaced caps grey; the title in large bold serif; then the body begins immediately (the opening paragraph is the abstract, no heading). Set `titlePage: true` so the running header/footer and page number do not appear on page 1.

**Recommended for executive summaries:** immediately after the abstract, place a **KPI strip** (section 7) carrying the three to five headline figures, so the numbers land before the argument.

## 5. Running header and footer (pages 2+)

- **Header**: one line, spaced-caps grey, firm left and short title right (right tab stop at content width), thin bottom rule (`#BFBFBF`, size 4).
- **Footer**: thin top rule and a **centred page number** in grey serif.

## 6. Section headings and body

- Headings: bold serif, Title Case, ~13pt, kept with the next paragraph. They use Word's Heading styles, so the navigation pane and a table of contents work. No rule, no colour, no number (number only in a long document).
- Body: justified, first-line indent, minimal inter-paragraph space. The density is what makes it read as a considered argument rather than a deck in prose.

## 7. Native executive components

These are native Word constructs (not images), so they reflow and stay editable. Use each with restraint; over-used, they cheapen the page.

1. **KPI strip** (a ```` ```kpi ```` block): a borderless single row of two to five big-number callouts separated by thin vertical rules. Each cell is a large bold serif figure over a small grey label. Its home is directly under the abstract of an executive summary. Keep figures to a short token ("1 in 8", "£780m", "55m"); the label carries the unit and meaning. Do not exceed five; three or four reads best.
2. **Pull-quote** (a plain `>` blockquote): one set-off line with a thick ink left rule, in larger italic dark serif, with an optional spaced-caps attribution beneath. Use **once** per document, for the single sharpest sentence or the governing finding. Never for a statistic (that is the KPI strip's job) and never as decoration.
3. **Callout box** (`> [!NOTE] Title`): a lightly-filled (`#F4F4F4`) bordered cell with a thick ink left edge, a spaced-caps title, and a short body. Reserve for the one thing a busy reader must not miss: a definition, a material risk, a scope caveat, or the number that changes the decision. At most one or two per document.

## 8. Exhibits: conventions and the full catalogue (extended)

**Conventions**
- Reference inline by number: "…sits in the upper-middle tier (Exhibit 5)."
- Caption **above**, centred: bold `Exhibit N` + three spaces + italic title.
- Small grey **source note below**, centred.
- Number **in order of appearance**; re-check after moving sections.
- Charts are images (matplotlib); comparison/coverage/scorecard/SWOT and the three native components are Word tables.
- **Choose the exhibit for the claim, not for variety.** One chart, one point. If a chart needs a sentence to explain what it shows, the wrong chart was chosen.

**Catalogue** (all monochrome; `report.py charts` prints the columns and an example for each)

*Classics (carried over)*
1. **Snapshot table**: subjects × ~7-10 dimensions. Dark header, alternating row tint. Fastest orientation.
2. **Scale-adjusted comparison (`compare`)**: 2×2 small-multiple bars (revenue, margin, mix, leverage); ink vs. mid-grey. Strips out scale so it cannot masquerade as performance.
3. **Sorted ranking bar (`bar` with `sort: yes` and `| *` on the subjects)**: competitors by one metric; subjects in ink, peers in light grey; value at each bar end.
4. **GE-McKinsey nine-box (`nine_box`)**: attractiveness × strength; greyscale zone tints; bubbles sized by revenue.
5. **Timeline (`timeline`)**: events on a clean monochrome line, dates alternating above/below.
6. **Simple horizontal bars (`bar`)**: e.g. market size by scope; graded dark to light.

*Extended exhibits (each earns its place for a specific claim shape)*
7. **Dumbbell / connected-dot (`dumbbell`)**: the **gap** between two comparable groups across several rows (users vs. non-users, us vs. benchmark, before vs. after). The eye reads distance directly. Filled ink dot = first series, open ringed dot = second; light connector. Far cleaner than paired bars when the story *is* the gap. Sort by gap size.
8. **Slope graph (`slope`)**: **change between two periods** in level or rank across several items; crossing lines make reversals obvious (a rising cohort overtaking a falling one). Highlight the lines that carry the point in ink; mute the rest to light grey.
9. **Fan / scenario range (`fan`)**: a **forecast** shown as a base path in ink inside a faint bull/bear band. Use this instead of a single line for any projection; it shows honesty about uncertainty and is more persuasive than false precision.
10. **Icon array (`icons`)**: a **proportion** made concrete ("1 in 8 adults"): filled ink squares against light-grey remainder. Use for a single vivid ratio in the abstract or a section opener, not for many proportions at once.
11. **Waterfall / bridge (`waterfall`)**: the **decomposition of a change** (base to net, walking through the pluses and minuses). Increases in ink, decreases in hatched mid-grey, anchors in dark. Ideal for a spend or revenue bridge.
12. **100 percent composition (`mix`)**: the **mix** within each of a few groups, compared like-for-like. Greyscale segments, dark to light; label segments ≥ 8 percent inline.
13. **Bullet chart (`bullet`)**: **actual against target** with a qualitative band behind. Compact substitute for a gauge; good for a scorecard of progress against goals.

*Native tables (also exhibits)*
14. **Coverage table**: steps × players with `●●●`/`●●○`/`●○○` dots.
15. **Plus-and-minuses scorecard**: criteria × players with `■`/`□` five-square ratings plus an **Edge** column. State it maps where each is strong; it is not scored to a single winner.
16. **SWOT**: 2×2 with dark label bars, terse evidence-linked bullets.
17. **Conditions / "when X wins" table**: two columns contrasting the circumstances that favour each option; good for the Assessment.

**Picking the right new exhibit, quickly**
- Comparing two groups on many items, and the gap is the point → **dumbbell**.
- Two time points, and the *movement or crossover* is the point → **slope**.
- A number that runs into the future → **fan**.
- One ratio you want a reader to feel → **icon array**.
- "How did we get from A to B" → **waterfall**.
- "What is it made of" across a few groups → **stacked100**.
- "How are we doing against goal" → **bullet**.

## 9. Tables

- Full content width; the engine sizes each column to its longest cell.
- Header row: fill `#2B2B2B`, white bold; body rows alternate `#F4F4F4` / white.
- Borders: hairline `#BFBFBF`; cell margins ~60/120 for padding.
- No row splits across pages; the header row repeats on a new page; short tables stay on one page.
- Right-align or centre numbers consistently; left-align labels.

## 10. Brand colour (only when asked)

Set `theme:` in the front matter to a preset (`navy`, `forest`, `burgundy`, `teal`, `slate`) or any hex colour. The structure stays; the one brand colour goes on headings, table headers, KPI numbers, the pull-quote and callout rules, and the lead data series in every chart, while comparison series stay grey and body text stays near-black. Keep it to that one colour. The monochrome academic style is the default; use a brand colour only when the document is client-facing and house-branded.
