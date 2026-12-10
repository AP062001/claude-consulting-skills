# Consulting skills for Claude Code

[![test](https://github.com/AP062001/claude-consulting-skills/actions/workflows/test.yml/badge.svg)](https://github.com/AP062001/claude-consulting-skills/actions/workflows/test.yml)

I built these skills for my own work in strategy consulting and at business school, where a document has to survive a partner's or a professor's red pen. They make Claude Code produce the documents that kind of work runs on. I'm opening them up so other people can use them, break them and add their own.

The first one is `strategy-report`. You, or Claude, write the report in Markdown, and one command turns it into a Word document that reads like a business-school case: numbered exhibits, print-safe charts, a KPI strip, real footnotes, and a check that every exhibit is referenced and sourced. Analyst writing, decks and business cases come next.

<p>
  <img src="docs/example-report-p1.png" width="32%" alt="Page 1 of the example report: masthead, title, KPI strip and a bar chart exhibit">
  <img src="docs/example-report-p2.png" width="32%" alt="Page 2: dumbbell chart, pull-quote and a snapshot table">
  <img src="docs/example-report-p3.png" width="32%" alt="Page 3: forecast fan chart, callout box, coverage table and SWOT grid">
</p>

These pages come from [`examples/demo.md`](skills/strategy-report/examples/demo.md), which uses placeholder data.

## What you write, and what you get

````markdown
## Where the Gap Lies

The gap is widest in Category 3 (@gap), where Group B grows nine times faster.

```chart dumbbell
title: Growth by category, Group A against Group B
id: gap
series: Group A, Group B
unit: %
Category 1 | 6.5 | 17
Category 2 | 4 | -2
Category 3 | 3 | 27
```

Source: Panel data, 2025.
````

That becomes a section heading, a paragraph that reads "(Exhibit 2)", and the chart with its caption above and its source note below. Move the section and every exhibit number and reference updates itself.

The rest of the toolkit:

- 13 chart types, all monochrome and print-safe: `bar`, `column`, `line`, `compare`, `dumbbell`, `slope`, `fan`, `waterfall`, `mix`, `bullet`, `icons`, `nine_box` and `timeline`.
- A KPI strip (` ```kpi `), a pull-quote (`>`), a callout box (`> [!NOTE] Title`) and a SWOT grid (` ```swot `).
- Tables from ordinary Markdown, with columns sized to their content, rows that never split across pages, and `[[4/5]]` scores.
- Real Word footnotes from `[^note]`, headings the navigation pane understands, proper lists, links, and alt text on every chart.
- One line to rebrand: `theme: navy` or any hex colour, `paper: a4`, `font: Garamond`.
- A checker that runs before every build and names the line: an `@reference` that points nowhere, an exhibit nobody mentions, a chart with no source, a footnote that's used but never defined.
- A one-image preview of every page (`--preview`), so Claude can check the whole layout from a single picture before it hands the file over.

<img src="docs/chart-gallery.png" alt="Six of the chart types: dumbbell, slope, forecast fan, waterfall, line and mix">

## Install

As a Claude Code plugin:

```
/plugin marketplace add AP062001/claude-consulting-skills
/plugin install consulting-skills@consulting-skills
```

Then brief Claude the way you'd brief an analyst: "Write a four-page note for a partner comparing X and Y, sourced, as a Word doc." The skill does the research, builds the argument, writes the Markdown, builds the document and checks the pages.

You can also use the engine on its own, with or without Claude:

```bash
pip install python-docx matplotlib
python skills/strategy-report/scripts/report.py new my-report.md
python skills/strategy-report/scripts/report.py my-report.md --preview
```

With [uv](https://docs.astral.sh/uv/) you can skip the install: `uv run skills/strategy-report/scripts/report.py my-report.md`.

It needs Python 3.9 or later. `--pdf` and `--preview` also need LibreOffice; `--preview` needs poppler as well (`brew install poppler` or `apt install poppler-utils`).

| Command | What it does |
|---|---|
| `report.py report.md` | check, then build `report.docx` |
| `report.py report.md --pdf --preview` | also a PDF, page images, and one contact sheet of every page |
| `report.py check report.md` | run the checker only |
| `report.py new report.md` | start from the template |
| `report.py charts [type]` | list the chart types, with the columns and an example for each |

Everything the Markdown can do is in [`references/syntax.md`](skills/strategy-report/references/syntax.md).

## Contributing

I'd like this to cover more business work than I do myself: finance memos, marketing plans, operations reviews, policy documents, other languages. New chart types, new skills and fixes are all welcome, and a new chart type is one function in one file. Read [CONTRIBUTING.md](CONTRIBUTING.md), then look for issues labelled `good first issue`.

## License

[MIT](LICENSE)
