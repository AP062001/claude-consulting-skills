"""Print-safe exhibit charts for strategy-report.

Every chart is registered in CHARTS with the columns it expects, so the
renderer can validate a chart block and `report.py charts` can print the
catalogue. A chart function takes (spec, theme) and returns a matplotlib
figure; render() turns a spec into PNG bytes.

A spec is a dict:
    type     chart name, e.g. "dumbbell"
    rows     list of rows; each row is a list of cells (str or float)
    series   series names (from a `series:` line or a header row)
    marked   set of row indexes flagged with `*` (highlighted rows)
    opts     every other `key: value` line, as strings
"""
from __future__ import annotations

import io
import logging
import math

CHARTS = {}
ALIASES = {
    "hbars": "bar", "ranking": "bar", "barh": "bar",
    "columns": "column", "vbar": "column",
    "stacked100": "mix", "composition": "mix",
    "icon_array": "icons", "iconarray": "icons",
    "compare_2x2": "compare", "small_multiples": "compare",
    "ninebox": "nine_box", "nine-box": "nine_box", "ge_mckinsey": "nine_box",
    "slopegraph": "slope", "forecast": "fan", "bridge": "waterfall",
}


def chart(name, columns, about, example, options=""):
    def deco(fn):
        CHARTS[name] = {"fn": fn, "columns": columns, "about": about,
                        "example": example, "options": options}
        return fn
    return deco


class ChartError(ValueError):
    pass


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
_plt = None


def _mpl(font):
    """Import matplotlib lazily (it is the slow import) and set the font."""
    global _plt
    if _plt is None:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
        _plt = plt
    _plt.rcParams["font.family"] = [font, "Georgia", "Times New Roman", "DejaVu Serif"]
    _plt.rcParams["svg.fonttype"] = "none"
    return _plt


def num(cell):
    """Parse a numeric cell ('1,200', '17%', '$3.8', '+5'); None if not a number."""
    if isinstance(cell, (int, float)):
        return float(cell)
    s = str(cell).strip().replace(",", "").replace("−", "-")
    for ch in "%$€£x":
        s = s.replace(ch, "")
    s = s.strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def fmt(v, spec, signed=False):
    o = spec["opts"]
    d = o.get("decimals")
    if d is not None:
        body = f"{abs(v):,.{int(d)}f}"
    elif abs(v) >= 1000:
        body = f"{abs(v):,.0f}"
    elif float(v).is_integer():
        body = f"{int(abs(v))}"
    else:
        body = f"{abs(v):.2f}".rstrip("0").rstrip(".")
    sign = "-" if v < 0 else ("+" if signed and v > 0 else "")
    return f"{sign}{o.get('prefix', '')}{body}{o.get('unit', '')}"


def _clean(ax, t, keep=("bottom",)):
    for s in ("top", "right", "bottom", "left"):
        ax.spines[s].set_visible(s in keep)
        if s in keep:
            ax.spines[s].set_color(t["rule"])


def _size(spec, w, h):
    o = spec["opts"]
    return (float(o.get("fig_width", w)), float(o.get("fig_height", h)))


def _numbers(spec, row, idx, name):
    out = []
    for i in idx:
        if i >= len(row):
            raise ChartError(f"row '{row[0]}' needs a value for {name[i] if i < len(name) else 'column ' + str(i + 1)}")
        v = num(row[i])
        if v is None:
            raise ChartError(f"row '{row[0]}': '{row[i]}' is not a number")
        out.append(v)
    return out


def _series(spec, n, default):
    s = list(spec.get("series") or [])
    while len(s) < n:
        s.append(default[len(s)] if len(s) < len(default) else f"Series {len(s) + 1}")
    return s[:n]


def _shades(t, n):
    base = [t["accent"], t["mid"], t["light"], t["faint"]]
    if n <= len(base):
        return base[:n]
    return [t["accent"]] + [_grey(30 + int(190 * i / (n - 1))) for i in range(1, n)]


def _grey(v):
    return "#{0:02x}{0:02x}{0:02x}".format(max(0, min(255, v)))


