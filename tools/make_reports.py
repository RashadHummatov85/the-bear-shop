"""Fill the generated parts of the test report and the traceability matrix.

Reads: docs/source/01_requirements.md (requirement IDs and priorities),
       docs/test_results.csv (written by `pytest --tc-report`),
       docs/coverage.json (written by `pytest --cov-report=json`),
       docs/defect_log.md, tools/test_cases.py (input / expected text).
Writes the parts between <!-- AUTO:name --> markers (and the end marker) in 03 and 04.

Usage: python tools/make_reports.py
"""
import csv
import json
import re
import sys
from collections import OrderedDict, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from test_cases import CASES, TECHNIQUES  # noqa: E402

DOCS = ROOT / "docs"

# requirement -> (use cases, design elements, classes, code modules)
TRACE = {
    "FR-01": ("UC-01", "UCD, SD-01", "AuthService, UserRepo", "catalog.py, web.py"),
    "FR-02": ("UC-01, UC-07, UC-09..11", "UCD, SD-01", "WebApp.owner_only", "web.py"),
    "FR-03": ("UC-02", "SD-02, ERD", "StockService, ProductRepo", "stock.py, repos.py"),
    "FR-04": ("UC-02", "SD-02, DCD (Strategy)", "MinTargetRule", "stock.py"),
    "FR-05": ("UC-02", "SD-02", "StockService, PurchaseService, PriceService", "web.py, stock.py"),
    "FR-06": ("UC-03", "SD-03", "StockService.count", "stock.py"),
    "FR-07": ("UC-02, UC-03", "SD-03, ERD", "MovementRepo", "repos.py"),
    "FR-08": ("UC-11", "SD-08", "StockService.set_levels", "stock.py"),
    "FR-09": ("UC-11", "SD-08", "CatalogService.add_product", "catalog.py"),
    "FR-10": ("UC-02", "–", "StockService.levels", "stock.py"),
    "FR-11": ("UC-07", "SD-02, DCD (Strategy)", "PurchaseService.shopping_list, MinTargetRule", "purchasing.py, stock.py"),
    "FR-12": ("UC-07", "SD-02, SM supplier order", "PurchaseService.send", "purchasing.py"),
    "FR-13": ("UC-08", "SD-06, SM supplier order", "PurchaseService.receive", "purchasing.py"),
    "FR-14": ("UC-08", "SD-06, ERD", "PurchaseService.receive", "purchasing.py"),
    "FR-15": ("UC-08", "SM supplier order", "PurchaseService.is_late, late_items", "purchasing.py"),
    "FR-16": ("UC-09", "SD-06, SM supplier order", "PurchaseService.close_rest, cancel", "purchasing.py"),
    "FR-17": ("UC-11", "SD-08", "PurchaseService.add_supplier", "purchasing.py"),
    "FR-18": ("UC-07", "–", "PurchaseService.supplier_items", "purchasing.py, web.py"),
    "FR-19": ("UC-04", "SD-04, SM customer order", "OrderService.create, CustomerRepo", "orders.py"),
    "FR-20": ("UC-05", "SM customer order, SD-04, SD-05", "OrderService.move, NEXT", "orders.py"),
    "FR-21": ("UC-05", "SD-04 (alt)", "OrderService._check_enough_stock", "orders.py"),
    "FR-22": ("UC-05", "SD-05, SM customer order", "OrderService._take_from_shelf", "orders.py"),
    "FR-23": ("UC-04", "SM customer order", "OrderService.add_item, remove_item", "orders.py"),
    "FR-24": ("UC-05", "ERD (order_events)", "OrderRepo.events", "repos.py"),
    "FR-25": ("UC-06", "SD-05", "OrderService.return_item", "orders.py"),
    "FR-26": ("UC-06", "SD-05", "OrderService.return_item", "orders.py"),
    "FR-27": ("UC-06", "SM customer order", "OrderService.return_item", "orders.py"),
    "FR-28": ("UC-10", "SD-07, ERD (prices)", "PriceService.change, PriceRepo", "prices.py"),
    "FR-29": ("UC-10", "SD-07", "PriceService.change, to_cents", "prices.py, money.py"),
    "FR-30": ("UC-04, UC-10", "SD-04, ERD", "OrderService._add_line", "orders.py"),
    "FR-31": ("UC-10", "–", "margin_percent", "money.py, prices.html"),
    "FR-32": ("UC-07", "–", "PriceService.cost_change", "prices.py"),
    "FR-33": ("UC-02", "–", "StockService.stock_value, OrderService.sales_last_days", "stock.py, orders.py"),
    "FR-34": ("UC-12", "UCD, SM customer order, SD-09", "OrderService.not_picked_up", "orders.py, web.py"),
    "NFR-01": ("all", "Architecture", "–", "all"),
    "NFR-02": ("UC-04", "SD-04", "order_new form", "web.py, order_new.html"),
    "NFR-03": ("UC-01", "SD-01", "AuthService, owner_only", "catalog.py, web.py"),
    "NFR-04": ("UC-05, UC-08", "SD-04, SD-06, ERD (CHECKs)", "services (with con:)", "orders.py, purchasing.py, schema.sql"),
    "NFR-05": ("–", "ERD (cents)", "to_cents, euro", "money.py"),
    "NFR-06": ("–", "Architecture", "repositories", "repos.py"),
    "NFR-07": ("–", "Architecture", "–", ".github/workflows/tests.yml"),
    "NFR-08": ("–", "ERD (customers)", "CustomerRepo", "schema.sql"),
}


