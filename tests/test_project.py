"""The project's tests. Run them with tests/run.sh; nothing here writes to the project's own files."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path
from urllib.parse import unquote

import pandas as pd

from raw_figures import figures
from runner import run

ROOT = Path(__file__).resolve().parent.parent
RAW = figures()
TABLES = ["sales_orders", "procurement_orders", "customer_master", "product_master", "supplier_master"]

# Where each document states a figure. Every match must equal the raw-data figure, and each must match at least once.
DOCUMENTS = {
    "README.md": [
        (r"(\d+) of 200 products are priced", "low products"),
        (r"The (\d+) low-markup products earned", "low products"),
        (r"low-markup products earned a ([\d.]+%) margin", "low margin"),
        (r"against ([\d.]+%) on the other 158", "other margin"),
        (r"on the other (\d+)\.", "other products"),
        (r"all ([\d,]+) loss-making orders", "loss orders"),
        (r"completed orders \(([\d,]+) over", "loss orders"),
        (r"a ([\d.]+%) average, spread", "low average discount"),
        (r"evenly from 0% to (\d+%)", "maximum discount"),
        (r"Without discounts, they would earn ([\d.]+%)", "low margin without discounts"),
        (r"Margin on these products \(now ([\d.]+%)\)", "low margin"),
        (r"Subcategory B earned ([\d.]+%)", "B margin"),
        (r"against ([\d.]+%) for subcategories A, C, D and E", "not-B margin"),
        (r"make up (\d+%) of B's revenue", "B low share"),
        (r"of B's revenue, against (\d+%) elsewhere", "not-B low share"),
        (r"other products cost ([\d.]+×) as much", "B cost vs peers"),
        (r"sell for only ([\d.]+×) as much", "B price vs peers"),
        (r"only about (\d+%) higher", "price pass-through"),
        (r"other products \(now ([\d.]+%), against", "B regular margin"),
        (r"other products \(now [\d.]+%, against ([\d.]+%) elsewhere", "not-B regular margin"),
        (r"low-markup products ([\d.]+×), Subcategory B", "low cost vs peers"),
        (r"Subcategory B products ([\d.]+×)", "B cost vs peers"),
        (r"([\d.]+%) of orders ship late", "orders shipped late"),
        (r"late more often: ([\d.]+%) of purchase orders", "East POs late"),
        (r"planned date, against ([\d.]+%) elsewhere", "other POs late"),
    ],
    "analysis/README.md": [
        (r"The (\d+) of 200 products priced", "low products"),
        (r"all ([\d,]+) loss-making completed orders", "loss orders"),
        (r"earned a ([\d.]+%) margin in Jan 2022–Sep 2024, against [\d.]+% on the other", "low margin"),
        (r"against ([\d.]+%) on the other 158 products", "other margin"),
        (r"and a ([\d.]+%) margin\.", "low margin without discounts"),
        (r"identical, ([\d.]+%) mean for both groups", "low average discount"),
        (r"Subcategory B earned a ([\d.]+%) margin", "B margin"),
        (r"against ([\d.]+%) for subcategories A, C, D and E", "not-B margin"),
        (r"margin on non-low-markup products: ([\d.]+%)", "B regular margin"),
        (r"margin on non-low-markup products: [\d.]+% vs ([\d.]+%)", "not-B regular margin"),
        (r"unit COGS vs Category × Subcategory peers: median ([\d.]+×)", "low cost vs peers"),
        (r"unit COGS vs same-category peers: median ([\d.]+×)", "B cost vs peers"),
        (r"B prices ([\d.]+×) peers", "B price vs peers"),
        (r"price passes through (\d+%) of cost", "price pass-through"),
        (r"late shipping \(([\d.]+%)\)", "orders shipped late"),
        (r"suppliers ([\d.]+%) late POs", "East POs late"),
        (r"late POs vs ([\d.]+%)", "other POs late"),
    ],
    "analysis/findings.html": [
        (r"(\d+) of our 200 products", "low products"),
        (r"nothing: a ([\d.]+%) margin", "low margin"),
        (r"against ([\d.]+%) on the rest", "other margin"),
        (r"all ([\d,]+) loss-making orders", "loss orders"),
        (r"completed orders \(([\d,]+) over", "loss orders"),
        (r"\(([\d.]+%) on average for both\)", "low average discount"),
        (r"a discount of up to (\d+%)", "maximum discount"),
        (r"With no discounts they would earn ([\d.]+%)", "low margin without discounts"),
        (r"Subcategory B earns a ([\d.]+%) margin", "B margin"),
        (r"against ([\d.]+%) for the other subcategories", "not-B margin"),
        (r"they are (\d+%) of B's revenue", "B low share"),
        (r"of B's revenue against (\d+%) elsewhere", "not-B low share"),
        (r"which earn ([\d.]+%) against", "B regular margin"),
        (r"which earn [\d.]+% against ([\d.]+%)", "not-B regular margin"),
        (r"regular products \(now ([\d.]+%)", "B regular margin"),
        (r"at a median of ([\d.]+×) their peers", "low cost vs peers"),
        (r"B products ([\d.]+×)", "B cost vs peers"),
        (r"typical B product costs (\d+%) more", "B cost above peers"),
        (r"sells for only (\d+%) more", "B price above peers"),
    ],
}

CHARTS = {  # every label in the chart that carries a figure, built from the raw data
    "finding-1": ["{low products} low-markup products", "Other {other products} products", "{low margin}",
                  "{other margin}", "{low products} low-markup products earn {low margin},",
                  "against {other margin, whole} on the rest"],
    "finding-2": ["{A margin}", "{B margin}", "{C margin}", "{D margin}", "{E margin}"],
    "finding-3": ["{B cost vs peers}", "{B price vs peers}", "B products cost {B cost above peers} more than their peers",
                  "but sell for only {B price above peers} more"],
}


def fill(label):
    return re.sub(r"\{(.+?)\}", lambda m: RAW[m[1]], label)


def svg_labels(path):
    return [unescape(t) for t in re.findall(r"<!-- (.*?) -->", path.read_text(encoding="utf-8"))]


def plain(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    if path.endswith(".html"):
        text = unescape(re.sub(r"<[^>]+>", " ", text))
    return re.sub(r"\s+", " ", text.replace("**", ""))


class ProjectTest(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.copy = Path(cls.tmp.name)
        for folder in ("data", "clean", "analysis"):
            shutil.copytree(ROOT / folder, cls.copy / folder)

    def script(self, path):
        """Run one script in the temporary copy; return its error, or None."""
        p = subprocess.run([sys.executable, path], cwd=self.copy, capture_output=True, text=True,
                           env={**os.environ, "MPLBACKEND": "Agg"})
        return None if p.returncode == 0 else f"{path}: {(p.stderr.strip() or 'no message').splitlines()[-1]}"

    def check(self, expected):
        wrong = [f"{k}: expected {v}, raw data gives {RAW[k]}" for k, v in expected.items() if RAW[k] != v]
        self.report(wrong)

    def report(self, problems):
        if problems:
            self.fail("\n".join(problems))

    def test_01_low_markup_products(self):
        self.check({"products": "200", "low products": "42", "other products": "158", "low margin": "3.6%",
                    "other margin": "43.2%", "loss orders": "1,346", "loss orders outside the low products": "0"})

    def test_02_discounts(self):
        self.check({"low average discount": "12.5%", "other average discount": "12.5%", "maximum discount": "25%",
                    "low margin without discounts": "15.6%", "low loss orders without discounts": "0"})

    def test_03_subcategory_b(self):
        self.check({"B margin": "27.2%", "not-B margin": "38.0%", "B low share": "29%", "not-B low share": "15%",
                    "B regular margin": "36.2%", "not-B regular margin": "44.4%"})

    def test_04_cost_and_price(self):
        self.check({"B cost vs peers": "1.73×", "B price vs peers": "1.21×", "price pass-through": "49%",
                    "low cost vs peers": "1.43×"})

    def test_05_late_deliveries(self):
        self.check({"orders shipped late": "79.6%", "East POs late": "67.8%", "other POs late": "60.5%"})

    def test_06_documents_match_raw_data(self):
        problems = []
        for path, claims in DOCUMENTS.items():
            text = plain(path)
            for pattern, key in claims:
                found = re.findall(pattern, text)
                if not found:
                    problems.append(f"{path}: no sentence found stating '{key}' (looked for /{pattern}/)")
                problems += [f"{path}: {key}: expected {RAW[key]}, document says {f}" for f in found if f != RAW[key]]
        self.report(problems)

    def test_07_cleaning_reproduces_cleaned_files(self):
        shutil.rmtree(self.copy / "clean" / "cleaned")
        try:
            error = self.script("clean/clean.py")
            self.assertIsNone(error, error)
            problems = []
            for t in TABLES:
                new = pd.read_csv(self.copy / "clean" / "cleaned" / f"{t}.csv")
                saved = pd.read_csv(ROOT / "clean" / "cleaned" / f"{t}.csv")
                raw_rows = len(pd.read_csv(ROOT / "data" / f"{t}.csv"))  # pandas skips the blank first line
                if len(new) != raw_rows:
                    problems.append(f"{t}: expected {raw_rows} rows as in data/, clean.py wrote {len(new)}")
                try:
                    pd.testing.assert_frame_equal(new, saved)
                except AssertionError as e:
                    problems.append(f"{t}: clean.py's output differs from the saved file: {' '.join(str(e).split())[:300]}")
                if t == "sales_orders":
                    for flag, want in (("is_completed", 16980), ("ordered_before_launch", 7345)):
                        got = int(new[flag].sum()) if flag in new else "no such column"
                        if got != want:
                            problems.append(f"{flag}: expected {want} rows flagged, found {got}")
            self.report(problems)
        finally:  # later tests use the saved files, whatever happened here
            shutil.copytree(ROOT / "clean" / "cleaned", self.copy / "clean" / "cleaned", dirs_exist_ok=True)

    def test_08_check_scripts_run(self):
        scripts = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "analysis" / "checks").rglob("*.py"))
        self.assertGreaterEqual(len(scripts), 13, "check scripts are missing from analysis/checks/")
        with ThreadPoolExecutor(4) as pool:
            self.report([e for e in pool.map(self.script, scripts) if e])

    def test_09_charts(self):
        problems = []
        for name, labels in CHARTS.items():
            want = [fill(x) for x in labels]
            saved = svg_labels(ROOT / "analysis" / "charts" / f"{name}.svg")
            problems += [f"{name}.svg: expected the label '{w}', found {saved}" for w in want if w not in saved]
            (self.copy / "analysis" / "charts" / f"{name}.svg").unlink()
            error = self.script(f"analysis/charts/{name}.py")
            if error:
                problems.append(error)
                continue
            drawn = svg_labels(self.copy / "analysis" / "charts" / f"{name}.svg")
            problems += [f"{name}.py: expected it to draw '{w}', drew {drawn}" for w in want if w not in drawn]
        self.report(problems)

    def test_10_readme_links(self):
        text = (ROOT / "README.md").read_text(encoding="utf-8")
        prose = re.sub(r"```.*?```", "", text, flags=re.S)
        anchors = {re.sub(r"[^\w\- ]", "", h.lower()).strip().replace(" ", "-")
                   for h in re.findall(r"^#+ (.+)$", prose, flags=re.M)}
        links = re.findall(r"\]\(([^)\s]+)\)", prose)
        self.assertTrue(links, "no links found in README.md")
        problems = []
        for link in links:
            if link.startswith("#"):
                if link[1:] not in anchors:
                    problems.append(f"README.md: no section for the link {link}")
            elif not re.match(r"[a-z]+:", link) and not (ROOT / unquote(link.split("#")[0])).exists():
                problems.append(f"README.md: no file for the link {link}")
        self.report(problems)


if __name__ == "__main__":
    run(ProjectTest, "analysis")