def _on(color):
    """Text colour that reads on top of a fill."""
    c = color.lstrip("#")
    r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
    return "white" if (0.299 * r + 0.587 * g + 0.114 * b) < 150 else "#1A1A1A"


# --------------------------------------------------------------------------
# the catalogue
# --------------------------------------------------------------------------
@chart("bar", "label | value  (end a row with | * to highlight it)",
       "Horizontal bars: a ranking or a size comparison. Highlighted rows wear the accent; the rest go light grey.",
       "title: Revenue by competitor, 2025\nunit: bn\nprefix: $\nsort: yes\nPeer 1 | 16.7\nSubject A | 3.8 | *\nPeer 2 | 3.1",
       "unit, prefix, decimals, sort (yes/no)")
def bar(spec, t):
    plt = _mpl(t["font"])
    rows = [(r[0], _numbers(spec, r, [1], ["label", "value"])[0], i in spec["marked"])
            for i, r in enumerate(spec["rows"])]
    if spec["opts"].get("sort", "no").lower() in ("yes", "true", "1", "desc"):
        rows.sort(key=lambda r: r[1])
    else:
        rows = rows[::-1]
    any_hot = any(r[2] for r in rows)
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 0.42 * len(rows) + 0.5))
    vals = [r[1] for r in rows]
    top = max(max(vals), 0) or 1
    cols = [t["accent"] if (r[2] or not any_hot) else t["light"] for r in rows]
    ax.barh(range(len(rows)), vals, color=cols, height=0.64, zorder=3)
    for i, r in enumerate(rows):
        ax.text(max(r[1], 0) + top * 0.012, i, fmt(r[1], spec), va="center", fontsize=8.8,
                fontweight="bold", color=t["ink"] if (r[2] or not any_hot) else t["mid"])
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.8, color=t["ink"])
    for tick, r in zip(ax.get_yticklabels(), rows):
        if r[2]:
            tick.set_fontweight("bold")
    ax.set_xlim(min(0, min(vals) * 1.1), top * 1.16)
    ax.set_xticks([])
    _clean(ax, t, keep=("left",))
    ax.tick_params(axis="y", length=0)
    return fig


@chart("column", "label | series 1 | series 2 ...  (a header row names the series)",
       "Vertical bars, grouped by series: values over a few periods or categories.",
       "title: Revenue by year\nunit: m\n| Year | Subject A | Subject B |\n| 2023 | 120 | 80 |\n| 2024 | 135 | 95 |\n| 2025 | 150 | 104 |",
       "series, unit, prefix, decimals, labels (yes/no)")
def column(spec, t):
    plt = _mpl(t["font"])
    rows = spec["rows"]
    k = max(len(r) for r in rows) - 1
    names = _series(spec, k, [])
    data = [_numbers(spec, r, list(range(1, k + 1)), ["label"] + names) for r in rows]
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 3.0))
    width = 0.78 / k
    cols = _shades(t, k)
    top = max(max(d) for d in data) or 1
    label = spec["opts"].get("labels", "yes").lower() not in ("no", "false", "0")
    for j in range(k):
        xs = [i + (j - (k - 1) / 2) * width for i in range(len(rows))]
        ys = [d[j] for d in data]
        ax.bar(xs, ys, width=width * 0.92, color=cols[j], zorder=3, label=names[j],
               edgecolor=t["rule"] if cols[j] == t["faint"] else cols[j], linewidth=0.6)
        if label:
            for x, y in zip(xs, ys):
                ax.text(x, y + top * 0.02, fmt(y, spec), ha="center", va="bottom",
                        fontsize=7.8 if k > 2 else 8.6, fontweight="bold", color=t["ink"])
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], fontsize=8.8, color=t["ink"])
    ax.set_ylim(min(0, min(min(d) for d in data) * 1.1), top * 1.2)
    ax.set_yticks([])
    ax.tick_params(axis="x", length=0)
    _clean(ax, t)
    if k > 1:
        ax.legend(loc="upper left", frameon=False, fontsize=8.4, ncol=min(k, 4),
                  bbox_to_anchor=(0, 1.08), handlelength=1.0)
    return fig


