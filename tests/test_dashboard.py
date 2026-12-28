"""The dashboard's tests: its figures against the raw data, then the built page in Chrome. Pictures go to tests/output/."""
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import raw_dashboard as raw
from raw_figures import figures
from runner import run

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "dashboard"
OUTPUT = ROOT / "tests" / "output"
ORDERS, PURCHASES = raw.load()
MARCH = raw.window("2024-03")

# The agreed values, copied from the dashboard's design: (March 2023, March 2024, status in March 2024).
AGREED = {"revenue": ("394.0k", "394.9k", "Watch"), "margin": ("36.2%", "36.5%", "Watch"),
          "onTimeShipping": ("22.5%", "20.9%", "Off track"), "supplierOnTime": ("44.4%", "44.0%", "Off track"),
          "cancellations": ("3.7%", "5.0%", "Off track"), "spend": ("27.7k", "24.5k", "On track")}
TARGETS = ["Target 420k or more", "Target 38% or more", "Target 90% or more", "Target 85% or more",
           "Target 4% or less", "Target 25k or less"]
FILTERS = [("sales", "category", "Category", "Food"), ("sales", "segment", "Market segment", "B2B"),
           ("orders", "carrier", "Carrier", "CarrierB"), ("orders", "mode", "Shipping mode", "Express"),
           ("orders", "country", "Country", "Japan"), ("suppliers", "region", "Region", "East"),
           ("suppliers", "preferred", "Preferred supplier", "Preferred")]
PAGES = {"sales": ("Sales & margin", ["revenue", "margin", "averageDiscount", "lossOrders"]),
         "orders": ("Orders & shipping", ["onTimeShipping", "cancellations", "shippingDaysLate", "orderCount"]),
         "suppliers": ("Suppliers", ["supplierOnTime", "spend", "supplierDaysLate", "purchasesDue"])}
BARS = {"sales": [("Margin by category", "category", "margin")],
        "orders": [("On-time rate by carrier", "carrier", "onTimeShipping"),
                   ("On-time rate by shipping mode", "mode", "onTimeShipping"),
                   ("Cancellation rate by country", "country", "cancellations")],
        "suppliers": [("On-time rate by region", "region", "supplierOnTime")]}
STATUS_EDGES = [  # target 38% or more, so Watch runs down to 34.2%; target 4% or less, so Watch runs up to 4.4%
    ("margin", 0.38, "On track"), ("margin", 0.3799, "Watch"), ("margin", 0.342, "Watch"), ("margin", 0.3419, "Off track"),
    ("cancellations", 0.04, "On track"), ("cancellations", 0.0401, "Watch"), ("cancellations", 0.044, "Watch"),
    ("cancellations", 0.0441, "Off track"), ("revenue", 420000, "On track"), ("revenue", 378000, "Watch"),
    ("revenue", 377999, "Off track"), ("spend", 25000, "On track"), ("spend", 27500, "Watch"), ("spend", 27501, "Off track"),
    ("onTimeShipping", 0.9, "On track"), ("onTimeShipping", 0.81, "Watch"), ("onTimeShipping", 0.8099, "Off track"),
    ("supplierOnTime", 0.85, "On track"), ("supplierOnTime", 0.765, "Watch"), ("supplierOnTime", 0.7649, "Off track"),
    ("margin", None, None), ("orderCount", 5, None)]


def shown(metric, value):
    if value is None:
        return "No data"
    if metric in ("revenue", "spend"):
        return f"{value / 1000:.1f}k"
    if metric in ("lossOrders", "orderCount", "purchasesDue"):
        return f"{value:,}"
    return f"{value:.1f}" if "DaysLate" in metric else f"{value * 100:.1f}%"


def group_values(rows, field, metric, months=MARCH):
    sales = field not in ("region", "preferred")
    return {k: raw.measures(g if sales else [], [] if sales else g, months)[metric] for k, g in raw.by(rows, field).items()}


def bars(page, orders, purchases):
    rows = purchases if page == "suppliers" else orders
    return {title: [shown(m, v) for v in sorted((v for v in group_values(rows, field, m).values() if v is not None),
                                                reverse=True)] for title, field, m in BARS[page]}


def products(orders):
    out = {}
    for pid, group in raw.by([o for o in orders if o["month"] in MARCH and o["status"] == "Completed"], "product").items():
        out[pid] = (sum(o["revenue"] for o in group), sum(o["profit"] for o in group))
    return out


def suppliers(purchases):
    active = [p for p in purchases if p["due"] in MARCH or p["placed"] in MARCH]
    return {s: raw.measures([], group, MARCH) for s, group in raw.by(active, "supplier").items()}


