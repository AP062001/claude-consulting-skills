# strategy-report: the Markdown it reads

A report is one `.md` file. Ordinary Markdown does the prose; a few fenced blocks add the exhibits. `python3 scripts/report.py new report.md` writes a starter file, and `examples/demo.md` uses every feature once.

## Front matter

```yaml
---
title: "Subject A and Subject B: A Strategic Comparison"
short_title: Subject A and Subject B   # running header, pages 2+
label: Strategy Note                    # masthead, top right
date: July 2026
firm: Your Firm                         # masthead and header, top left
prepared_by: Prepared by the Strategy Team   # optional; defaults to "Prepared by <firm>"
subtitle: An optional line under the title
logo: logo.png                          # optional; greyscaled in the mono theme
theme: mono                             # mono, navy, forest, burgundy, teal, slate, or a hex like #0B6E4F
paper: letter                           # letter or a4
font: Georgia                           # any installed font
language: en-GB                         # optional; sets the spell-check language
exhibit_label: Exhibit                  # or Figure
smart_quotes: yes                       # curly quotes in the output
---
```

Everything is optional. Without a `title:`, the first `# Heading` becomes the title.

## Prose

| Write | Get |
|---|---|
| `## Section` | a section heading (Word's Heading 1, so the navigation pane and a table of contents work) |
| `### Sub-section`, `####` | Heading 2, Heading 3 |
| a paragraph | justified body text; first-line indent except after a heading or exhibit |
| `**bold**`, `*italic*`, `` `code` ``, `~~strike~~` | the same |
| `[text](https://...)` | a live hyperlink |
| `- item`, `1. item` (indent two spaces for a second level) | Word bullet and numbered lists; numbering restarts for each list |
| `[^name]` in the text, `[^name]: note text` anywhere | a real Word footnote, numbered in order of use |
| `\newpage` | a page break |
| `\@` | a literal @ (when it would otherwise look like a reference) |

## Exhibits and references

Every chart, and every table, image or SWOT that has a caption, becomes a numbered exhibit: a centred "Exhibit N" caption above, a grey source note below. Give it an id and refer to it as `@id`; the number is filled in at build time, so moving a section never breaks a reference.

```markdown
The gap is widest in Category 3 (@gap).
```

becomes "The gap is widest in Category 3 (Exhibit 2)." Writing "Exhibit 2" by hand also works, but the checker cannot keep it in step.

A paragraph that starts with `Source:` or `Note:` straight after an exhibit becomes that exhibit's source note.

### Charts

````markdown
```chart dumbbell
title: Growth by category, Group A against Group B
id: gap
series: Group A, Group B
unit: %
Category 1 | 6.5 | 17
Category 2 | 4 | -2
```

Source: Panel data, 2025.
````

`key: value` lines set the options; `|` lines are the data. A Markdown table works as the data too, and its header row names the series. End a row with `| *` to highlight it (bar, slope, nine_box). `width: 4.5` sets the width on the page in inches.

Instead of inline rows, set `data:` to load a UTF-8 comma-separated CSV file relative to
the report's Markdown file:

````markdown
```chart line
title: Revenue by segment
id: revenue
data: data/revenue.csv
```
````

For example, `data/revenue.csv` might contain:

```csv
Year,Group A,Group B
2024,2,3
2025,4,5
```

Use the same columns as the inline form. For chart types that infer series names, the optional
header supplies them when `series:` is omitted, just like an inline table. Do not combine a
`data:` file with inline rows. The checker reports a missing or unreadable file at the
`data:` line.

Run `python3 scripts/report.py charts` for every type with its columns and an example, or `charts <name>` for one. The types: `bar`, `column`, `line`, `compare`, `timeline`, `nine_box`, `dumbbell`, `slope`, `fan`, `icons`, `waterfall`, `mix`, `bullet`.

### Tables

```markdown
Table: Snapshot, latest fiscal year {#snapshot}

| | Subject A | Subject B |
|---|:-:|:-:|
| Revenue | $4.0bn | $0.9bn |

Source: company reports.
```

Dark header row, alternate row shading, first column bold, columns sized to their content, rows that never split across pages, a header that repeats on a new page. Alignment comes from the separator row (`:-:` centre, `-:` right). Without a `Table:` caption a table is not numbered.

Ratings: a cell of `[[3/5]]` renders as five squares, three filled. Cells made only of `●○` or `■□` get the filled marks in ink and the empty ones in light grey.

### Images

```markdown
![Caption for the exhibit](path/to/chart.png "Source: where it came from"){#id width=5}
```

Paths are relative to the `.md` file. An image with alt text is a numbered exhibit.

## Executive components

**KPI strip**: two to five headline figures, best placed under the abstract.

````markdown
```kpi
1 in 8 | customers use it weekly
$780m | annual market value
```
````

**Pull-quote**: a plain blockquote; a last line starting with `--` is the attribution. Use one per document.

```markdown
> One sentence that carries the central finding.
>
> -- The central finding
```

**Callout box**: a GitHub-style alert. The text after `[!NOTE]` is the box title (or make the first line `**bold**`). NOTE, TIP, IMPORTANT, WARNING and CAUTION all work. Use one or two per document.

```markdown
> [!NOTE] What to watch
> The one thing a busy reader must not miss.
```

**SWOT or any 2x2 grid**: titles on their own lines, points as `- ` items. Add `title:` to make it a numbered exhibit.

````markdown
```swot
Strengths
- Scale in the core market
Weaknesses
- Thin margins
Opportunities
- Adjacent segment
Threats
- New entrant
```
````

## The checker

`python3 scripts/report.py check report.md` (it also runs before every build) reports, with line numbers:

- an `@id` that matches no exhibit, and "Exhibit N" mentions beyond the last exhibit
- exhibits never referred to in the text, and exhibits with no source note
- footnotes used but not defined, or defined but not used
- a caption not next to a table or image, a chart option it doesn't recognise, a missing image
- style: more than one pull-quote, more than two callouts, a KPI strip outside 2 to 5 figures, em or en dashes

Errors stop the build; warnings don't, unless you pass `--strict`.
