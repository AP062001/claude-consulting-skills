---
title: "Subject A and Subject B: A Strategic Comparison"
short_title: Subject A and Subject B
label: Strategy Note
date: July 2026
firm: Your Firm
---

Opening paragraph. State the situation in two or three sentences: what changed, who the subjects are, and why now. This is the abstract; it carries no heading.

```kpi
1 in 8 | customers use it weekly
$780m | annual market value
55m | projected users, 2035
```

Second paragraph. Pose the central question the report answers, framed accurately. Note briefly how the comparison is made fairly.

## The Market

Body paragraph that makes a claim and points to the exhibit (@market). Keep it dense and justified.

```chart bar
title: The market, by scope of definition
id: market
prefix: $
unit: bn
Broad definition | 125
Middle definition | 79
Narrow definition | 57
```

Source: analyst houses (year). Name them.

## Where the Gap Lies

A dumbbell chart is the cleanest way to show the gap between two comparable groups across several items (@gap): the eye reads the distance, not two bar lengths.

```chart dumbbell
title: Growth by category, Group A against Group B
id: gap
series: Group A, Group B
unit: %
Category 1 | 6.5 | 17
Category 2 | 4 | -2
Category 3 | 3 | 27
Category 4 | 5 | 12
```

Source: name the panel and period. Filled marker = first series; open = second.

> One sentence that carries the central finding, in plain words.
>
> -- The central finding

## The Subjects

One paragraph of character on each subject, then point to the snapshot (@snapshot).

Table: Snapshot, latest fiscal year {#snapshot}

| | Subject A | Subject B |
|---|---|---|
| Revenue | ~$4.0 billion | ~$0.9 billion |
| Adjusted EBITDA margin | ~16% | ~20% |
| Strategic character | Integrated platform | Focused specialist |

Source: company reports; guidance noted where applicable.

## The Forward View

For projections, show the base path and the range around it rather than a single false-precise line (@forecast).

```chart fan
title: Projected user base, base case with scenario range
id: forecast
unit: M
2025 | 15 | 15 | 15
2027 | 24 | 20 | 29
2029 | 34 | 26 | 41
2031 | 43 | 31 | 52
2033 | 50 | 35 | 62
2035 | 55 | 38 | 72
```

Source: named forecaster; scenarios are illustrative, not guidance.

> [!NOTE] What to watch
> Use a callout box, sparingly, for the one thing a busy reader must not miss: a definition, a risk, or the single number that changes the decision.

## Where They Overlap

Point to the coverage map (@coverage).

Table: Coverage of the principal steps {#coverage}

| Step | Subject A | Subject B | Notes |
|---|:-:|:-:|---|
| Step one | ●●● | ●●● | *both strong* |
| Step two | ●●● | ●●○ | *A leads* |
| Step three | ●●○ | ●●● | *B leads* |

Source: company catalogues. ●●● full, ●●○ partial, ●○○ limited.

## Strengths, Weaknesses, and Risk

### Subject A

```swot
Strengths
- Point
- Point
- Point
Weaknesses
- Point
- Point
Opportunities
- Point
- Point
Threats
- Point
- Point
```

## Comparative Standing

Criterion by criterion (@standing), the contest divides cleanly. Subject B earns the higher margin[^guidance]. It is a map of where each is strong, not a single score.

Table: Relative standing, criterion by criterion {#standing}

| Criterion | Subject A | Subject B | Edge |
|---|:-:|:-:|:-:|
| Scale | [[5/5]] | [[2/5]] | **Subject A** |
| Profit margin | [[3/5]] | [[4.5/5]] | **Subject B** |
| Execution risk (lower is better) | [[3/5]] | [[3/5]] | Even |

Source: own assessment. ■ stronger, □ weaker, on a five-point scale.

## Assessment

Open the assessment by reframing the question, then state the finding in prose. Close with the implications for each relevant reader, woven in, not labelled.

## Note on Sources and Method

State the basis: fiscal years, guidance vs audited, currency and conversion, any single-segment limitations.

Principal sources: company filings and investor materials; PitchBook for company and competitor financial data; named analyst houses for market sizing; and any academic references.

[^guidance]: Footnote text: put caveats here (e.g. guidance vs audited, estimate basis).