@chart("line", "x | series 1 | series 2 ...  (a header row names the series)",
       "Lines over time, labelled at the right-hand end instead of with a legend. The first series wears the accent.",
       "title: Market share, 2021 to 2025\nunit: %\n| Year | Subject A | Subject B |\n| 2021 | 12 | 18 |\n| 2023 | 16 | 17 |\n| 2025 | 21 | 15 |",
       "series, unit, prefix, decimals, zero (yes to start the axis at zero)")
def line(spec, t):
    plt = _mpl(t["font"])
    rows = spec["rows"]
    k = max(len(r) for r in rows) - 1
    names = _series(spec, k, [])
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 3.0))
    xs = list(range(len(rows)))
    cols = [t["accent"]] + [t["mid"], t["light"], t["dark"]] * 3
    allv = []
    ends = []
    for j in range(k):
        pts = [(x, num(r[j + 1])) for x, r in zip(xs, rows) if j + 1 < len(r) and num(r[j + 1]) is not None]
        if not pts:
            raise ChartError(f"series '{names[j]}' has no numbers")
        px, py = zip(*pts)
        allv += py
        ax.plot(px, py, color=cols[j], lw=2.2 if j == 0 else 1.5, zorder=4 - min(j, 3),
                marker="o", markersize=3.5 if j == 0 else 2.8)
        ends.append([py[-1], px[-1], names[j], cols[j], j])
    lo, hi = min(allv), max(allv)
    if spec["opts"].get("zero", "no").lower() in ("yes", "true", "1"):
        lo = min(0, lo)
    span = (hi - lo) or 1
    ends.sort(key=lambda e: e[0])
    gap = span * 0.075
    placed = []
    for e in ends:
        y = e[0]
        if placed and y - placed[-1] < gap:
            y = placed[-1] + gap
        placed.append(y)
        ax.text(e[1] + 0.12, y, f"{fmt(e[0], spec)}  {e[2]}" if k > 1 else fmt(e[0], spec),
                va="center", fontsize=8.6, color=t["ink"] if e[4] == 0 else t["mid"],
                fontweight="bold" if e[4] == 0 else "normal")
    ax.set_xticks(xs)
    ax.set_xticklabels([r[0] for r in rows], fontsize=8.8, color=t["ink"])
    # leave room on the right for the end labels, about 1.3 in at the default size
    ax.set_xlim(-0.2, len(rows) - 1 + (0.31 if k > 1 else 0.16) * (len(rows) - 0.8) + 0.1)
    ax.set_ylim(lo - span * 0.08, hi + span * 0.12)
    ax.yaxis.grid(True, color=t["faint"], lw=0.8, zorder=0)
    ax.tick_params(axis="y", labelsize=8, colors=t["mid"], length=0)
    ax.tick_params(axis="x", length=0)
    _clean(ax, t)
    return fig


@chart("compare", "panel title | value A | value B | format (optional, e.g. ${}bn or {}%)",
       "Small multiples: two subjects side by side on several measures, each panel on its own scale, so size cannot pass for performance.",
       "series: Subject A, Subject B\nRevenue, $bn | 4.0 | 0.9 | ${}bn\nEBITDA margin | 16 | 20 | {}%\nRecurring share | 45 | 30 | {}%\nNet debt / EBITDA | 2.1 | 0.8 | {}x",
       "series, cols (panels per row, default 2)")
def compare(spec, t):
    plt = _mpl(t["font"])
    rows = spec["rows"]
    names = _series(spec, 2, ["Subject A", "Subject B"])
    cols_n = int(spec["opts"].get("cols", 2))
    nrows = math.ceil(len(rows) / cols_n)
    fig, axs = plt.subplots(nrows, cols_n, figsize=_size(spec, 6.3, 1.85 * nrows), squeeze=False)
    for ax in axs.flat[len(rows):]:
        ax.axis("off")
    for ax, r in zip(axs.flat, rows):
        a, b = _numbers(spec, r, [1, 2], ["title", names[0], names[1]])
        pattern = r[3] if len(r) > 3 and r[3] else None
        bars = ax.bar(names, [a, b], color=[t["accent"], t["mid"]], width=0.62, zorder=3)
        ax.set_title(r[0], fontsize=9.5, fontweight="bold", color=t["ink"], loc="left", pad=8)
        top = max(a, b, 0) or 1
        ax.set_ylim(min(0, a, b) * 1.3, top * 1.32)
        for bb, v in zip(bars, [a, b]):
            txt = pattern.replace("{}", fmt(v, {"opts": {}})) if pattern else fmt(v, spec)
            ax.text(bb.get_x() + bb.get_width() / 2, max(v, 0) + top * 0.03, txt,
                    ha="center", va="bottom", fontsize=10, fontweight="bold", color=t["ink"])
        ax.tick_params(axis="x", labelsize=8.5, length=0, colors=t["ink"])
        ax.set_yticks([])
        _clean(ax, t)
    fig.subplots_adjust(hspace=0.7, wspace=0.18)
    return fig


