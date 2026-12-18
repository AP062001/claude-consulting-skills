#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = ["python-docx>=1.1", "matplotlib>=3.5"]
# ///
"""strategy-report: write a report in Markdown, get a consulting-grade Word document.

  python3 report.py report.md                  build report.docx beside it
  python3 report.py report.md --pdf --preview  also a PDF and a one-image preview of every page
  python3 report.py check report.md            check references, sources and footnotes only
  python3 report.py new report.md              start a new report from the template
  python3 report.py charts [name]              list the chart types, with an example of each

Needs Python 3.9+, python-docx and matplotlib (`pip install python-docx matplotlib`, or run it
with `uv run report.py ...` and uv installs them). --pdf and --preview also need LibreOffice
(`soffice`) and, for --preview, poppler (`pdftoppm`).
"""
from __future__ import annotations

import argparse
import csv
import io
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import charts as C  # noqa: E402

VERSION = "0.2.0"

# ---------------------------------------------------------------------------
# themes and paper
# ---------------------------------------------------------------------------
PRESETS = {"mono": "#1A1A1A", "navy": "#1F3A5F", "forest": "#1E5631",
           "burgundy": "#7A1E2C", "teal": "#0F5E63", "slate": "#3B4A5A"}
PAPER = {"letter": (12240, 15840), "a4": (11906, 16838)}
MARGIN = 1440


def make_theme(name="mono", font="Georgia"):
    name = (name or "mono").strip()
    accent = PRESETS.get(name.lower(), name)
    if not re.fullmatch(r"#?[0-9A-Fa-f]{6}", accent):
        raise ReportError(f"theme '{name}' is not a preset ({', '.join(PRESETS)}) or a hex colour like #1F3A5F")
    accent = "#" + accent.lstrip("#").upper()
    mono = accent == PRESETS["mono"]
    return {
        "font": font, "mono": mono, "accent": accent,
        # chart palette
        "ink": "#1A1A1A", "dark": "#3D3D3D", "mid": "#8C8C8C", "light": "#C7C7C7",
        "faint": "#E8E8E8", "rule": "#B5B5B5",
        # document palette
        "d_ink": "1A1A1A", "d_dark": "333333", "d_mid": "666666", "d_grey": "808080",
        "d_light": "C9C9C9", "d_row": "F4F4F4", "d_rule": "BFBFBF",
        "d_head": "2B2B2B" if mono else accent[1:],
        "d_accent": "1A1A1A" if mono else accent[1:],
    }


class ReportError(Exception):
    pass


