# Contributing

Thanks for helping. A few rules keep this collection useful and safe to share.

## Getting set up

```bash
git clone https://github.com/AP062001/claude-consulting-skills
cd claude-consulting-skills
pip install python-docx matplotlib
python -m unittest discover -s tests -v
```

The tests build the demo report and the starter template, render every chart type, and check the parser and the checker. They take a few seconds and run on Linux, macOS and Windows in CI.

## Adding a chart type to strategy-report

Every chart lives in `skills/strategy-report/scripts/charts.py` and registers itself with the `@chart` decorator:

```python
@chart("lollipop", "label | value",
       "One value per row as a dot on a stem: a lighter alternative to bars.",
       "unit: %\nItem 1 | 42\nItem 2 | 35",
       "unit, prefix, decimals")
def lollipop(spec, t):
    plt = _mpl(t["font"])
    ...
    return fig
```

The four strings are the columns it reads, one line on when to use it, a working example and its options. `report.py charts` prints them, and the test suite renders every example, so a new chart is tested the moment it is registered. Inside the function:

- `spec["rows"]` holds the data rows as strings; read numbers with `_numbers(...)` or `num(...)`, which give clear errors.
- `spec["opts"]` holds the `key: value` lines, `spec["series"]` the series names, `spec["marked"]` the rows flagged with `| *`.
- Use the theme's colours (`t["accent"]` for the lead series, `t["mid"]` and `t["light"]` for the rest) so it works in every theme and stays monochrome by default.
- Label values directly instead of drawing gridlines and legends where you can.

Add a row to the picker in `SKILL.md` and the list in `references/syntax.md`, then run the tests.

## Adding a skill

1. Copy `templates/SKILL.template.md` to `skills/<your-skill-name>/SKILL.md`. Use lowercase letters and hyphens for the name.
2. Write the `description` for the moment Claude should pick the skill up, using the phrases people actually type. Claude reads it to decide whether to load the skill.
3. Put long reference material in `references/` and runnable code in `scripts/`. Someone should be able to read `SKILL.md` in one sitting.
4. Ship an example that builds, and a test that builds it.
5. Add the skill to `README.md`.

## Ground rules

- No client data. No figures from paid work, no client or colleague names, no confidential documents. Use public data with a source, or placeholders that are obviously fake.
- No copied brand assets. Logos, firm templates and trademarked names presented as the real thing stay out. "Consulting-style slides" is fine; a firm's actual template is not.
- Every factual claim in a skill's examples needs a source someone could check.
- Keep dependencies light. `strategy-report` needs only `python-docx` and `matplotlib`; a new skill should need about as little.

## Pull requests

- One skill, chart or fix per pull request.
- Say what changed and how you tested it. If it changes a document's look, attach a screenshot of a page (`report.py file.md --preview` makes one).
- The tests must pass. If you have Claude Code, also run `claude plugin validate --strict .`.

## Where help is most welcome

- New chart types: Marimekko, Gantt, Sankey, a scatter with labelled points.
- A table of contents option and section numbering for long reports.
- Other output formats from the same Markdown: PowerPoint, Google Docs, LaTeX.
- Skills for work I don't cover: an investment committee memo, a DCF write-up, a campaign brief, a policy document.
- Translations of the writing guidance.