@chart("timeline", "date | event",
       "Events on a line, dates alternating above and below.",
       "2019 | Founded\n2021 | Series B\n2023 | Enters Europe\n2025 | Profitable",
       "")
def timeline(spec, t):
    plt = _mpl(t["font"])
    rows = spec["rows"]
    n = len(rows)
    fig, ax = plt.subplots(figsize=_size(spec, 6.7, 2.0))
    ax.plot([0.02, 0.98], [0.5, 0.5], color=t["ink"], lw=1.3, zorder=1)
    for i, r in enumerate(rows):
        x = 0.08 + 0.84 * (i / (n - 1) if n > 1 else 0.5)
        top = i % 2 == 0
        ax.scatter([x], [0.5], s=70, color=t["accent"], zorder=3, edgecolor="white", linewidth=1)
        ax.plot([x, x], [0.5, 0.66 if top else 0.34], color=t["rule"], lw=0.8, zorder=2)
        yt = 0.78 if top else 0.22
        va = "bottom" if top else "top"
        ax.text(x, yt, str(r[0]), ha="center", va=va, fontsize=8.5, fontweight="bold", color=t["ink"])
        ax.text(x, yt + (0.17 if top else -0.17), str(r[1]) if len(r) > 1 else "", ha="center",
                va=va, fontsize=7.6, color=t["dark"], wrap=True)
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.25, 1.25)
    ax.axis("off")
    return fig


@chart("nine_box", "label | strength 1-5 | attractiveness 1-5 | size  (| * for the subject)",
       "GE-McKinsey nine-box: market attractiveness against competitive strength, bubbles sized by revenue.",
       "Subject A | 4 | 4.2 | 4.0 | *\nSubject B | 3.2 | 3.6 | 0.9\nPeer 1 | 2 | 2.5 | 1.5",
       "x_label, y_label")
def nine_box(spec, t):
    plt = _mpl(t["font"])
    from matplotlib.patches import Rectangle
    fig, ax = plt.subplots(figsize=_size(spec, 5.2, 4.3))
    for r in range(3):
        for c in range(3):
            g = 245 - (c + (2 - r)) * 14
            ax.add_patch(Rectangle((c, 2 - r), 1, 1, facecolor=_grey(g), edgecolor="white", linewidth=2, zorder=1))
    ax.text(2.5, 2.82, "Invest and grow", ha="center", fontsize=8.5, style="italic", color=t["ink"], fontweight="bold", zorder=4)
    ax.text(1.5, 2.82, "Selective", ha="center", fontsize=8, style="italic", color=t["dark"], zorder=4)
    ax.text(0.5, 0.12, "Harvest or exit", ha="center", fontsize=8, style="italic", color=t["mid"], zorder=4)
    pts = [(r[0], *_numbers(spec, r, [1, 2, 3], ["label", "strength", "attractiveness", "size"]), i in spec["marked"])
           for i, r in enumerate(spec["rows"])]
    smax = max(p[3] for p in pts) or 1
    conv = lambda v: (min(max(v, 1), 5) - 1) / 4 * 3
    for label, strg, attr, size, hot in pts:
        x, y = conv(strg), conv(attr)
        s = 5000 * size / smax
        ax.scatter([x], [y], s=s, color=t["accent"] if hot else t["mid"],
                   edgecolor="white" if hot else t["ink"], linewidth=2 if hot else 1.2, zorder=5)
        if s > 2500:
            ax.text(x, y, label, ha="center", va="center", color="white", fontsize=10, fontweight="bold", zorder=6)
        else:
            ax.text(x, y - 0.42, label, ha="center", va="center", color=t["ink"], fontsize=9, fontweight="bold", zorder=6)
    ax.set_xlim(0, 3)
    ax.set_ylim(0, 3)
    ax.set_xticks([0.15, 2.85])
    ax.set_xticklabels(["Low", "High"], fontsize=8.5, color=t["mid"])
    ax.set_yticks([0.15, 2.85])
    ax.set_yticklabels(["Low", "High"], fontsize=8.5, color=t["mid"])
    ax.set_xlabel(spec["opts"].get("x_label", "Competitive strength"), fontsize=10, fontweight="bold", color=t["ink"], labelpad=6)
    ax.set_ylabel(spec["opts"].get("y_label", "Market attractiveness"), fontsize=10, fontweight="bold", color=t["ink"], labelpad=6)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_color(t["rule"])
    return fig