# ---------------------------------------------------------------------------
# Markdown parsing: text -> (meta, blocks, footnote definitions)
# ---------------------------------------------------------------------------
FENCE = re.compile(r"^(`{3,}|~{3,})\s*([\w-]*)\s*(.*)$")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LISTITEM = re.compile(r"^(\s*)([-*+]|\d{1,3}[.)])\s+(.*)$")
TABLE_SEP = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")
FOOTDEF = re.compile(r"^\[\^([^\]\s]+)\]:\s*(.*)$")
CAPTION = re.compile(r"^(?:Table|Exhibit|Figure|Chart):\s+(.+?)\s*(\{[^}]*\})?\s*$", re.I)
SOURCE = re.compile(r"^(Sources?|Notes?)\s*:\s*\S", re.I)
IMAGE = re.compile(r'^!\[([^\]]*)\]\(\s*(<[^>]+>|[^)\s]+)(?:\s+"([^"]*)")?\s*\)\s*(\{[^}]*\})?\s*$')
PAGEBREAK = re.compile(r"^(\\newpage|\\pagebreak|<!--\s*pagebreak\s*-->)$")
OPT_LINE = re.compile(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$")
CHART_KEYS = {"type", "data", "title", "caption", "source", "sources", "note", "id", "series", "unit", "prefix",
              "decimals", "sort", "width", "fig_width", "fig_height", "labels", "zero", "cols", "x_label",
              "y_label", "filled", "total", "per_row", "label", "base_label", "band_label", "highlight"}


def attrs(s):
    """Parse a pandoc-style attribute block: {#id width=5}."""
    out = {}
    for tok in (s or "").strip("{} ").split():
        if tok.startswith("#"):
            out["id"] = tok[1:]
        elif "=" in tok:
            k, v = tok.split("=", 1)
            out[k.strip()] = v.strip().strip('"')
    return out


def split_cells(line):
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    cells = re.split(r"(?<!\\)\|", s)
    return [c.strip().replace("\\|", "|") for c in cells]


def front_matter(lines):
    meta = {}
    if not lines or lines[0].strip() != "---":
        return meta, 0
    for i in range(1, len(lines)):
        s = lines[i].strip()
        if s in ("---", "..."):
            return meta, i + 1
        m = OPT_LINE.match(s)
        if m:
            v = m.group(2).strip()
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            meta[m.group(1).lower().replace("-", "_")] = v
    return {}, 0  # no closing fence: not front matter


def parse(text, base=None):
    lines = text.replace("\r\n", "\n").replace("\t", "    ").split("\n")
    meta, i = front_matter(lines)
    blocks, notes, para = [], {}, []

    def flush():
        if para:
            parts = []
            for k, (_, s, brk) in enumerate(para):
                parts.append(s + ("\n" if brk and k < len(para) - 1 else ("" if k == len(para) - 1 else " ")))
            blocks.append({"t": "para", "text": "".join(parts).strip(), "line": para[0][0]})
            para.clear()

    while i < len(lines):
        raw = lines[i]
        s = raw.strip()
        ln = i + 1
        if not s:
            flush()
            i += 1
            continue
        m = FENCE.match(s)
        if m and len(raw) - len(raw.lstrip()) < 4:
            flush()
            fence, lang, info = m.group(1), m.group(2).lower(), m.group(3).strip()
            body = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(fence):
                body.append(lines[i])
                i += 1
            i += 1
            blocks.append(fence_block(lang, info, body, ln, base))
            continue
        if PAGEBREAK.match(s):
            flush()
            blocks.append({"t": "pagebreak", "line": ln})
            i += 1
            continue
        m = HEADING.match(s)
        if m and not raw.startswith("    "):
            flush()
            text_, a = m.group(2), {}
            am = re.search(r"\s*(\{[^}]*\})$", text_)
            if am:
                a, text_ = attrs(am.group(1)), text_[:am.start()]
            blocks.append({"t": "heading", "level": len(m.group(1)), "text": text_, "line": ln, **a})
            i += 1
            continue
        if para and re.fullmatch(r"=+|-+", s):  # setext heading
            text_ = " ".join(p[1] for p in para)
            para.clear()
            blocks.append({"t": "heading", "level": 1 if s[0] == "=" else 2, "text": text_, "line": ln - 1})
            i += 1
            continue
        m = FOOTDEF.match(s)
        if m:
            flush()
            body = [m.group(2)]
            i += 1
            while i < len(lines) and lines[i].startswith(("  ", "    ")) and lines[i].strip():
                body.append(lines[i].strip())
                i += 1
            notes[m.group(1)] = {"text": " ".join(body).strip(), "line": ln}
            continue
        if s.startswith(">"):
            flush()
            q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(re.sub(r"^\s*>\s?", "", lines[i]))
                i += 1
            blocks.append(quote_block(q, ln))
            continue
        if s.startswith("|") and i + 1 < len(lines) and TABLE_SEP.match(lines[i + 1]) and "-" in lines[i + 1]:
            flush()
            header = split_cells(s)
            align = []
            for c in split_cells(lines[i + 1]):
                c = c.strip()
                align.append("center" if c.startswith(":") and c.endswith(":") else
                             "right" if c.endswith(":") else "left" if c.startswith(":") else None)
            rows = []
            i += 2
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(split_cells(lines[i]))
                i += 1
            blocks.append({"t": "table", "header": header, "align": align, "rows": rows, "line": ln})
            continue
        m = LISTITEM.match(raw)
        if m and (not para or not m.group(2)[0].isdigit() or m.group(2)[:-1] == "1"):
            flush()
            ordered = m.group(2)[0].isdigit()
            items = []
            base = len(m.group(1))
            while i < len(lines):
                r = lines[i]
                mm = LISTITEM.match(r)
                if mm and mm.group(2)[0].isdigit() == ordered or (mm and len(mm.group(1)) > base):
                    level = 1 if len(mm.group(1)) - base >= 2 else 0
                    items.append([level, mm.group(3).strip(), i + 1])
                    i += 1
                elif r.strip() and r.startswith((" ", "\t")) and items and not LISTITEM.match(r):
                    items[-1][1] += " " + r.strip()
                    i += 1
                else:
                    break
            blocks.append({"t": "list", "ordered": ordered, "items": items, "line": ln})
            continue
        m = IMAGE.match(s)
        if m:
            flush()
            a = attrs(m.group(4))
            blocks.append({"t": "image", "caption": m.group(1).strip(), "path": m.group(2).strip("<>"),
                           "source": m.group(3), "line": ln, **a})
            i += 1
            continue
        m = CAPTION.match(s)
        if m and not para:
            flush()
            blocks.append({"t": "caption", "text": m.group(1), "line": ln, **attrs(m.group(2))})
            i += 1
            continue
        brk = raw.endswith("  ") or s.endswith("\\")
        para.append((ln, s.rstrip("\\").strip(), brk))
        i += 1
    flush()
    return meta, blocks, notes


def fence_block(lang, info, body, ln, base=None):
    kind = lang
    if lang in C.CHARTS or C.resolve(lang) in C.CHARTS:
        kind, info = "chart", lang
    if kind == "chart":
        return chart_spec(info, body, ln, base)
    if kind in ("kpi", "kpis", "stats"):
        items = []
        for k, raw in enumerate(body):
            s = raw.strip()
            if not s or TABLE_SEP.match(s):
                continue
            cells = split_cells(s) if "|" in s else None
            if not cells or len(cells) < 2:
                raise ReportError(f"line {ln + k + 1}: kpi lines look like `$780m | annual market value`")
            items.append((cells[0], cells[1]))
        return {"t": "kpi", "items": items, "line": ln}
    if kind in ("swot", "grid", "quadrant"):
        meta, cells = {}, []
        for raw in body:
            s = raw.strip()
            if not s:
                continue
            m = OPT_LINE.match(s)
            if m and m.group(1).lower() in ("title", "caption", "id", "source") and m.group(2):
                meta[m.group(1).lower()] = m.group(2).strip()
            elif re.match(r"^[-*+]\s+", s):
                if not cells:
                    cells.append(["", []])
                cells[-1][1].append(re.sub(r"^[-*+]\s+", "", s))
            else:
                cells.append([s.rstrip(":"), []])
        if not cells:
            raise ReportError(f"line {ln}: a swot block needs titles (Strengths) followed by `- points`")
        return {"t": "grid", "cells": cells, "caption": meta.get("title") or meta.get("caption"),
                "id": meta.get("id"), "source": meta.get("source"), "line": ln}
    return {"t": "code", "text": "\n".join(body), "line": ln}


def add_chart_row(spec, cells, line):
    mark = False
    if cells and cells[-1] == "*":
        cells, mark = cells[:-1], True
    if cells and cells[0].endswith(" *"):
        cells[0], mark = cells[0][:-2].strip(), True
    if not spec["rows"] and spec["series"] is None and len(cells) > 1 \
            and C.resolve(spec["type"]) not in ("timeline", "waterfall") \
            and all(C.num(c) is None for c in cells[1:]) and cells[1] != "":
        spec["series"] = cells[1:]
        return
    if mark:
        spec["marked"].add(len(spec["rows"]))
    spec["rows"].append(cells)
    spec["row_lines"].append(line)


def load_chart_csv(spec, base, name, line):
    if not name or Path(name).anchor or base is None:
        spec["data_error"] = (line, "chart data: expected a CSV path relative to the Markdown file")
        return
    path = base / name
    try:
        if not path.is_file():
            spec["data_error"] = (line, f"chart data file not found: {name}")
            return
        with path.open(encoding="utf-8-sig", newline="") as f:
            for raw in csv.reader(f, strict=True):
                cells = [cell.strip() for cell in raw]
                if any(cells):
                    add_chart_row(spec, cells, line)
    except (OSError, csv.Error, ValueError) as e:
        spec["data_error"] = (line, f"cannot read chart data file {name}: {e}")


def chart_spec(info, body, ln, base=None):
    spec = {"t": "chart", "type": info.split()[0] if info else "", "rows": [], "series": None,
            "marked": set(), "opts": {}, "line": ln, "row_lines": []}
    data = None
    has_inline_rows = False
    for k, raw in enumerate(body):
        s = raw.strip()
        if not s or s == "---" or TABLE_SEP.match(s):
            continue
        m = OPT_LINE.match(s)
        if m and (m.group(1).lower().replace("-", "_") in CHART_KEYS or "|" not in s):
            key, val = m.group(1).lower().replace("-", "_"), m.group(2).strip()
            if key not in CHART_KEYS:
                spec.setdefault("unknown", []).append((ln + k + 1, key))
            if key == "type":
                spec["type"] = val
            elif key == "series":
                spec["series"] = [x.strip() for x in val.split(",") if x.strip()]
            elif key == "data":
                if data is not None:
                    spec["data_error"] = (ln + k + 1, "use only one data: file per chart")
                data = (val, ln + k + 1)
            else:
                spec["opts"][key] = val
            continue
        if "|" in s:
            has_inline_rows = True
            add_chart_row(spec, split_cells(s), ln + k + 1)
            continue
        raise ReportError(f"line {ln + k + 1}: in a chart block, expected `key: value` or a data row with `|`, got: {s}")
    if data is not None and "data_error" not in spec:
        name, line = data
        if has_inline_rows:
            spec["data_error"] = (line, "cannot combine data: with inline chart rows")
        else:
            load_chart_csv(spec, base, name, line)
    hl = spec["opts"].pop("highlight", "")
    for name in [h.strip() for h in hl.split(",") if h.strip()]:
        for idx, r in enumerate(spec["rows"]):
            if r and r[0] == name:
                spec["marked"].add(idx)
    o = spec["opts"]
    spec["caption"] = o.pop("title", None) or o.pop("caption", None)
    spec["id"] = o.pop("id", None)
    spec["source"] = o.pop("source", None) or o.pop("sources", None)
    spec["note"] = o.pop("note", None)
    return spec


def paragraphs(lines):
    paras, cur = [], []
    for l in lines:
        if l.strip():
            cur.append(l.strip())
        elif cur:
            paras.append(" ".join(cur))
            cur = []
    if cur:
        paras.append(" ".join(cur))
    return paras


def quote_block(q, ln):
    m = re.match(r"^\[!(\w+)\]\s*(.*)$", q[0].strip()) if q else None
    if m:
        kind, title = m.group(1).lower(), m.group(2).strip()
        paras = paragraphs(q[1:])
        if not title and paras:
            bm = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", paras[0])
            if bm:
                title = bm.group(1)
                paras = ([bm.group(2)] if bm.group(2) else []) + paras[1:]
        return {"t": "callout", "kind": kind, "title": title or kind.capitalize(), "paras": paras, "line": ln}
    paras = paragraphs(q)
    attribution = None
    if paras:
        am = re.match(r"^(?:--|\u2014|\u2013|~)\s*(.+)$", paras[-1])
        if am:
            attribution, paras = am.group(1), paras[:-1]
    return {"t": "quote", "paras": paras, "attribution": attribution, "line": ln}


# ---------------------------------------------------------------------------
# model: title, exhibit numbering, captions, sources, checks
# ---------------------------------------------------------------------------
REF = re.compile(r"(?<![\w.@/\\])@([A-Za-z][\w-]*)")
FNREF = re.compile(r"\[\^([^\]\s]+)\]")


class Report:
    def __init__(self, text, path="report.md"):
        self.path = str(path)
        self.base = Path(path).resolve().parent
        self.meta, blocks, self.notes = parse(text, self.base)
        self.warnings = []
        self.label = self.meta.get("exhibit_label", "Exhibit")
        self.blocks = self._shape(blocks)
        self.exhibits = [b for b in self.blocks if b.get("num")]
        self.ids = {b["id"]: b["num"] for b in self.exhibits if b.get("id")}

    def warn(self, line, msg, kind="warning"):
        self.warnings.append((line or 0, kind, msg))

    def _shape(self, blocks):
        # title
        if not self.meta.get("title"):
            for k, b in enumerate(blocks):
                if b["t"] == "heading" and b["level"] == 1:
                    self.meta["title"] = b["text"]
                    blocks = blocks[:k] + blocks[k + 1:]
                break
        elif blocks and blocks[0]["t"] == "heading" and blocks[0]["text"].strip() == self.meta["title"].strip():
            blocks = blocks[1:]
        levels = sorted({b["level"] for b in blocks if b["t"] == "heading"})
        rank = {lv: min(i + 1, 3) for i, lv in enumerate(levels)}
        # attach `Table: caption {#id}` lines to the table or image next to them
        merged = []
        for k, b in enumerate(blocks):
            if b["t"] != "caption":
                merged.append(b)
                continue
            nxt = blocks[k + 1] if k + 1 < len(blocks) else None
            prv = merged[-1] if merged else None
            target = None
            if nxt and nxt["t"] in ("table", "image") and not nxt.get("caption"):
                target = nxt
            elif prv and prv["t"] in ("table", "image") and not prv.get("caption"):
                target = prv
            if target is None:
                self.warn(b["line"], f"caption '{b['text']}' is not next to a table or image")
                merged.append({"t": "para", "text": b["text"], "line": b["line"]})
                continue
            target["caption"] = b["text"]
            target["id"] = target.get("id") or b.get("id")
            if b.get("width"):
                target["width"] = b["width"]
        # attach Source: lines, number the exhibits in order
        out, n = [], 0
        for b in merged:
            if b["t"] == "heading":
                b["rank"] = rank[b["level"]]
            if b["t"] == "para" and SOURCE.match(b["text"]) and out and out[-1]["t"] in ("table", "chart", "image", "grid"):
                prev = out[-1]
                prev["source"] = (prev["source"] + "  " if prev.get("source") else "") + b["text"]
                prev["source_line"] = b["line"]
                continue
            if b["t"] == "chart" or (b["t"] in ("table", "image", "grid") and b.get("caption")):
                n += 1
                b["num"] = n
            out.append(b)
        return out

    def texts(self):
        """Every piece of prose with its line, for the checks."""
        for b in self.blocks:
            t, ln = b["t"], b["line"]
            if t in ("para", "heading"):
                yield ln, b["text"]
            elif t == "list":
                for lv, s, l2 in b["items"]:
                    yield l2, s
            elif t == "table":
                for r in [b["header"]] + b["rows"]:
                    for c in r:
                        yield ln, c
            elif t in ("quote", "callout"):
                for p in b["paras"]:
                    yield ln, p
            elif t == "kpi":
                for a, c in b["items"]:
                    yield ln, a + " " + c
            elif t == "grid":
                for title, items in b["cells"]:
                    for s in items:
                        yield ln, s
            if b.get("source"):
                yield b.get("source_line", ln), b["source"]
        for k, v in self.notes.items():
            yield v["line"], v["text"]

    def check(self):
        label = self.label
        used_ids, used_nums, used_notes = set(), set(), []
        dash_lines = []
        for ln, s in self.texts():
            s2 = re.sub(r"`[^`]*`", "", s)
            for m in REF.finditer(s2):
                if m.group(1) in self.ids:
                    used_ids.add(m.group(1))
                else:
                    self.warn(ln, f"@{m.group(1)} does not match any exhibit id (known: {', '.join(sorted(self.ids)) or 'none'})")
            for m in re.finditer(rf"\b{re.escape(label)}s?\s+(\d+)((?:\s*(?:,|and|to|-)\s*\d+)*)", s2):
                nums = [int(x) for x in re.findall(r"\d+", m.group(0))]
                for x in nums:
                    used_nums.add(x)
                    if x > len(self.exhibits):
                        self.warn(ln, f"'{label} {x}' is mentioned but there are only {len(self.exhibits)} exhibits")
            used_notes += FNREF.findall(s2)
            if "\u2014" in s or "\u2013" in s:
                dash_lines.append(ln)
        for b in self.exhibits:
            if not (b.get("id") in used_ids or b["num"] in used_nums):
                how = f"@{b['id']}" if b.get("id") else f"'{label} {b['num']}' (or give it an id and write @id)"
                self.warn(b["line"], f"{label} {b['num']} ({b.get('caption') or b['t']}) is never referenced in the text; mention {how}")
            if not b.get("source"):
                self.warn(b["line"], f"{label} {b['num']} has no source note; add a `Source: ...` line after it")
        for name in used_notes:
            if name not in self.notes:
                self.warn(0, f"footnote [^{name}] is used but never defined", "error")
        for name, v in self.notes.items():
            if name not in used_notes:
                self.warn(v["line"], f"footnote [^{name}] is defined but never used")
        quotes = [b for b in self.blocks if b["t"] == "quote"]
        if len(quotes) > 1:
            self.warn(quotes[1]["line"], f"{len(quotes)} pull-quotes; one per document reads as emphasis, more reads as decoration", "style")
        callouts = [b for b in self.blocks if b["t"] == "callout"]
        if len(callouts) > 2:
            self.warn(callouts[2]["line"], f"{len(callouts)} callout boxes; keep to one or two", "style")
        for b in self.blocks:
            if b["t"] == "kpi" and not 2 <= len(b["items"]) <= 5:
                self.warn(b["line"], f"a KPI strip reads best with 2 to 5 figures, not {len(b['items'])}", "style")
            if b["t"] == "image" and not (self.base / b["path"]).exists() and not Path(b["path"]).exists():
                self.warn(b["line"], f"image not found: {b['path']}", "error")
            if b["t"] == "table":
                k = len(b["header"])
                for r in b["rows"]:
                    if len(r) != k:
                        self.warn(b["line"], f"a table row has {len(r)} cells but the header has {k}: {' | '.join(r)[:60]}")
                        break
            if b["t"] == "chart":
                for l2, key in b.get("unknown", []):
                    self.warn(l2, f"chart option '{key}' is not one the charts read; check the spelling (`report.py charts {C.resolve(b['type'])}`)")
                if "data_error" in b:
                    l2, message = b["data_error"]
                    self.warn(l2, message, "error")
                else:
                    try:
                        validate_chart(b)
                    except C.ChartError as e:
                        self.warn(b["line"], f"chart: {e}", "error")
        if dash_lines:
            self.warn(dash_lines[0], f"{len(dash_lines)} line(s) use an em or en dash; the house style prefers commas, colons or parentheses", "style")
        self.warnings.sort(key=lambda w: w[0])
        return self.warnings


def validate_chart(b):
    kind = C.resolve(b["type"])
    if kind not in C.CHARTS:
        raise C.ChartError(f"unknown chart type '{b['type'] or '(none)'}'; give one after ```chart, e.g. ```chart dumbbell. Known: {', '.join(sorted(C.CHARTS))}")
    if kind != "icons" and not b["rows"]:
        raise C.ChartError(f"{kind} has no data rows. Rows: {C.CHARTS[kind]['columns']}")


# ---------------------------------------------------------------------------
# inline Markdown: **bold**, *italic*, `code`, [links](url), [^notes], @refs
# ---------------------------------------------------------------------------
INLINE = re.compile(r"""
 (?P<esc>\\[\\`*_\[\]@#|~!])
|(?P<code>`[^`]+`)
|(?P<bold>\*\*(?=\S)(?P<bt>(?:[^*]|\*[^*\s][^*]*\*)+?)(?<=\S)\*\*|__(?=\S)(?P<bt2>.+?)(?<=\S)__)
|(?P<ital>\*(?=[^\s*])(?P<it>(?:[^*]|\*\*[^*]+\*\*)+?)(?<=[^\s*])\*|(?<![\w])_(?=\S)(?P<it2>[^_]+?)(?<=\S)_(?![\w]))
|(?P<strike>~~(?P<st>.+?)~~)
|(?P<fn>\[\^(?P<fid>[^\]\s]+)\])
|(?P<link>\[(?P<lt>[^\]]+)\]\((?P<lu><[^>]+>|[^)\s]+)(?:\s+"[^"]*")?\))
|(?P<ref>(?<![\w.@/])@(?P<rid>[A-Za-z][\w-]*))
""", re.X)


def inline(text, ids, label, fmt=None):
    """Split inline Markdown into segments: dicts with text and formatting flags."""
    fmt = fmt or {}
    out, pos = [], 0
    for m in INLINE.finditer(text):
        if m.start() > pos:
            out.append({**fmt, "text": text[pos:m.start()]})
        if m.group("esc"):
            out.append({**fmt, "text": m.group("esc")[1]})
        elif m.group("code"):
            out.append({**fmt, "text": m.group("code")[1:-1], "code": True})
        elif m.group("bold"):
            out += inline(m.group("bt") or m.group("bt2"), ids, label, {**fmt, "b": True})
        elif m.group("ital"):
            out += inline(m.group("it") or m.group("it2"), ids, label, {**fmt, "i": True})
        elif m.group("strike"):
            out += inline(m.group("st"), ids, label, {**fmt, "strike": True})
        elif m.group("fn"):
            out.append({**fmt, "text": "", "fn": m.group("fid")})
        elif m.group("link"):
            out += inline(m.group("lt"), ids, label, {**fmt, "url": m.group("lu").strip("<>")})
        elif m.group("ref"):
            rid = m.group("rid")
            out.append({**fmt, "text": f"{label} {ids[rid]}" if rid in ids else m.group(0)})
        pos = m.end()
    if pos < len(text):
        out.append({**fmt, "text": text[pos:]})
    return out


def smart_quotes(s, prev):
    out = []
    for ch in s:
        if ch == '"':
            ch = "\u201c" if (not prev or prev.isspace() or prev in "([{\u2018/-") else "\u201d"
        elif ch == "'":
            ch = "\u2018" if (not prev or prev.isspace() or prev in "([{\u201c/-") else "\u2019"
        out.append(ch)
        prev = ch
    return "".join(out), prev


def plain(text, ids, label):
    return "".join(s["text"] for s in inline(text, ids, label))


# ---------------------------------------------------------------------------
# Word writer
# ---------------------------------------------------------------------------
PPR = ("pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs "
       "suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi adjustRightInd "
       "snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment "
       "textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange").split()
RPR = ("rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss imprint noProof snapToGrid "
       "vanish webHidden color spacing w kern position sz szCs highlight u effect bdr shd fitText vertAlign rtl cs "
       "em lang eastAsianLayout specVanish oMath").split()
TCPR = "cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark".split()
TBLPR = ("tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing "
         "tblInd tblBorders shd tblLayout tblCellMar tblLook").split()
RATING = re.compile(r"^\[\[\s*(\d+(?:\.\d+)?)\s*/\s*(\d+)\s*\]\]$")
SYMBOLS = re.compile(r"^[\u25cf\u25cb\u25a0\u25a1\u25d0\s]+$")


class Writer:
    def __init__(self, report, theme, paper="letter"):
        global Document, Pt, Inches, Twips, RGBColor, WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
        global WD_CELL_VERTICAL_ALIGNMENT, WD_STYLE_TYPE, OxmlElement, qn, parse_xml, RT, CT
        try:
            from docx import Document
            from docx.shared import Pt, Inches, Twips, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
            from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
            from docx.enum.style import WD_STYLE_TYPE
            from docx.oxml import OxmlElement, parse_xml
            from docx.oxml.ns import qn
            from docx.opc.constants import RELATIONSHIP_TYPE as RT, CONTENT_TYPE as CT
        except ImportError:
            raise ReportError("python-docx is not installed: run `pip install python-docx matplotlib` "
                              "(or `uv run report.py ...`)")
        self.r, self.t = report, theme
        self.d = Document()
        self.paper = paper
        w, h = PAPER[paper]
        self.cw = w - 2 * MARGIN  # content width, twips
        self.fn_count = 0
        self.fn_part = None
        self.indent = False
        self._prev = ""
        self._page(w, h)
        self._styles()

    # ---- low-level XML helpers ----
    @staticmethod
    def el(tag, **kw):
        e = OxmlElement(tag)
        for k, v in kw.items():
            e.set(qn("w:" + k), str(v))
        return e

    @staticmethod
    def put(parent, child, order):
        name = child.tag.split("}")[1]
        old = parent.find(child.tag)
        if old is not None:
            parent.replace(old, child)
            return child
        for later in order[order.index(name) + 1:]:
            e = parent.find(qn("w:" + later))
            if e is not None:
                e.addprevious(child)
                return child
        parent.append(child)
        return child

    def border(self, side, sz=4, color=None, space=4):
        return self.el(f"w:{side}", val="single", sz=sz, space=space, color=color or self.t["d_rule"])

    def pborder(self, p, **sides):
        pbdr = self.el("w:pBdr")
        for side in ("top", "left", "bottom", "right"):
            if side in sides:
                pbdr.append(self.border(side, *sides[side]))
        self.put(p._p.get_or_add_pPr(), pbdr, PPR)

    def letterspace(self, run, twentieths):
        self.put(run._r.get_or_add_rPr(), self.el("w:spacing", val=twentieths), RPR)

    def shade_cell(self, cell, fill):
        self.put(cell._tc.get_or_add_tcPr(), self.el("w:shd", val="clear", color="auto", fill=fill), TCPR)

    def cell_borders(self, cell, **sides):
        b = self.el("w:tcBorders")
        for side in ("top", "left", "bottom", "right"):
            spec = sides.get(side)
            b.append(self.el(f"w:{side}", val="nil") if spec is None else self.border(side, *spec, space=0))
        self.put(cell._tc.get_or_add_tcPr(), b, TCPR)

    # ---- page and styles ----
    def _page(self, w, h):
        sec = self.d.sections[0]
        sec.page_width, sec.page_height = Twips(w), Twips(h)
        sec.left_margin = sec.right_margin = sec.top_margin = Twips(MARGIN)
        sec.bottom_margin = Twips(1260)
        sec.header_distance = sec.footer_distance = Twips(708)
        sec.different_first_page_header_footer = True

    def _reset(self, name, keep=("outlineLvl", "numPr")):
        st = self.d.styles[name]
        el = st.element
        rpr = el.find(qn("w:rPr"))
        if rpr is not None:
            el.remove(rpr)
        ppr = el.find(qn("w:pPr"))
        if ppr is not None:
            for c in list(ppr):
                if c.tag.split("}")[1] not in keep:
                    ppr.remove(c)
        return st

    def _font(self, st, size, bold=False, italic=False, color=None):
        f = st.font
        f.name = self.t["font"]
        rf = st.element.get_or_add_rPr().find(qn("w:rFonts"))
        rf.set(qn("w:cs"), self.t["font"])
        rf.set(qn("w:eastAsia"), self.t["font"])
        f.size = Pt(size)
        f.bold, f.italic = bold, italic
        f.color.rgb = RGBColor.from_string(color or self.t["d_ink"])

    def _styles(self):
        t = self.t
        S = self.d.styles
        normal = self._reset("Normal")
        self._font(normal, 11)
        pf = normal.paragraph_format
        pf.space_before, pf.space_after, pf.line_spacing = Pt(0), Pt(0), 1.0
        lang = self.r.meta.get("language")
        if lang:
            self.put(normal.element.get_or_add_rPr(), self.el("w:lang", val=lang), RPR)

        body = self._reset("Body Text")
        self._font(body, 11)
        pf = body.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf.space_after, pf.line_spacing = Pt(4), 1.06
        pf.first_line_indent = Twips(250)
        pf.widow_control = True

        for name, size, b, i, before, after in (("Heading 1", 13, True, False, 12, 4),
                                                 ("Heading 2", 11, True, True, 7, 2.5),
                                                 ("Heading 3", 11, False, True, 6, 2)):
            st = self._reset(name)
            self._font(st, size, b, i, t["d_accent"])
            pf = st.paragraph_format
            pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(after), True
            pf.line_spacing = 1.0

        title = self._reset("Title")
        self._font(title, 19, True, False, t["d_ink"])
        title.paragraph_format.space_after = Pt(11)
        title.paragraph_format.line_spacing = 1.0

        cap = self._reset("Caption")
        self._font(cap, 9.5, False, False, t["d_ink"])
        pf = cap.paragraph_format
        pf.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf.space_before, pf.space_after, pf.keep_with_next = Pt(8), Pt(3.5), True

        quote = self._reset("Quote")
        self._font(quote, 13, False, True, t["d_dark"])
        pf = quote.paragraph_format
        pf.left_indent = pf.right_indent = Twips(360)
        pf.space_before, pf.space_after, pf.line_spacing = Pt(8), Pt(2), 1.15

        for name, size, italic, color, align, after in (
                ("Source Note", 7.5, True, t["d_grey"], WD_ALIGN_PARAGRAPH.CENTER, 8),
                ("Footnote Text", 8, False, t["d_mid"], None, 0),
                ("Table Text", 10, False, t["d_ink"], None, 0)):
            st = S[name] if name in [s.name for s in S] else S.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
            st.base_style = S["Normal"]
            self._font(st, size, False, italic, color)
            if align is not None:
                st.paragraph_format.alignment = align
            st.paragraph_format.space_after = Pt(after)
        S["Source Note"].paragraph_format.keep_with_next = False

        for name in ("List Bullet", "List Bullet 2", "List Number", "List Number 2"):
            st = S[name]
            st.paragraph_format.space_after = Pt(2)
            st.paragraph_format.line_spacing = 1.06

    # ---- inline runs ----
    def runs(self, par, text, size=None, color=None, bold=None, italic=None, caps=False, spacing=None,
             smart=True):
        for seg in inline(text, self.r.ids, self.r.label):
            if seg.get("fn"):
                self.footnote_ref(par, seg["fn"])
                continue
            if not seg["text"]:
                continue
            pieces = seg["text"].split("\n")
            for k, piece in enumerate(pieces):
                if k:
                    par.add_run().add_break()
                if not piece:
                    continue
                if smart and not seg.get("code") and self.r.meta.get("smart_quotes", "yes") != "no":
                    piece, self._prev = smart_quotes(piece, self._prev)
                else:
                    self._prev = piece[-1:]
                run = par.add_run(piece)
                f = run.font
                if size:
                    f.size = Pt(size)
                if color:
                    f.color.rgb = RGBColor.from_string(color)
                if bold or seg.get("b"):
                    f.bold = True
                if italic or seg.get("i"):
                    f.italic = True
                if seg.get("strike"):
                    f.strike = True
                if caps:
                    f.all_caps = True
                if spacing:
                    self.letterspace(run, spacing)
                if seg.get("code"):
                    f.name = "Consolas"
                    f.size = Pt((size or 11) - 1.5)
                if seg.get("url"):
                    self.linkify(par, run, seg["url"])

    def linkify(self, par, run, url):
        if url.startswith("#"):
            return
        rid = par.part.relate_to(url, RT.HYPERLINK, is_external=True) if par.part is not None else None
        if rid is None:
            return
        h = OxmlElement("w:hyperlink")
        h.set(qn("r:id"), rid)
        run._r.addprevious(h)
        h.append(run._r)
        run.font.underline = True

    def footnote_ref(self, par, name):
        note = self.r.notes.get(name)
        if note is None:
            run = par.add_run(f"[^{name}]")
            return
        self.fn_count += 1
        n = self.fn_count
        run = par.add_run()
        self.put(run._r.get_or_add_rPr(), self.el("w:vertAlign", val="superscript"), RPR)
        ref = OxmlElement("w:footnoteReference")
        ref.set(qn("w:id"), str(n))
        run._r.append(ref)
        self._prev = "1"
        self._footnote(n, note["text"])

    def _footnote(self, n, text):
        from docx.opc.part import XmlPart
        from docx.opc.packuri import PackURI
        from docx.text.paragraph import Paragraph
        if self.fn_part is None:
            W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            sep = ('<w:footnote w:type="{0}" w:id="{1}"><w:p><w:pPr><w:spacing w:after="0" w:line="240" '
                   'w:lineRule="auto"/></w:pPr><w:r><w:{2}/></w:r></w:p></w:footnote>')
            xml = (f'<w:footnotes xmlns:w="{W}" xmlns:r="{R}">' + sep.format("separator", -1, "separator")
                   + sep.format("continuationSeparator", 0, "continuationSeparator") + "</w:footnotes>")
            self.fn_part = XmlPart(PackURI("/word/footnotes.xml"), CT.WML_FOOTNOTES, parse_xml(xml),
                                   self.d.part.package)
            self.d.part.relate_to(self.fn_part, RT.FOOTNOTES)
        fn = OxmlElement("w:footnote")
        fn.set(qn("w:id"), str(n))
        p = OxmlElement("w:p")
        fn.append(p)
        self.fn_part.element.append(fn)
        p.get_or_add_pPr().style = self.d.styles["Footnote Text"].style_id
        par = Paragraph(p, None)
        r = par.add_run()
        self.put(r._r.get_or_add_rPr(), self.el("w:vertAlign", val="superscript"), RPR)
        r._r.append(OxmlElement("w:footnoteRef"))
        par.add_run(" ")
        saved = self._prev
        self._prev = " "
        for seg in inline(text, self.r.ids, self.r.label):
            if seg.get("text"):
                piece, self._prev = smart_quotes(seg["text"], self._prev)
                run = par.add_run(piece)
                run.font.bold = seg.get("b") or None
                run.font.italic = seg.get("i") or None
        self._prev = saved

    # ---- blocks ----
    def para(self, style="Body Text", align=None):
        p = self.d.add_paragraph(style=style)
        if align:
            p.alignment = align
        self._prev = ""
        return p

    def masthead(self):
        m, t = self.r.meta, self.t
        firm = m.get("firm") or m.get("author") or ""
        label, date = m.get("label", ""), m.get("date", "")
        logo = m.get("logo")
        if firm or label or logo:
            p = self.para("Normal")
            p.paragraph_format.tab_stops.add_tab_stop(Twips(self.cw), WD_TAB_ALIGNMENT.RIGHT)
            if logo:
                path = (self.r.base / logo) if not Path(logo).is_absolute() else Path(logo)
                if not path.exists():
                    raise ReportError(f"logo not found: {logo}")
                p.add_run().add_picture(io.BytesIO(logo_png(path, t["mono"])), width=Inches(1.7))
            elif firm:
                run = p.add_run(firm.upper())
                run.font.bold, run.font.size = True, Pt(9)
                self.letterspace(run, 20)
            if label:
                run = p.add_run("\t" + label.upper())
                run.font.bold, run.font.size = True, Pt(9.5)
                self.letterspace(run, 14)
        if date:
            p = self.para("Normal", WD_ALIGN_PARAGRAPH.RIGHT)
            run = p.add_run(date.upper())
            run.font.size, run.font.color.rgb = Pt(7.5), RGBColor.from_string(t["d_grey"])
            self.letterspace(run, 12)
        if firm or label or date or logo:
            self.d.paragraphs[-1].paragraph_format.space_after = Pt(18)
        prep = m.get("prepared_by") or (f"Prepared by {firm}" if firm else "")
        if prep:
            p = self.para("Normal")
            p.paragraph_format.space_after = Pt(3.5)
            run = p.add_run(prep.upper())
            run.font.size, run.font.color.rgb = Pt(8), RGBColor.from_string(t["d_mid"])
            self.letterspace(run, 18)
        if m.get("title"):
            self.runs(self.para("Title"), m["title"])
        if m.get("subtitle"):
            p = self.para("Normal")
            p.paragraph_format.space_after = Pt(12)
            self.runs(p, m["subtitle"], size=12, italic=True, color=t["d_dark"])

    def header_footer(self):
        m, t = self.r.meta, self.t
        sec = self.d.sections[0]
        sec.first_page_header.is_linked_to_previous = False
        sec.first_page_footer.is_linked_to_previous = False
        left = m.get("firm") or m.get("author") or ""
        right = m.get("short_title") or m.get("title", "")
        p = sec.header.paragraphs[0]
        p.style = self.d.styles["Normal"]
        p.paragraph_format.tab_stops.add_tab_stop(Twips(self.cw), WD_TAB_ALIGNMENT.RIGHT)
        for k, txt in enumerate((left, "\t" + right)):
            run = p.add_run(txt)
            run.font.size, run.font.color.rgb = Pt(8), RGBColor.from_string(t["d_grey"])
            self.letterspace(run, 8)
        self.pborder(p, bottom=(4, t["d_rule"], 4))
        f = sec.footer.paragraphs[0]
        f.style = self.d.styles["Normal"]
        f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.pborder(f, top=(4, t["d_rule"], 4))
        fld = OxmlElement("w:fldSimple")
        fld.set(qn("w:instr"), "PAGE")
        run = f.add_run("1")
        run.font.size, run.font.color.rgb = Pt(8), RGBColor.from_string(t["d_grey"])
        run._r.addprevious(fld)
        fld.append(run._r)

    def caption(self, b):
        p = self.para("Caption")
        run = p.add_run(f"{self.r.label} {b['num']}")
        run.font.bold = True
        if b.get("caption"):
            p.add_run("   ")
            self.runs(p, b["caption"], italic=True, color=self.t["d_dark"])

    def source(self, b):
        txt = " ".join(x for x in (b.get("source"), b.get("note")) if x)
        if txt:
            if b["t"] == "chart" and not SOURCE.match(txt):
                txt = "Source: " + txt
            self.runs(self.para("Source Note"), txt)
        else:
            self.spacer(6)

    def heading(self, b):
        self.runs(self.d.add_paragraph(style=f"Heading {b['rank']}"), b["text"])
        self.indent = False

    def body(self, b):
        p = self.para("Body Text")
        if not self.indent:
            p.paragraph_format.first_line_indent = Twips(0)
        self.runs(p, b["text"])
        self.indent = True

    def lst(self, b):
        style = "List Number" if b["ordered"] else "List Bullet"
        nums = {}
        for level, text, _ in b["items"]:
            name = style + (" 2" if level else "")
            p = self.para(name)
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if b["ordered"]:
                if level not in nums:
                    nums[level] = self.restart(name)
                if nums[level] is not None:
                    numpr = p._p.get_or_add_pPr().get_or_add_numPr()
                    numpr.get_or_add_ilvl().val = 0
                    numpr.get_or_add_numId().val = nums[level]
                if level == 0:
                    nums.pop(1, None)
            self.runs(p, text)
        self.d.paragraphs[-1].paragraph_format.space_after = Pt(6)
        self.indent = False

    def restart(self, style_name):
        try:
            numid = self.d.styles[style_name].element.pPr.numPr.numId.val
            numbering = self.d.part.numbering_part.element
            num = numbering.num_having_numId(numid)
            new = numbering.add_num(num.abstractNumId.val)
            new.add_lvlOverride(ilvl=0).add_startOverride(1)
            return new.numId
        except Exception:
            return None

    def table_shell(self, nrows, widths, borders=True):
        tbl = self.d.add_table(rows=nrows, cols=len(widths))
        tbl.autofit = False
        tblpr = tbl._tbl.tblPr
        self.put(tblpr, self.el("w:tblW", w=sum(widths), type="dxa"), TBLPR)
        b = self.el("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            b.append(self.el(f"w:{side}", val="single", sz=3, space=0, color=self.t["d_rule"]) if borders
                     else self.el(f"w:{side}", val="nil"))
        self.put(tblpr, b, TBLPR)
        mar = self.el("w:tblCellMar")
        for side, v in (("top", 60), ("left", 120), ("bottom", 60), ("right", 120)):
            mar.append(self.el(f"w:{side}", w=v, type="dxa"))
        self.put(tblpr, mar, TBLPR)
        for col, w in zip(tbl.columns, widths):
            col.width = Twips(w)
        for row in tbl.rows:
            trpr = row._tr.get_or_add_trPr()
            trpr.append(self.el("w:cantSplit"))
            for cell, w in zip(row.cells, widths):
                cell.width = Twips(w)
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        return tbl

    def keep_together(self, tbl):
        if len(tbl.rows) <= 18:
            for row in tbl.rows[:-1]:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        p.paragraph_format.keep_with_next = True

    def widths(self, columns):
        weights = []
        for k, col in enumerate(columns):
            longest = max((len(plain(c, self.r.ids, self.r.label)) for c in col), default=4)
            weights.append(min(max(longest, 5), 42) * (1.15 if k == 0 else 1.0))
        total = sum(weights)
        w = [int(self.cw * x / total) for x in weights]
        w[-1] += self.cw - sum(w)
        return w

    def cell_text(self, cell, text, align, bold=False, color=None, size=10):
        p = cell.paragraphs[0]
        p.style = self.d.styles["Table Text"]
        p.alignment = align
        self._prev = ""
        m = RATING.match(text.strip())
        if m:
            filled, total = int(math.floor(float(m.group(1)) + 0.5)), int(m.group(2))
            text = "\u25a0" * filled + "\u25a1" * max(total - filled, 0)
        if text.strip() and SYMBOLS.match(text):
            for ch in text.replace(" ", ""):
                run = p.add_run(ch + " ")
                empty = ch in "\u25cb\u25a1"
                run.font.color.rgb = RGBColor.from_string(self.t["d_light"] if empty else self.t["d_accent"])
                run.font.size = Pt(size - 1)
            return
        self.runs(p, text, size=size, bold=bold or None, color=color)

    def table(self, b):
        if b.get("num"):
            self.caption(b)
        k = len(b["header"])
        rows = [(r + [""] * k)[:k] for r in b["rows"]]
        widths = self.widths([[b["header"][j]] + [r[j] for r in rows] for j in range(k)])
        tbl = self.table_shell(len(rows) + 1, widths)
        A = WD_ALIGN_PARAGRAPH
        aligns = []
        for j in range(k):
            a = b["align"][j] if j < len(b["align"]) else None
            aligns.append({"left": A.LEFT, "right": A.RIGHT, "center": A.CENTER}.get(a) or (A.LEFT if j == 0 else A.CENTER))
        hdr = tbl.rows[0]
        hdr._tr.get_or_add_trPr().append(self.el("w:tblHeader"))
        for j, cell in enumerate(hdr.cells):
            self.shade_cell(cell, self.t["d_head"])
            self.cell_text(cell, b["header"][j], aligns[j], bold=True, color="FFFFFF", size=9.5)
        for i, r in enumerate(rows):
            for j, cell in enumerate(tbl.rows[i + 1].cells):
                if i % 2:
                    self.shade_cell(cell, self.t["d_row"])
                self.cell_text(cell, r[j], aligns[j], bold=(j == 0))
        self.keep_together(tbl)
        self.source(b)
        self.indent = False

    def spacer(self, pts):
        p = self.para("Normal")
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(pts)

    def picture(self, b, png, width_in, alt):
        p = self.para("Normal", WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(4)
        shape = p.add_run().add_picture(io.BytesIO(png), width=Inches(width_in))
        shape._inline.docPr.set("descr", alt[:1000])
        shape._inline.docPr.set("title", (b.get("caption") or "")[:200])

    def chart(self, b):
        try:
            validate_chart(b)
            png = C.render(b, self.t)
        except C.ChartError as e:
            kind = C.resolve(b["type"])
            hint = f"\n  rows: {C.CHARTS[kind]['columns']}\n  run `report.py charts {kind}` for an example" if kind in C.CHARTS else ""
            raise ReportError(f"{self.r.path}:{b['line']}: chart: {e}{hint}")
        self.caption(b)
        kind = C.resolve(b["type"])
        natural = int.from_bytes(png[16:20], "big") / 200  # PNGs are rendered at 200 dpi
        width = min(float(b["opts"].get("width", natural)), self.cw / 1440)
        data = "; ".join(" ".join(str(c) for c in r) for r in b["rows"])
        alt = f"{self.r.label} {b['num']}: {b.get('caption') or kind}. Data: {data}"
        self.picture(b, png, width, alt)
        self.source(b)
        self.indent = False

    def image(self, b):
        path = (self.r.base / b["path"]) if not Path(b["path"]).is_absolute() else Path(b["path"])
        if not path.exists():
            raise ReportError(f"{self.r.path}:{b['line']}: image not found: {b['path']}")
        if b.get("num"):
            self.caption(b)
        width = min(float(b.get("width", 6.0)), self.cw / 1440)
        self.picture(b, path.read_bytes(), width, b.get("caption") or path.stem)
        self.source(b)
        self.indent = False

    def kpi(self, b):
        n = len(b["items"])
        w = [self.cw // n] * n
        w[-1] += self.cw - sum(w)
        tbl = self.table_shell(1, w, borders=False)
        for j, (cell, (big, label)) in enumerate(zip(tbl.rows[0].cells, b["items"])):
            self.cell_borders(cell, left=None if j == 0 else (4, self.t["d_rule"]))
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(1)
            self._prev = ""
            self.runs(p, big, size=22, bold=True, color=self.t["d_accent"])
            q = cell.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.CENTER
            q.paragraph_format.space_after = Pt(5)
            self._prev = ""
            self.runs(q, label, size=8, color=self.t["d_mid"])
        self.spacer(10)
        self.indent = False

    def quote(self, b):
        accent = self.t["d_accent"]
        for k, text in enumerate(b["paras"]):
            p = self.para("Quote")
            self.pborder(p, left=(18, accent, 14))
            self.runs(p, text)
        if b.get("attribution"):
            p = self.para("Normal")
            p.paragraph_format.left_indent = Twips(360)
            p.paragraph_format.space_after = Pt(8)
            self.pborder(p, left=(18, accent, 14))
            self.runs(p, b["attribution"], size=8.5, color=self.t["d_grey"], caps=True, spacing=6)
        else:
            self.d.paragraphs[-1].paragraph_format.space_after = Pt(8)
        self.indent = False

    def callout(self, b):
        tbl = self.table_shell(1, [self.cw])
        cell = tbl.rows[0].cells[0]
        self.shade_cell(cell, self.t["d_row"])
        self.cell_borders(cell, top=(3, self.t["d_rule"]), bottom=(3, self.t["d_rule"]),
                          right=(3, self.t["d_rule"]), left=(16, self.t["d_accent"]))
        mar = self.el("w:tcMar")
        for side, v in (("top", 140), ("left", 200), ("bottom", 140), ("right", 200)):
            mar.append(self.el(f"w:{side}", w=v, type="dxa"))
        self.put(cell._tc.get_or_add_tcPr(), mar, TCPR)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(3)
        self._prev = ""
        self.runs(p, b["title"], size=10, bold=True, caps=True, spacing=6, color=self.t["d_accent"])
        for text in b["paras"] or [""]:
            q = cell.add_paragraph()
            q.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            q.paragraph_format.line_spacing = 1.05
            q.paragraph_format.space_after = Pt(2)
            self._prev = ""
            self.runs(q, text, size=10.5, color=self.t["d_dark"])
        self.keep_together(tbl)
        self.spacer(8)
        self.indent = False

    def grid(self, b):
        if b.get("num"):
            self.caption(b)
        half = self.cw // 2
        cells = b["cells"]
        nrows = math.ceil(len(cells) / 2)
        tbl = self.table_shell(nrows, [half, self.cw - half])
        for k, (title, items) in enumerate(cells):
            cell = tbl.rows[k // 2].cells[k % 2]
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.left_indent = Twips(60)
            self.put(p._p.get_or_add_pPr(), self.el("w:shd", val="clear", color="auto", fill=self.t["d_head"]), PPR)
            self._prev = ""
            self.runs(p, title, size=9.5, bold=True, color="FFFFFF")
            for s in items:
                q = cell.add_paragraph()
                q.paragraph_format.left_indent = Twips(250)
                q.paragraph_format.first_line_indent = Twips(-170)
                q.paragraph_format.space_after = Pt(1.5)
                bullet = q.add_run("\u2022\u00a0\u00a0")
                bullet.font.size, bullet.font.color.rgb = Pt(9), RGBColor.from_string(self.t["d_mid"])
                self._prev = " "
                self.runs(q, s, size=9)
        self.keep_together(tbl)
        self.source(b)
        self.indent = False

    def code(self, b):
        for line in b["text"].split("\n"):
            p = self.para("Normal")
            self.put(p._p.get_or_add_pPr(), self.el("w:shd", val="clear", color="auto", fill=self.t["d_row"]), PPR)
            run = p.add_run(line or " ")
            run.font.name, run.font.size = "Consolas", Pt(9)
        self.spacer(6)
        self.indent = False

    def build(self, out):
        m = self.r.meta
        cp = self.d.core_properties
        cp.title = plain(m.get("title", ""), {}, "")
        cp.author = m.get("firm") or m.get("author") or ""
        cp.subject = m.get("label", "")
        self.masthead()
        self.header_footer()
        for b in self.r.blocks:
            t = b["t"]
            if t == "heading":
                self.heading(b)
            elif t == "para":
                self.body(b)
            elif t == "list":
                self.lst(b)
            elif t == "table":
                self.table(b)
            elif t == "chart":
                self.chart(b)
            elif t == "image":
                self.image(b)
            elif t == "kpi":
                self.kpi(b)
            elif t == "quote":
                self.quote(b)
            elif t == "callout":
                self.callout(b)
            elif t == "grid":
                self.grid(b)
            elif t == "code":
                self.code(b)
            elif t == "pagebreak":
                self.d.add_page_break()
                self.indent = False
        self.d.save(str(out))


def logo_png(path, mono):
    from PIL import Image
    img = Image.open(path).convert("RGBA")
    if mono:
        grey = img.convert("LA")
        lum = grey.getchannel("L").point(lambda v: int(v * 0.55))
        img = Image.merge("RGBA", (lum, lum, lum, img.getchannel("A")))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# ---------------------------------------------------------------------------
# PDF and preview
# ---------------------------------------------------------------------------
def find_soffice():
    for name in ("soffice", "libreoffice"):
        p = shutil.which(name)
        if p:
            return p
    for p in ("/Applications/LibreOffice.app/Contents/MacOS/soffice",
              r"C:\Program Files\LibreOffice\program\soffice.exe"):
        if os.path.exists(p):
            return p
    return None


def to_pdf(docx):
    soffice = find_soffice()
    if not soffice:
        raise ReportError("--pdf needs LibreOffice (soffice); install it or open the .docx in Word and save as PDF")
    profile = tempfile.mkdtemp(prefix="sr-lo-")
    try:
        subprocess.run([soffice, f"-env:UserInstallation={Path(profile).as_uri()}", "--headless",
                        "--convert-to", "pdf", "--outdir", str(docx.parent), str(docx)],
                       check=True, capture_output=True, timeout=240)
    finally:
        shutil.rmtree(profile, ignore_errors=True)
    pdf = docx.with_suffix(".pdf")
    if not pdf.exists():
        raise ReportError("LibreOffice did not write a PDF")
    return pdf


def preview(pdf, cols=4):
    """Render every page, and tile them into one contact sheet (one image to check layout)."""
    if not shutil.which("pdftoppm"):
        raise ReportError("--preview needs poppler's pdftoppm (brew install poppler / apt install poppler-utils)")
    from PIL import Image
    pages_dir = pdf.with_name(pdf.stem + ".pages")
    if pages_dir.exists():
        for f in pages_dir.glob("page-*.png"):
            f.unlink()
    pages_dir.mkdir(exist_ok=True)
    subprocess.run(["pdftoppm", "-png", "-r", "100", str(pdf), str(pages_dir / "page")], check=True, timeout=240)
    files = sorted(pages_dir.glob("page-*.png"))
    thumbs = []
    for f in files:
        im = Image.open(f).convert("RGB")
        im.thumbnail((440, 600))
        thumbs.append(im)
    if not thumbs:
        raise ReportError("pdftoppm produced no pages")
    cols = min(cols, len(thumbs))
    tw, th = max(t.width for t in thumbs), max(t.height for t in thumbs)
    pad = 16
    rows = math.ceil(len(thumbs) / cols)
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (226, 226, 226))
    for k, im in enumerate(thumbs):
        sheet.paste(im, (pad + (k % cols) * (tw + pad), pad + (k // cols) * (th + pad)))
    out = pdf.with_name(pdf.stem + ".preview.png")
    sheet.save(out)
    return out, len(files), pages_dir


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def report_warnings(r, stream=None):
    stream = stream or sys.stderr
    n_err = 0
    for line, kind, msg in r.warnings:
        n_err += kind == "error"
        loc = f"{r.path}:{line}" if line else r.path
        print(f"{loc}: {kind}: {msg}", file=stream)
    return n_err


def cmd_build(a):
    src = Path(a.file)
    if not src.exists():
        raise ReportError(f"no such file: {src}")
    r = Report(src.read_text(encoding="utf-8"), src)
    theme = make_theme(a.theme or r.meta.get("theme", "mono"), a.font or r.meta.get("font", "Georgia"))
    paper = (a.paper or r.meta.get("paper", "letter")).lower()
    if paper not in PAPER:
        raise ReportError(f"paper must be one of {', '.join(PAPER)}")
    errors = run_checks(r)
    if errors or (a.strict and r.warnings):
        raise ReportError(f"{errors} error(s), {len(r.warnings) - errors} warning(s); nothing written")
    out = Path(a.output) if a.output else src.with_suffix(".docx")
    out.parent.mkdir(parents=True, exist_ok=True)
    w = Writer(r, theme, paper)
    w.build(out)
    print(f"wrote {out}  ({len(r.exhibits)} exhibits, {w.fn_count} footnotes, {len(r.warnings)} warnings)")
    if a.pdf or a.preview:
        pdf = to_pdf(out)
        print(f"wrote {pdf}")
        if a.preview:
            sheet, n, pages = preview(pdf)
            print(f"wrote {sheet}  ({n} pages; full-size pages in {pages}/)")
    return 0


def run_checks(r):
    r.check()
    return report_warnings(r)


def cmd_check(a):
    src = Path(a.file)
    r = Report(src.read_text(encoding="utf-8"), src)
    errors = run_checks(r)
    print(f"{src}: {len(r.exhibits)} exhibits, {len(r.notes)} footnotes, "
          f"{errors} error(s), {len(r.warnings) - errors} warning(s)")
    return 1 if errors or (a.strict and r.warnings) else 0


def cmd_new(a):
    dst = Path(a.file)
    if dst.exists() and not a.force:
        raise ReportError(f"{dst} exists; pass --force to overwrite")
    dst.write_text((HERE.parent / "assets" / "template.md").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"wrote {dst}; build it with: python3 {Path(__file__).name} {dst}")
    return 0


def cmd_charts(a):
    if a.name:
        kind = C.resolve(a.name)
        if kind not in C.CHARTS:
            raise ReportError(f"unknown chart '{a.name}'. Known: {', '.join(sorted(C.CHARTS))}")
        c = C.CHARTS[kind]
        print(f"{kind}: {c['about']}\nrows: {c['columns']}\noptions: {c['options'] or '-'}, title, source, id, width\n")
        print("```chart " + kind + "\n" + c["example"] + "\n```")
    else:
        print(C.catalogue())
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] not in ("build", "check", "new", "charts", "-h", "--help", "--version"):
        argv.insert(0, "build")
    ap = argparse.ArgumentParser(prog="report.py", description="Markdown in, consulting-grade Word report out.")
    ap.add_argument("--version", action="version", version=VERSION)
    sub = ap.add_subparsers(dest="cmd")
    b = sub.add_parser("build", help="build the .docx (default)")
    b.add_argument("file")
    b.add_argument("-o", "--output")
    b.add_argument("--pdf", action="store_true", help="also write a PDF (needs LibreOffice)")
    b.add_argument("--preview", action="store_true", help="PDF plus page images and a one-image contact sheet")
    b.add_argument("--theme", help="mono (default), navy, forest, burgundy, teal, slate, or a hex colour")
    b.add_argument("--font", help="body font, default Georgia")
    b.add_argument("--paper", help="letter (default) or a4")
    b.add_argument("--strict", action="store_true", help="treat warnings as errors")
    c = sub.add_parser("check", help="check references, sources and footnotes without building")
    c.add_argument("file")
    c.add_argument("--strict", action="store_true")
    n = sub.add_parser("new", help="start a report from the template")
    n.add_argument("file")
    n.add_argument("--force", action="store_true")
    ch = sub.add_parser("charts", help="list chart types")
    ch.add_argument("name", nargs="?")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 0
    try:
        return {"build": cmd_build, "check": cmd_check, "new": cmd_new, "charts": cmd_charts}[a.cmd](a)
    except (ReportError, C.ChartError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as e:
        print(f"error: {e.cmd[0]} failed: {(e.stderr or b'').decode(errors='replace')[-400:]}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
