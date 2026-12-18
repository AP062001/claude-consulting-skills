"""Tests for skills/strategy-report. Run: python -m unittest discover -s tests -v"""
import contextlib
import io
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "strategy-report"
sys.path.insert(0, str(SKILL / "scripts"))

import charts as C  # noqa: E402
import report as R  # noqa: E402


def run_cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = R.main(list(args))
    return code, out.getvalue(), err.getvalue()


def docx_xml(path, part="word/document.xml"):
    with zipfile.ZipFile(path) as z:
        return z.read(part).decode("utf-8")


class Examples(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_demo_is_clean_and_builds(self):
        src = SKILL / "examples" / "demo.md"
        r = R.Report(src.read_text(encoding="utf-8"), src)
        self.assertEqual(r.check(), [], "the demo should pass its own checker")
        out = self.tmp / "demo.docx"
        code, stdout, stderr = run_cli(str(src), "-o", str(out))
        self.assertEqual(code, 0, stderr)
        xml = docx_xml(out)
        # exhibits numbered in order, references resolved, nothing left unresolved
        captions = re.findall(r"Exhibit (\d+)</w:t>", xml)
        self.assertEqual(sorted(set(int(c) for c in captions)), [1, 2, 3, 4, 5, 6])
        text = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", xml))
        self.assertNotIn("@market", text)
        self.assertIn("(Exhibit 1)", text)
        self.assertIn("criterion (Exhibit 6)", text)
        # real Word headings and a real footnote
        self.assertIn('w:pStyle w:val="Heading1"', xml)
        self.assertIn("w:footnoteReference", xml)
        notes = docx_xml(out, "word/footnotes.xml")
        self.assertIn('w:id="1"', notes)
        self.assertIn("put caveats here", notes)
        # charts embedded as images with alt text
        with zipfile.ZipFile(out) as z:
            self.assertEqual(len([n for n in z.namelist() if n.startswith("word/media/")]), 3)
        self.assertIn('descr="Exhibit 1: The market, by scope of definition', xml)

    def test_template_is_clean_and_builds(self):
        dst = self.tmp / "new.md"
        code, _, err = run_cli("new", str(dst))
        self.assertEqual(code, 0, err)
        r = R.Report(dst.read_text(encoding="utf-8"), dst)
        self.assertEqual(r.check(), [], "the starter template should pass the checker")
        code, _, err = run_cli(str(dst), "--strict")
        self.assertEqual(code, 0, err)
        self.assertTrue(dst.with_suffix(".docx").exists())


    def test_csv_and_inline_data_build_identical_charts(self):
        data = self.tmp / "data"
        data.mkdir()
        (data / "revenue.csv").write_bytes(
            b"\xef\xbb\xbfPeriod,Group A,Group B\r\n"
            b'"Jan, 2025","1,200",3\r\nFeb 2025,2,4\r\n')
        report = ("The data is in @revenue.\n\n```chart line\n"
                  "title: Revenue\nid: revenue\n{}\n```\n\nSource: Fictional data.\n")
        imgs = []
        for name, rows in (
            ("external", "data: data/revenue.csv"),
            ("inline", "| Period | Group A | Group B |\n|---|---|---|\n"
                       "| Jan, 2025 | 1,200 | 3 |\n| Feb 2025 | 2 | 4 |"),
        ):
            with self.subTest(name=name):
                src = self.tmp / f"{name}.md"
                src.write_text(report.format(rows), encoding="utf-8")
                code, _, err = run_cli(str(src), "--strict")
                self.assertEqual(code, 0, err)
                with zipfile.ZipFile(src.with_suffix(".docx")) as doc:
                    pngs = [n for n in doc.namelist() if n.startswith("word/media/")]
                    self.assertEqual(len(pngs), 1)
                    imgs.append(doc.read(pngs[0]))
        self.assertEqual(len(imgs), 2)
        self.assertEqual(imgs[0], imgs[1])

    def test_csv_first_data_row_is_not_dropped(self):
        (self.tmp / "values.csv").write_text("One,2\nTwo,4\n", encoding="utf-8")
        r = R.Report("```chart bar\ndata: values.csv\nhighlight: One\n```\n", self.tmp / "r.md")
        self.assertEqual(r.exhibits[0]["rows"], [["One", "2"], ["Two", "4"]])
        self.assertEqual(r.exhibits[0]["marked"], {0})

    def test_csv_missing_and_mixed_data_report_source_line(self):
        (self.tmp / "available.csv").write_text("One,2\n", encoding="utf-8")
        for data, extra, msg in (
            ("missing.csv", "", "chart data file not found: missing.csv"),
            ("available.csv", "| Label | Value |\n", "cannot combine data: with inline chart rows"),
        ):
            with self.subTest(data=data):
                src = self.tmp / "report.md"
                src.write_text("Intro @revenue.\n\n```chart bar\nid: revenue\n"
                               f"data: {data}\n{extra}```\n\nSource: Fictional data.\n", encoding="utf-8")
                code, _, err = run_cli("check", str(src))
                self.assertEqual(code, 1, err)
                self.assertIn(f"{src}:5: error: {msg}", err)
                code, _, err = run_cli(str(src))
                self.assertEqual(code, 1, err)
                self.assertFalse(src.with_suffix(".docx").exists())

    def test_malformed_csv_is_a_checker_error(self):
        (self.tmp / "invalid.csv").write_text('One,"2\n', encoding="utf-8")
        r = R.Report("```chart bar\ndata: invalid.csv\n```\n", self.tmp / "r.md")
        errors = [(line, msg) for line, kind, msg in r.check() if kind == "error"]
        self.assertEqual(len(errors), 1, errors)
        self.assertEqual(errors[0][0], 2)
        self.assertIn("cannot read chart data file invalid.csv:", errors[0][1])

    def test_theme_and_paper(self):
        src = self.tmp / "t.md"
        src.write_text("---\ntitle: T\ntheme: '#0B6E4F'\npaper: a4\n---\n\nText.\n", encoding="utf-8")
        code, _, err = run_cli(str(src))
        self.assertEqual(code, 0, err)
        xml = docx_xml(src.with_suffix(".docx"))
        self.assertIn('w:w="11906"', xml)  # A4 width in twips
        styles = docx_xml(src.with_suffix(".docx"), "word/styles.xml")
        self.assertIn("0B6E4F", styles)


class Charts(unittest.TestCase):
    def test_every_chart_example_renders(self):
        theme = R.make_theme("mono")
        for name, c in C.CHARTS.items():
            with self.subTest(chart=name):
                spec = R.chart_spec(name, c["example"].split("\n"), 1)
                png = C.render(spec, theme, dpi=60)
                self.assertTrue(png.startswith(b"\x89PNG"))

    def test_aliases_resolve(self):
        for alias, target in C.ALIASES.items():
            self.assertIn(target, C.CHARTS, alias)

    def test_header_row_names_series(self):
        spec = R.chart_spec("line", ["| Year | A | B |", "|---|---|---|", "| 2024 | 1 | 2 |"], 1)
        self.assertEqual(spec["series"], ["A", "B"])
        self.assertEqual(spec["rows"], [["2024", "1", "2"]])

    def test_highlight_marker(self):
        spec = R.chart_spec("bar", ["Peer | 3", "Us | 4 | *"], 1)
        self.assertEqual(spec["marked"], {1})
        self.assertEqual(spec["rows"][1], ["Us", "4"])

    def test_bad_value_is_reported(self):
        spec = R.chart_spec("bar", ["Peer | lots"], 1)
        with self.assertRaises(C.ChartError):
            C.render(spec, R.make_theme())


class Parsing(unittest.TestCase):
    def report(self, text):
        return R.Report(text, "x.md")

    def test_callout_and_quote(self):
        r = self.report("> [!WARNING] Watch this\n> Body text.\n\n> A quote.\n>\n> -- Someone\n")
        callout, quote = r.blocks
        self.assertEqual((callout["t"], callout["title"], callout["paras"]), ("callout", "Watch this", ["Body text."]))
        self.assertEqual((quote["t"], quote["paras"], quote["attribution"]), ("quote", ["A quote."], "Someone"))

    def test_bold_first_line_is_callout_title(self):
        r = self.report("> [!NOTE]\n> **Key risk**\n> Body.\n")
        self.assertEqual(r.blocks[0]["title"], "Key risk")

    def test_caption_after_table(self):
        r = self.report("| a | b |\n|---|---|\n| 1 | 2 |\n\nTable: After the table {#t}\n\nSee @t.\n")
        self.assertEqual(r.exhibits[0]["caption"], "After the table")
        self.assertEqual(r.ids, {"t": 1})

    def test_table_alignment(self):
        r = self.report("| a | b | c |\n|:--|:-:|--:|\n| 1 | 2 | 3 |\n")
        self.assertEqual(r.blocks[0]["align"], ["left", "center", "right"])

    def test_lists(self):
        r = self.report("1. one\n2. two\n   continued\n  - nested\n")
        items = r.blocks[0]["items"]
        self.assertEqual([i[1] for i in items], ["one", "two continued", "nested"])
        self.assertEqual(items[2][0], 1)

    def test_inline(self):
        segs = R.inline("**Bold *both*** and [a link](https://x.org) @e1 and @nope", {"e1": 4}, "Exhibit")
        text = "".join(s["text"] for s in segs)
        self.assertEqual(text, "Bold both and a link Exhibit 4 and @nope")
        self.assertTrue(any(s.get("b") and s.get("i") for s in segs))
        self.assertTrue(any(s.get("url") == "https://x.org" for s in segs))

    def test_email_is_not_a_reference(self):
        segs = R.inline("write to team@example.com", {"example": 1}, "Exhibit")
        self.assertEqual("".join(s["text"] for s in segs), "write to team@example.com")


class Checker(unittest.TestCase):
    def warnings(self, text):
        return [(k, m) for _, k, m in R.Report(text, "x.md").check()]

    def test_flags_problems(self):
        text = ("Intro cites @missing and Exhibit 9[^gone].\n\n"
                "```chart bar\ntitle: Unreferenced\nsourc: typo\nA | 1\n```\n\n"
                "[^unused]: never cited\n")
        msgs = " | ".join(m for _, m in self.warnings(text))
        for expected in ("@missing does not match", "'Exhibit 9' is mentioned", "never referenced",
                         "has no source note", "[^gone] is used but never defined",
                         "[^unused] is defined but never used", "chart option 'sourc'"):
            self.assertIn(expected, msgs)

    def test_errors_stop_the_build(self):
        tmp = Path(tempfile.mkdtemp()) / "bad.md"
        tmp.write_text("```chart nonsense\nA | 1\n```\n", encoding="utf-8")
        code, _, err = run_cli(str(tmp))
        self.assertEqual(code, 1)
        self.assertIn("unknown chart type", err)
        self.assertFalse(tmp.with_suffix(".docx").exists())

    def test_style_checks(self):
        text = "> one\n\n> two\n\nA line with an em dash \u2014 here.\n"
        kinds = self.warnings(text)
        self.assertTrue(any("pull-quotes" in m for _, m in kinds))
        self.assertTrue(any("dash" in m for _, m in kinds))


class Cli(unittest.TestCase):
    def test_charts_listing(self):
        code, out, _ = run_cli("charts")
        self.assertEqual(code, 0)
        for name in C.CHARTS:
            self.assertIn(name, out)
        code, out, _ = run_cli("charts", "stacked100")
        self.assertIn("```chart mix", out)


if __name__ == "__main__":
    unittest.main()