class DashboardTest(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.addClassCleanup(shutil.rmtree, cls.tmp)
        ask = {"filters": [{f: v} for _, f, _, v in FILTERS], "statuses": [(k, v) for k, v, _ in STATUS_EDGES]}
        p = subprocess.run(["node", "tests/dashboard_metrics.mjs"], cwd=ROOT, input=json.dumps(ask), capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(p.stderr[-800:])
        cls.app = json.loads(p.stdout)

    def same(self, what, expected, found):
        """Every number equal, and missing values missing on both sides."""
        problems = [f"{what}: expected the keys {sorted(expected)}, found {sorted(found)}"] if set(expected) != set(found) else []
        for k in set(expected) & set(found):
            a, b = expected[k], found[k]
            if (a is None) != (b is None) or (a is not None and abs(a - b) > 1e-6 * max(1, abs(a))):
                problems.append(f"{what}: {k}: expected {a}, found {b}")
        return problems

    def report(self, problems):
        if problems:
            self.fail("\n".join(problems[:20]))

    def test_01_agreed_values_match_raw_data(self):
        problems = []
        for i, month in enumerate(("2023-03", "2024-03")):
            real = raw.measures(ORDERS, PURCHASES, [month])
            problems += [f"{month} {k}: agreed {v[i]}, raw data gives {shown(k, real[k])}"
                         for k, v in AGREED.items() if shown(k, real[k]) != v[i]]
        self.report(problems)

    def test_02_every_month_matches_raw_data(self):
        self.assertEqual((raw.MONTHS, "2024-03"), (self.app["months"], self.app["defaultMonth"]))
        problems = []
        for m in raw.MONTHS:
            problems += self.same(m, raw.measures(ORDERS, PURCHASES, [m]), self.app["monthly"][m])
            problems += self.same(f"12 months to {m}", raw.measures(ORDERS, PURCHASES, raw.window(m)), self.app["windows"][m])
            before = f"{int(m[:4]) - 1}{m[4:]}"
            if self.app["yearAgo"][m] != before:
                problems.append(f"year before {m}: expected {before}, found {self.app['yearAgo'][m]}")
        self.report(problems)

    def test_03_losses_match_the_analysis(self):
        self.assertEqual(figures()["loss orders"], f"{self.app['wholePeriodLosses']:,}")

    def test_04_status_rule_at_its_edges(self):
        self.report([f"{k} at {v}: expected {want}, found {got}"
                     for (k, v, want), got in zip(STATUS_EDGES, self.app["statuses"], strict=True) if got != want])

    def test_05_filters(self):
        problems = []
        for (_, field, _, value), got in zip(FILTERS, self.app["filtered"], strict=True):
            supplier = field in ("region", "preferred")
            orders = ORDERS if supplier else raw.keep(ORDERS, **{field: value})
            purchases = raw.keep(PURCHASES, **{field: value}) if supplier else PURCHASES
            problems += self.same(f"{field} = {value}", raw.measures(orders, purchases, ["2024-03"]), got)
        self.report(problems)

    def test_06_breakdowns(self):
        problems = []
        for name, rows, field, metric in (
                ("marginByCategory", ORDERS, "category", "margin"), ("onTimeByCarrier", ORDERS, "carrier", "onTimeShipping"),
                ("onTimeByMode", ORDERS, "mode", "onTimeShipping"), ("cancellationsByCountry", ORDERS, "country", "cancellations"),
                ("onTimeByRegion", PURCHASES, "region", "supplierOnTime")):
            got = [(r["name"], r["value"]) for r in self.app[name]]
            problems += self.same(name, group_values(rows, field, metric), dict(got))
            if [v for _, v in got] != sorted((v for _, v in got), reverse=True):
                problems.append(f"{name}: not sorted highest first")
        self.report(problems)
        self.assertEqual([], self.app["regionsWithoutData"])

    def test_07_products(self):
        want, got = products(ORDERS), self.app["products"]
        problems = self.same("product revenue", {k: v[0] for k, v in want.items()}, {p["id"]: p["revenue"] for p in got})
        problems += self.same("product profit", {k: v[1] for k, v in want.items()}, {p["id"]: p["profit"] for p in got})
        problems += self.same("product margin", {k: v[1] / v[0] for k, v in want.items()}, {p["id"]: p["margin"] for p in got})
        if [p["profit"] for p in got] != sorted(p["profit"] for p in got):
            problems.append("products: not sorted lowest profit first")
        self.report(problems)

    def test_08_suppliers(self):
        want, got = suppliers(PURCHASES), {s["id"]: s for s in self.app["suppliers"]}
        problems = []
        for ours, theirs in (("purchasesDue", "due"), ("supplierOnTime", "onTime"), ("spend", "spend")):
            problems += self.same(f"supplier {theirs}", {k: v[ours] for k, v in want.items()}, {k: v[theirs] for k, v in got.items()})
        counts = {v["purchasesDue"] for v in want.values()}
        self.assertTrue({4, 5} <= counts, f"no supplier sits on the few-orders edge: {counts}")
        problems += [f"{k}: {v['purchasesDue']} orders due, few orders is {got[k]['few']}"
                     for k, v in want.items() if got[k]["few"] != (v["purchasesDue"] < 5)]
        self.report(problems)
        self.assertIsNone(self.app["suppliersWithoutData"])

    def test_09_data_file_is_up_to_date(self):
        shutil.copytree(ROOT / "clean" / "cleaned", self.tmp / "clean" / "cleaned")
        (self.tmp / "dashboard" / "src").mkdir(parents=True)
        shutil.copy(APP / "export_data.py", self.tmp / "dashboard")
        p = subprocess.run([sys.executable, str(self.tmp / "dashboard" / "export_data.py")], capture_output=True, text=True)
        self.assertEqual(0, p.returncode, p.stderr[-500:])
        self.assertTrue((self.tmp / "dashboard" / "src" / "data.json").read_bytes() == (APP / "src" / "data.json").read_bytes(),
                        "dashboard/src/data.json is out of date: run python dashboard/export_data.py")

    def test_10_page(self):
        self.assertTrue((APP / "node_modules").exists(), "run npm ci in dashboard/ first")
        dist = self.tmp / "dist"
        for command in (["npx", "tsc", "-b"], ["npx", "vite", "build", "--logLevel", "error", "--outDir", str(dist)]):
            p = subprocess.run(command, cwd=APP, capture_output=True, text=True)
            self.assertEqual(0, p.returncode, (p.stdout + p.stderr)[-1500:])

        now, before = (raw.measures(ORDERS, PURCHASES, [m]) for m in ("2024-03", "2023-03"))
        pages = {}
        for key, (_, metrics) in PAGES.items():
            def view(orders, purchases):
                real = raw.measures(orders, purchases, ["2024-03"])
                return {"values": {m: shown(m, real[m]) for m in metrics}, "bars": bars(key, orders, purchases)}
            pages[key] = view(ORDERS, PURCHASES) | {"filters": []}
            for page, field, label, value in FILTERS:
                if page != key:
                    continue
                o, p = (ORDERS, raw.keep(PURCHASES, **{field: value})) if key == "suppliers" else (raw.keep(ORDERS, **{field: value}), PURCHASES)
                rows = {"sales": lambda: len(products(o)), "suppliers": lambda: len(suppliers(p))}.get(key)
                pages[key]["filters"].append(view(o, p) | {"label": label, "option": value} | ({"rows": rows()} if rows else {}))
        pid, (revenue, profit) = min(products(ORDERS).items(), key=lambda x: x[1][1])
        product = next(p for p in raw.read("product_master") if p["Product_ID"] == pid)
        number = lambda x: f"{x:,.0f}".replace("-", "−")
        pages["sales"]["firstRow"] = [f"{product['Product_Name']} {pid}", product["Category"], number(revenue), number(profit),
                                      f"{profit / revenue * 100:.1f}%".replace("-", "−")]
        pages["suppliers"]["few"] = sum(s["purchasesDue"] < 5 for s in suppliers(PURCHASES).values())
        def change(k):
            size = (now[k] / before[k] - 1) * 100 if k in ("revenue", "spend") else (now[k] - before[k]) * 100
            return f"{size:+.1f}{'%' if k in ('revenue', 'spend') else ' pts'} vs Mar 2023".replace("-", "−")

        year = [o for o in ORDERS if o["month"] in MARCH]
        zero = next((c, m, n) for (c, m, n) in sorted({(o["carrier"], o["mode"], o["country"]) for o in year})
                    if raw.measures(raw.keep(year, carrier=c, mode=m, country=n), [], MARCH)["cancellations"] == 0)
        want = {
            "changes": [change(k) for k in AGREED],
            "zero": {"filters": list(zip(("Carrier", "Shipping mode", "Country"), zero))},
            "overview": {k: v[1] for k, v in AGREED.items()}, "lastYear": {k: v[0] for k, v in AGREED.items()},
            "statuses": {k: v[2] for k, v in AGREED.items()}, "targets": TARGETS, "pages": pages,
            "dials": {k: now[k] for k in ("onTimeShipping", "supplierOnTime")},
            "months": {k: [raw.measures(ORDERS, PURCHASES, [m])[k] for m in MARCH] for k in AGREED},
            "trend": [shown("revenue", raw.measures(ORDERS, PURCHASES, [m])["revenue"]) for m in MARCH[-2:]],
            "pageOf": {m: f"{title}, March 2024" for title, ms in PAGES.values() for m in ms[:2]},
            "aprilRevenue": shown("revenue", raw.measures(ORDERS, PURCHASES, ["2024-04"])["revenue"]),
        }

        class Quiet(SimpleHTTPRequestHandler):
            def log_message(self, *_):
                pass

        OUTPUT.mkdir(exist_ok=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(dist)))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            p = subprocess.run(["node", "tests/dashboard_ui.mjs", f"http://127.0.0.1:{server.server_port}", str(OUTPUT)],
                               cwd=ROOT, input=json.dumps(want), capture_output=True, text=True, timeout=120)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual((0, ""), (p.returncode, p.stdout.strip()), p.stdout.strip() + p.stderr[-800:])


if __name__ == "__main__":
    run(DashboardTest, "dashboard")