@chart("dumbbell", "label | value A | value B  (series: names the two dots)",
       "The gap between two groups on each row: users and non-users, us and the benchmark, before and after.",
       "series: Group A, Group B\nunit: %\nCategory 1 | 6.5 | 17\nCategory 2 | 4 | -2\nCategory 3 | 3 | 27",
       "series, unit, prefix, decimals, sort (yes/no, by gap)")
def dumbbell(spec, t):
    plt = _mpl(t["font"])
    names = _series(spec, 2, ["Series A", "Series B"])
    rows = [(r[0], *_numbers(spec, r, [1, 2], ["label", names[0], names[1]])) for r in spec["rows"]]
    if spec["opts"].get("sort", "yes").lower() not in ("no", "false", "0"):
        rows.sort(key=lambda r: r[1] - r[2])
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 0.55 * len(rows) + 1.0))
    allv = [v for r in rows for v in (r[1], r[2])]
    pad = (max(allv) - min(allv)) * 0.14 + 0.5
    for i, (_, a, b) in enumerate(rows):
        ax.plot([b, a], [i, i], color=t["light"], lw=2.4, zorder=1, solid_capstyle="round")
        ax.scatter([b], [i], s=70, facecolor="white", edgecolor=t["mid"], linewidth=1.8, zorder=3)
        ax.scatter([a], [i], s=75, color=t["accent"], zorder=4)
        lo, hi = (a, b) if a <= b else (b, a)
        clo, chi = (t["ink"], t["mid"]) if a <= b else (t["mid"], t["ink"])
        ax.text(lo - pad * 0.4, i, fmt(lo, spec), va="center", ha="right", fontsize=8.6, fontweight="bold", color=clo)
        ax.text(hi + pad * 0.4, i, fmt(hi, spec), va="center", ha="left", fontsize=8.6, fontweight="bold", color=chi)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows], fontsize=9, color=t["ink"])
    ax.set_xlim(min(allv) - pad * 1.6, max(allv) + pad * 1.6)
    ax.set_xticks([])
    ax.set_ylim(-0.6, len(rows) - 0.4)
    _clean(ax, t, keep=())
    ax.tick_params(axis="y", length=0)
    ax.scatter([], [], s=75, color=t["accent"], label=names[0])
    ax.scatter([], [], s=70, facecolor="white", edgecolor=t["mid"], linewidth=1.8, label=names[1])
    ax.legend(loc="lower right", frameon=False, fontsize=8.5, handletextpad=0.4, ncol=2, bbox_to_anchor=(1.0, 1.0))
    return fig


@chart("slope", "label | first value | second value  (| * to highlight; series: names the two ends)",
       "Change between two points in time; crossing lines show reversals. Highlighted rows in the accent, the rest muted.",
       "series: 2024 share, 2026 share\n55+ | 34 | 43 | *\n45-54 | 41 | 34 | *\n30-44 | 25 | 23",
       "series (the two end labels), unit, prefix, decimals")
