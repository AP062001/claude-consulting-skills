# strategy-report: writing voice, and the research method behind it

Two things make a report credible: it is *written* like a scholar and *sourced* like an analyst. This file covers both.

## Part A: The voice

### The register
Aim for early-2000s British academic prose: measured, lucid, confident, humane. The reader should feel guided by someone who understands the subject deeply and respects their intelligence. Sentences are complete and unhurried but never padded. The tone is that of a good case or a *Financial Times* long read, not a pitch.

### Principles
1. **Lead with the point, then support it.** State the finding in the first sentence of a paragraph; spend the rest earning it.
2. **Every line earns its place.** If a sentence doesn't advance the argument or add necessary nuance, delete it. Density is a feature.
3. **Plain over clever.** Prefer the precise ordinary word. Avoid consultant-speak ("leverage", "synergistic", "best-in-class") unless it is the literal term of art.
4. **Accurate framing over punchy framing.** Test every sharp phrase against the facts. If two things overlap heavily, they are "contrasting", not "opposite". Drama that isn't true erodes trust faster than dullness.
5. **Confidence with honesty.** Make the call, then footnote the caveat. Do not hedge in-line ("roughly", "approximately", "it could be argued") more than the facts require.
6. **The reader never sees your scaffolding.** Method labels ("neutral read", "governing thought"), the brief, and your process stay out of the prose.

### Diction rules (house defaults; a user's own style guide wins)
- **British/Oxford spelling**: favour, organised, programme, centre, analyse, modernisation.
- **No em or en dashes anywhere.** Use commas, colons, or parentheses. (A list-marker dash is also avoided; use a dot.)
- Use **"Assessment"** for the closing section, not "verdict" or "the bottom line".
- Spell out figures and units cleanly ("$3.8 billion", "15.8 percent", "about 1.25x").
- Avoid exclamation, rhetorical questions used as filler, and scare quotes.

### Before / after
These rewrites capture the move from a marketing or deck voice to a report voice.

- Marketing: **"One market, two opposite bets."**
  Report: **"Two contrasting strategies in a single market: scale and breadth against focus and depth."**  *(Downgraded "opposite" to "contrasting" because the firms overlap; turned a slogan into a claim.)*

- Deck-y: **"The verdict: neither is better, it's a neutral read."**
  Report: **"Which is the better business? The question, posed that way, has no useful answer. The two are different instruments, suited to different conditions."**  *(Removed the internal label "neutral read"; made the point in prose.)*

- Hedged: **"It is worth noting that the margin gap may possibly be somewhat cyclical rather than necessarily structural."**
  Report: **"The difference in profitability is narrowing rather than structural."**  *(One claim, stated plainly; the supporting detail follows in the next sentence.)*

- Vague: **"The company has a strong recurring revenue base which is a key strength."**
  Report: **"Roughly half of its revenue now recurs, from service and software."**  *(Replaced an adjective with the fact that earns it.)*

- Number without provenance: **"Acme Foods earns about a 20% margin."**
  Report: **"Acme Foods earns the higher margin¹"** with footnote: *"Acme Foods's FY2025 figures are company guidance ahead of the spin-off; its last audited year (2024) recorded a 24.1 percent adjusted-EBITDA margin."*  *(Caveat moved to a footnote; body stays clean and confident.)*

### Section titles
Formal and declarative, not teasers. Good: *The Food-Processing Equipment Market; Two Companies, Two Strategies; Bases of Comparison; Comparative Economics; Competitive Position; Strategic Positioning; Strengths, Weaknesses, and Risk; Assessment; Note on Sources and Method.* Avoid: *The Big Picture; What's Really Going On; The Bottom Line.*

## Part B: Research and verification

A report is only as good as the least-checked number in it. The design can be flawless and one wrong headline figure destroys its authority.

### Gather in order of reliability
1. **Primary**: company filings (10-K/Form 10/8-K), investor presentations and IR releases, the user's own supplied data (treat their screenshots/exports as primary but still reconcile them).
2. **High-quality secondary**: PitchBook for company and private-company financials, reputable analyst houses for market sizing (state the house and the year), quality trade press.
3. **Estimator/aggregator sites** (ZoomInfo, Owler, etc.) only for private-company ballparks, and always labelled as estimates.

Keep a source list as you gather; it becomes the closing "Note on Sources and Method".

### Verify adversarially
- Every **load-bearing** figure (anything the argument leans on) gets an independent second check before it is written. Treat a confident-looking number as unproven until a source backs it.
- When two sources disagree, say so and cite a range rather than a false-precise point.
- If a figure cannot be confirmed, **do not assert it.** Either omit it or state it as unconfirmed. Dropping a shaky number is always safer than shipping it.

### Source fidelity (the discipline)
- Every figure, date, owner, and target traces to a source. No invented specifics.
- **Distinguish guidance from audited actuals**, and forecast from history. Label guidance as guidance.
- Note currency and period on anything that could be ambiguous; convert consistently and footnote the rate/date.
- Caveats live in **footnotes**, not as in-line hedging.

### Data-quality traps to hunt for (this is the value-add)
These are real cases that nearly shipped wrong, learn the shapes:
- **One-time items inflating a ratio.** A platform's "normalised EBITDA" jumped while revenue fell, because a divestiture gain was folded in; it made the EV/EBITDA multiple look half its true level. Always ask why a metric moved.
- **M&A distorting growth.** A "+121% revenue growth" was purely the acquired company entering the base, not demand. Report organic separately.
- **A number that describes something else entirely.** A "$650m" figure attributed to a spin-off turned out to be the parent's *total revenue in 2008*. Trace every figure to what it actually measures.
- **Scope and period mismatches.** A market "size" that includes packaging vs. processing-only differs ~2×; a "headline" margin that is a single quarter, not the year. Match like with like; state the scope.
- **Whole-company vs. segment.** Comparing a focused firm against a diversified parent's consolidated numbers is the classic error; carve out the comparable segment.

### A note on comparison (the Kaplan point)
When comparing entities of very different size or scope, absolute size is not a measure of merit. As Robert Kaplan put it, benchmarking informs only where the things compared are genuinely alike. So: compare on **scale-adjusted economics** (margins, mix, ratios), on **strategy**, and on the **narrow ground where the subjects actually overlap**, and say, briefly, that you are doing so. This both sharpens the analysis and signals rigour.

### Optional: scale the research with a workflow
For a heavy report, a fan-out research-and-verify pass works well: parallel agents gather (one per subject, one for market/competitors, one for macro context), then an adversarial agent fact-checks the load-bearing claims against what was gathered. Have each agent name sources inline and set a `fetchSucceeded` honestly; when a page cannot be fetched, find another source for the claim instead of guessing. Keep the synthesis and the writing yourself.