def requirements():
    text = (DOCS / "source" / "01_requirements.md").read_text(encoding="utf-8")
    reqs = OrderedDict()
    for m in re.finditer(r"^\| ((?:N?FR)-\d+) \| (.+?) \| ([MSCW]) \|$", text, re.M):
        reqs[m.group(1)] = (m.group(2), m.group(3))
    for m in re.finditer(r"^\| (NFR-\d+) \| (\w+) \| (.+?) \| .+? \| ([MSCW]) \|$", text, re.M):
        reqs[m.group(1)] = (m.group(2) + ": " + m.group(3), m.group(4))
    return reqs


def results():
    rows = list(csv.DictReader(open(DOCS / "test_results.csv", encoding="utf-8")))
    by_tc = OrderedDict()
    for r in sorted(rows, key=lambda r: (r["tc"] or "TC-99", r["test"])):
        t = by_tc.setdefault(r["tc"], {"reqs": r["requirements"].split(), "tech": r["technique"],
                                        "file": r["file"], "test": r["test"], "runs": 0, "passed": 0, "msg": ""})
        t["runs"] += 1
        if r["result"] == "passed":
            t["passed"] += 1
        elif not t["msg"]:
            t["msg"] = r["message"]
    return by_tc


def level(file):
    return "System" if file in ("test_web",) else ("Unit" if file == "test_rules" else "Integration")


def cases_table(by_tc):
    out = ["| ID | Requirement | Technique | Level | Input | Expected result | Actual result | Runs | Pass |",
           "|----|-------------|-----------|-------|-------|-----------------|---------------|------|------|"]
    for tc, t in by_tc.items():
        inp, exp = CASES.get(tc, ("", ""))
        lvl = level(t["file"])
        if t["file"] in ("test_quality", "test_cr01") and tc in ("TC-69", "TC-75", "TC-77", "TC-78", "TC-82"):
            lvl = "System"
        ok = t["passed"] == t["runs"]
        actual = "as expected" if ok else "FAILED: " + t["msg"]
        out.append("| %s | %s | %s | %s | %s | %s | %s | %d/%d | %s |" % (
            tc or "–", ", ".join(t["reqs"]) or "–", t["tech"], lvl, inp, exp, actual,
            t["passed"], t["runs"], "✔" if ok else "✘"))
    return "\n".join(out)


def summary(by_tc):
    runs = sum(t["runs"] for t in by_tc.values())
    passed = sum(t["passed"] for t in by_tc.values())
    tech = defaultdict(int)
    lv = defaultdict(int)
    for tc, t in by_tc.items():
        tech[t["tech"]] += 1
        lv[level(t["file"])] += 1
    lines = ["| | |", "|---|---|",
             "| Test cases (IDs) | %d |" % len(by_tc),
             "| Test runs (with parameters) | %d |" % runs,
             "| Passed | %d |" % passed,
             "| Failed | %d |" % (runs - passed)]
    for k in ("EP", "BVA", "DT", "ST", "UC"):
        lines.append("| %s | %d test cases |" % (TECHNIQUES[k], tech[k]))
    lines.append("")
    lines.append("Result of the last full run: **%s**." % ("all tests passed" if runs == passed else "some tests failed"))
    return "\n".join(lines)