def slope(spec, t):
    plt = _mpl(t["font"])
    ends = _series(spec, 2, ["Before", "After"])
    any_hot = bool(spec["marked"])
    fig, ax = plt.subplots(figsize=_size(spec, 4.9, 0.4 * len(spec["rows"]) + 2.6))
    for i, r in enumerate(spec["rows"]):
        l, rr = _numbers(spec, r, [1, 2], ["label", ends[0], ends[1]])
        hot = (not any_hot) or i in spec["marked"]
        col = t["accent"] if hot else t["light"]
        ax.plot([0, 1], [l, rr], color=col, lw=1.6 if hot else 1.1, zorder=3 if hot else 2,
                marker="o", markersize=5, markerfacecolor=col, markeredgecolor=col)
        kw = dict(va="center", fontsize=8.6, color=t["ink"] if hot else t["mid"], fontweight="bold" if hot else "normal")
        ax.text(-0.03, l, f"{r[0]}  {fmt(l, spec)}", ha="right", **kw)
        ax.text(1.03, rr, f"{fmt(rr, spec)}  {r[0]}", ha="left", **kw)
    ax.set_xlim(-0.55, 1.55)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(ends, fontsize=10, fontweight="bold", color=t["ink"])
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([])
    _clean(ax, t, keep=())
    ax.xaxis.set_ticks_position("top")
    return fig


@chart("fan", "period | base | low | high",
       "A forecast as a base path inside a band of scenarios, instead of one falsely precise line.",
       "unit: m\n2025 | 15 | 15 | 15\n2027 | 24 | 20 | 29\n2029 | 34 | 26 | 41\n2031 | 43 | 31 | 52",
       "unit, prefix, decimals, base_label, band_label")
def fan(spec, t):
    plt = _mpl(t["font"])
    rows = spec["rows"]
    data = [_numbers(spec, r, [1, 2, 3], ["period", "base", "low", "high"]) for r in rows]
    base, lo, hi = zip(*data)
    xi = list(range(len(rows)))
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 3.0))
    ax.fill_between(xi, lo, hi, color=t["faint"], zorder=1, label=spec["opts"].get("band_label", "Range of scenarios"))
    ax.plot(xi, hi, color=t["light"], lw=1.0, zorder=2)
    ax.plot(xi, lo, color=t["light"], lw=1.0, zorder=2)
    ax.plot(xi, base, color=t["accent"], lw=2.0, zorder=4, marker="o", markersize=4,
            label=spec["opts"].get("base_label", "Base case"))
    ax.text(xi[-1], hi[-1], "  " + fmt(hi[-1], spec), va="center", fontsize=8.4, color=t["mid"])
    ax.text(xi[-1], lo[-1], "  " + fmt(lo[-1], spec), va="center", fontsize=8.4, color=t["mid"])
    ax.text(xi[-1], base[-1], "  " + fmt(base[-1], spec), va="center", fontsize=8.8, color=t["ink"], fontweight="bold")
    ax.text(xi[0], base[0], fmt(base[0], spec) + "  ", va="center", ha="right", fontsize=8.8, color=t["ink"], fontweight="bold")
    ax.set_xticks(xi)
    ax.set_xticklabels([r[0] for r in rows], fontsize=9, color=t["ink"])
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([])
    ax.set_xlim(-0.6, len(rows) - 1 + 1.0)
    _clean(ax, t)
    ax.legend(loc="upper left", frameon=False, fontsize=8.5)
    return fig


@chart("icons", "(no rows) set filled: and total:",
       "One proportion as filled squares ('1 in 8 adults'). Use once, for a ratio the reader should feel.",
       "filled: 1\ntotal: 8\nlabel: customers use the product weekly",
       "filled, total, per_row, label")
def icons(spec, t):
    plt = _mpl(t["font"])
    from matplotlib.patches import Rectangle
    o = spec["opts"]
    if spec["rows"] and "filled" not in o:
        o["filled"], o["total"] = spec["rows"][0][0], spec["rows"][0][1]
    filled, total = num(o.get("filled")), num(o.get("total"))
    if filled is None or total is None or total <= 0 or total > 400:
        raise ChartError("icons needs `filled:` and `total:` (total between 1 and 400)")
    filled, total = int(filled), int(total)
    per_row = int(o.get("per_row", min(total, 20)))
    nrows = math.ceil(total / per_row)
    fig, ax = plt.subplots(figsize=_size(spec, min(5.6, 0.32 * per_row + 0.6), 0.36 * nrows + 0.8))
    gap = 0.18
    for k in range(total):
        r, c = divmod(k, per_row)
        ax.add_patch(Rectangle((c * (1 + gap), (nrows - 1 - r) * (1 + gap)), 1, 1,
                               facecolor=t["accent"] if k < filled else t["light"], edgecolor="white", linewidth=1.5))
    ax.set_xlim(-0.2, per_row * (1 + gap))
    ax.set_ylim(-0.2, nrows * (1 + gap))
    ax.set_aspect("equal")
    ax.axis("off")
    label = f"{filled} in {total}" + (f"  {o['label']}" if o.get("label") else "")
    ax.text(0, -0.55, label, ha="left", va="top", fontsize=11, fontweight="bold", color=t["ink"])
    return fig


@chart("waterfall", "label | value | kind  (kind: start, total, or blank for a change; the first row is the start)",
       "How a total moved from A to B: increases in the accent, decreases hatched grey.",
       "Base | 100 | start\nPrice | -8\nVolume | -6\nMix | 3\nCost | 5\nNet | 94 | total",
       "unit, prefix, decimals")
def waterfall(spec, t):
    plt = _mpl(t["font"])
    items = []
    for i, r in enumerate(spec["rows"]):
        v = _numbers(spec, r, [1], ["label", "value"])[0]
        kind = (r[2].strip().lower() if len(r) > 2 and isinstance(r[2], str) and r[2].strip() else ("start" if i == 0 else "delta"))
        if kind not in ("start", "total", "delta"):
            raise ChartError(f"row '{r[0]}': kind must be start, total or blank, not '{r[2]}'")
        items.append((r[0], v, kind))
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 3.2))
    running, tops = 0.0, []
    for x, (label, v, kind) in enumerate(items):
        if kind in ("start", "total"):
            b, h, col, hatch = 0, v, t["dark"], None
            running = v
        elif v >= 0:
            b, h, col, hatch = running, v, t["accent"], None
            running += v
        else:
            b, h, col, hatch = running + v, -v, t["mid"], "////"
            running += v
        tops.append(running)
        ax.bar(x, h, bottom=b, width=0.62, color=col, hatch=hatch, edgecolor="white", zorder=3)
        ax.text(x, b + h + max(abs(m) for m in tops) * 0.02, fmt(v, spec, signed=kind == "delta"),
                ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=t["ink"])
    for i in range(len(items) - 1):
        ax.plot([i + 0.31, i + 1 - 0.31], [tops[i], tops[i]], color=t["rule"], lw=0.8, zorder=2)
    ax.set_xticks(range(len(items)))
    ax.set_xticklabels([it[0] for it in items], fontsize=8.2, color=t["ink"])
    ax.tick_params(axis="x", length=0)
    ax.set_yticks([])
    ax.set_ylim(min(0, min(tops)), max(tops) * 1.16)
    _clean(ax, t)
    return fig


@chart("mix", "label | segment 1 | segment 2 ...  (a header row names the segments)",
       "100 percent bars: what each of a few groups is made of.",
       "| Group | Segment 1 | Segment 2 | Segment 3 |\n| Group A | 55 | 25 | 20 |\n| Group B | 30 | 25 | 45 |",
       "series (segment names)")