def coverage():
    data = json.load(open(DOCS / "coverage.json", encoding="utf-8"))
    out = ["| Module | Layer | Statements | Missed | Coverage |", "|---|---|---|---|---|"]
    layer = {"web.py": "presentation", "repos.py": "data", "db.py": "data", "seed.py": "demo data"}
    service_stmts = service_miss = 0
    for name, f in sorted(data["files"].items()):
        mod = Path(name).name
        s = f["summary"]
        lay = layer.get(mod, "service")
        if lay == "service":
            service_stmts += s["num_statements"]
            service_miss += s["missing_lines"]
        out.append("| %s | %s | %d | %d | %.0f %% |" % (mod, lay, s["num_statements"], s["missing_lines"], s["percent_covered"]))
    t = data["totals"]
    out.append("| **Total** | | %d | %d | **%.0f %%** |" % (t["num_statements"], t["missing_lines"], t["percent_covered"]))
    svc = 100.0 * (service_stmts - service_miss) / service_stmts
    out.append("")
    out.append("Service layer only: **%.0f %%** (NFR-06 asks for at least 85 %%). The HTML report is in `htmlcov/index.html` after running `run_tests.ps1`." % svc)
    return "\n".join(out)


def defects():
    text = (DOCS / "defect_log.md").read_text(encoding="utf-8")
    return "\n".join(l for l in text.splitlines() if l.startswith("|"))


def matrix(reqs, by_tc):
    tests = defaultdict(list)
    for tc, t in by_tc.items():
        for r in t["reqs"]:
            tests[r].append((tc, t["passed"] == t["runs"]))
    out = ["| Req | Prio | Use case | Design | Class / function | Code module | Test cases | Status |",
           "|-----|------|----------|--------|------------------|-------------|------------|--------|"]
    for rid, (text, prio) in reqs.items():
        if prio == "W":
            continue
        uc, design, cls, code = TRACE.get(rid, ("?", "?", "?", "?"))
        tcs = tests.get(rid, [])
        if tcs:
            status = "✔" if all(ok for _, ok in tcs) else "✘"
            tlist = ", ".join(tc for tc, _ in tcs)
        else:
            status, tlist = "**no test**", "–"
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s |" % (rid, prio, uc, design, cls, code, tlist, status))
    return "\n".join(out)


def gaps(reqs, by_tc):
    covered = {r for t in by_tc.values() for r in t["reqs"]}
    no_test = [r for r, (_, p) in reqs.items() if p != "W" and r not in covered]
    must_missing = [r for r in no_test if reqs[r][1] == "M"]
    unknown = sorted({r for r in covered if r not in reqs})
    no_req = [tc or t["test"] for tc, t in by_tc.items() if not t["reqs"]]
    wont = [r for r, (_, p) in reqs.items() if p == "W"]
    lines = [
        "- **Requirements without a test:** %s." % (", ".join(no_test) if no_test else "none"),
        "- **Must requirements without a test:** %s." % (", ".join(must_missing) if must_missing else "none – every Must requirement is fully traced"),
        "- **Tests without a requirement:** %s." % (", ".join(no_req) if no_req else "none – every test case names at least one requirement"),
        "- **Tests naming an unknown requirement:** %s." % (", ".join(unknown) if unknown else "none"),
        "- **Won't requirements (not implemented on purpose, no tests):** %s." % ", ".join(wont),
    ]
    return "\n".join(lines)


def fill(path, parts):
    text = path.read_text(encoding="utf-8")
    for name, body in parts.items():
        pattern = re.compile(r"<!-- AUTO:%s -->.*?(?:<!-- /AUTO:%s -->|$)" % (name, name), re.S)
        new = "<!-- AUTO:%s -->\n%s\n<!-- /AUTO:%s -->" % (name, body, name)
        if "<!-- /AUTO:%s -->" % name in text:
            text = pattern.sub(lambda m: new, text, count=1)
        else:
            text = text.replace("<!-- AUTO:%s -->" % name, new, 1)
    path.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    reqs = requirements()
    by_tc = results()
    fill(DOCS / "source" / "03_test_plan_report.md",
         {"summary": summary(by_tc), "cases": cases_table(by_tc), "coverage": coverage(), "defects": defects()})
    fill(DOCS / "source" / "04_traceability.md", {"matrix": matrix(reqs, by_tc), "gaps": gaps(reqs, by_tc)})
    print("requirements:", len(reqs), "test cases:", len(by_tc))