def mix(spec, t):
    plt = _mpl(t["font"])
    from matplotlib.patches import Rectangle
    rows = spec["rows"]
    k = max(len(r) for r in rows) - 1
    names = _series(spec, k, [])
    shades = [t["accent"], t["dark"], t["mid"], t["light"], t["faint"]][:k] if k <= 5 else _shades(t, k)
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 0.62 * len(rows) + 1.1))
    for i, r in enumerate(rows):
        vals = _numbers(spec, r, list(range(1, k + 1)), ["label"] + names)
        tot = sum(vals) or 1
        left = 0
        y = len(rows) - 1 - i
        for j, v in enumerate(vals):
            pct = 100 * v / tot
            ax.barh(y, pct, left=left, color=shades[j], edgecolor="white", height=0.62, zorder=3)
            if pct >= 8:
                ax.text(left + pct / 2, y, f"{pct:.0f}%", ha="center", va="center", fontsize=8.2,
                        color=_on(shades[j]), fontweight="bold")
            left += pct
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=9, color=t["ink"])
    ax.set_xlim(0, 100)
    ax.set_xticks([])
    _clean(ax, t, keep=())
    ax.tick_params(axis="y", length=0)
    handles = [Rectangle((0, 0), 1, 1, color=s, ec=t["rule"]) for s in shades]
    ax.legend(handles, names, loc="upper center", bbox_to_anchor=(0.5, -0.04), ncol=min(k, 4),
              frameon=False, fontsize=8.4, handlelength=1.2)
    return fig


@chart("bullet", "label | actual | target | scale max (default 100)",
       "Actual against target, with grey bands behind: a compact scorecard of progress.",
       "unit: %\nCapability 1 | 62 | 75\nCapability 2 | 40 | 60\nCapability 3 | 80 | 70",
       "unit, prefix, decimals")
def bullet(spec, t):
    plt = _mpl(t["font"])
    rows = spec["rows"]
    fig, ax = plt.subplots(figsize=_size(spec, 6.3, 0.7 * len(rows) + 0.6))
    smax_all = 0
    for i, r in enumerate(rows):
        actual, target = _numbers(spec, r, [1, 2], ["label", "actual", "target"])
        smax = num(r[3]) if len(r) > 3 and num(r[3]) else 100.0
        smax_all = max(smax_all, smax)
        y = len(rows) - 1 - i
        for frac, shade in ((1.0, t["faint"]), (0.66, "#DBDBDB"), (0.33, t["light"])):
            ax.barh(y, smax * frac, color=shade, height=0.5, zorder=1)
        ax.barh(y, actual, color=t["accent"], height=0.22, zorder=3)
        ax.plot([target, target], [y - 0.28, y + 0.28], color=t["ink"], lw=2.2, zorder=4)
        ax.text(smax * 1.02, y, fmt(actual, spec), va="center", fontsize=8.6, fontweight="bold", color=t["ink"])
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], fontsize=9, color=t["ink"])
    ax.set_xticks([])
    ax.set_xlim(0, smax_all * 1.12)
    _clean(ax, t, keep=())
    ax.tick_params(axis="y", length=0)
    return fig


# --------------------------------------------------------------------------
# entry points
# --------------------------------------------------------------------------
NARROW = {"slope": 4.9, "nine_box": 4.9, "icons": 5.0}


def resolve(name):
    name = (name or "").strip().lower().replace("-", "_")
    return ALIASES.get(name, ALIASES.get(name.replace("_", "-"), name))


def render(spec, theme, dpi=200):
    """Render a chart spec to PNG bytes."""
    kind = resolve(spec.get("type"))
    if kind not in CHARTS:
        raise ChartError(f"unknown chart type '{spec.get('type')}'. Known: {', '.join(sorted(CHARTS))}")
    if kind != "icons" and not spec["rows"]:
        raise ChartError(f"{kind} needs data rows: {CHARTS[kind]['columns']}")
    fig = CHARTS[kind]["fn"](spec, theme)
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, bbox_inches="tight", pad_inches=0.06, facecolor="white",
                metadata={"Software": None})
    _plt.close(fig)
    return buf.getvalue()


def catalogue():
    lines = []
    for name in sorted(CHARTS):
        c = CHARTS[name]
        lines.append(f"{name}\n  {c['about']}\n  rows: {c['columns']}")
        if c["options"]:
            lines.append(f"  options: {c['options']}")
        lines.append("  example:\n    ```chart " + name + "\n    " + c["example"].replace("\n", "\n    ") + "\n    ```\n")
    aliases = ", ".join(f"{a} -> {b}" for a, b in sorted(ALIASES.items()))
    lines.append("Every chart also takes: title, source, id, width (inches on the page).")
    lines.append(f"Aliases: {aliases}")
    return "\n".join(lines)
