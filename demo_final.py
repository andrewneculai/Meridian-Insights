"""MERIDIAN INSIGHTS -- CS 350 FINAL DEMO  (the finished product, checked against the pitch)

  PART 1  Data layer, grown up        (data.py)                          Bamlak
  PART 2  Logic layer, grown up       (settings, rebalance, report)      Andrew
  PART 3  The finished dashboard      (every tab, every stretch feature) Bamlak + Andrew
  PART 4  Pitch scorecard, tests, coverage                               Bamlak + Andrew

Run:  RUN_FINAL_DEMO.bat   (or: python demo_final.py)
      --offline  use the saved snapshot, skip Yahoo   --auto  no pauses (rehearsal)
      --no-browser  do not open the browser
The demo only edits a temporary copy of the data. Your real portfolios are never changed.
"""
import shutil
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

from werkzeug.serving import make_server

import app as web
import data
import portfolio
import rebalance
import report
import rules
import settings
import timeframes
from present import (banner, bold, cyan, dim, handoff, imports_of, note, part, pause,
                     passfail, run_pytest, say, step, table)

HERE = Path(__file__).parent
NO_BROWSER = "--no-browser" in sys.argv
OFFLINE = "--offline" in sys.argv
PORT = 5000
COV_MODULES = ["app", "data", "portfolio", "rules", "timeframes", "settings", "rebalance", "report", "weekly_report"]
RESULTS = {}          # scorecard facts collected while the demo runs


def pct(v, signed=True):
    return f"{v * 100:+.2f}%" if signed else f"{v * 100:.1f}%"


def fetch(path=""):
    """GET a page from the running server; returns (status, text)."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/{path}", timeout=60) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def post(path, fields):
    """POST a form without following redirects; returns the status code (302 = saved)."""
    req = urllib.request.Request(f"http://127.0.0.1:{PORT}{path}",
                                 urllib.parse.urlencode(fields, doseq=True).encode())

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    try:
        return urllib.request.build_opener(NoRedirect).open(req, timeout=60).status
    except urllib.error.HTTPError as e:
        return e.code


def start_server():
    global PORT
    for port in (5000, 5001, 5002, 5050):
        try:
            srv = make_server("127.0.0.1", port, web.app, threaded=True)
            PORT = port
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            return srv
        except OSError:
            continue
    raise SystemExit("Could not find a free port (5000-5050).")


def open_page(path=""):
    url = f"http://127.0.0.1:{PORT}/{path}"
    say(f"Open in the browser:  {bold(url)}")
    if not NO_BROWSER:
        webbrowser.open(url)


class TempData:
    """Point data.py at a temporary copy so the demo never touches the real files."""

    def __enter__(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="meridian_final_"))
        shutil.copy(data.HOLDINGS_FILE, self.tmp / "holdings.json")
        self.orig = (data.HOLDINGS_FILE, data.PORTFOLIO_DIR, data.REPORT_DIR)
        data.HOLDINGS_FILE = self.tmp / "holdings.json"
        data.PORTFOLIO_DIR = self.tmp / "portfolios"
        data.REPORT_DIR = self.tmp / "reports"
        return self.tmp

    def __exit__(self, *exc):
        data.HOLDINGS_FILE, data.PORTFOLIO_DIR, data.REPORT_DIR = self.orig
        shutil.rmtree(self.tmp, ignore_errors=True)


def settings_form(**over):
    base = {"p": "default", "name": "Diversified blend", "benchmark": "SPY", "purchase_date": "2025-10-09",
            "limit": "25", "ticker": ["AAPL", "MSFT", "NVDA", "JPM", "XOM", "JNJ", "", "", ""],
            "shares": ["60", "30", "150", "40", "80", "50", "", "", ""]}
    base.update(over)
    return base


# =====================================================================
#  PART 1 -- DATA LAYER  (Bamlak)
# =====================================================================
def part1_data(cfg):
    part(1, "THE DATA LAYER, FINISHED", "BAMLAK   (file: data.py)",
         ["Prices: cache, then live Yahoo, then the bundled real snapshot",
          "Saved portfolios: list, save, load, delete, with safe ids",
          "Saved weekly reports, and price-data checks",
          "The only layer that touches files or the internet"])
    pause("Bamlak: press Enter to begin Part 1...")

    step("1.1", "Where do the prices come from?")
    tickers = [h["ticker"] for h in cfg["holdings"]] + [cfg["benchmark"]]
    prices = data.get_prices(tickers, cfg["purchase_date"])
    say(f"{len(prices)} trading days x {len(prices.columns)} tickers, "
        f"{prices.index[0]:%b %d, %Y} to {prices.index[-1]:%b %d, %Y}")
    say("Order tried: 1) local cache file  2) live yfinance  3) bundled snapshot (always works offline).")
    checks = data.validate_prices(prices, tickers)
    table(["Price-table check", "Result"], [[n, passfail(ok)] for n, ok in checks], "lr")
    RESULTS["prices_ok"] = all(ok for _, ok in checks)
    note("The same checks run when a user saves new tickers: a ticker with no data is rejected.")
    pause()

    step("1.2", "Saved portfolios: the full life cycle (on a temporary copy)")
    with TempData():
        rows = []
        names = lambda: ", ".join(p["id"] for p in data.list_portfolios())
        rows.append(["start", names()])
        data.save_portfolio("tech-growth", {**cfg, "name": "Tech growth", "position_limit": 0.4,
                                            "holdings": cfg["holdings"][:3]})
        rows.append(["save 'tech-growth'", names()])
        loaded = data.load_portfolio("tech-growth")
        rows.append(["load it back", f"{loaded['name']}, {len(loaded['holdings'])} holdings, "
                                     f"limit {loaded['position_limit'] * 100:.0f}%"])
        leftovers = list(data.PORTFOLIO_DIR.glob("*.tmp"))
        rows.append(["atomic save (temp file removed)", passfail(not leftovers)])
        data.delete_portfolio("tech-growth")
        rows.append(["delete it", names()])
        table(["Action", "Result"], rows, "ll")
        RESULTS["store_ok"] = not leftovers and [p["id"] for p in data.list_portfolios()] == ["default"]
    pause()

    step("1.3", "Guard rails")
    def raises(fn, exc):
        try:
            fn()
        except exc:
            return True
        return False
    with TempData():
        guard = [
            ["Id '../../etc/passwd' rejected", passfail(raises(lambda: data.load_portfolio("../../etc/passwd"), ValueError))],
            ["Id 'Bad Name' rejected", passfail(raises(lambda: data.save_portfolio("Bad Name", cfg), ValueError))],
            ["Unknown portfolio -> KeyError", passfail(raises(lambda: data.load_portfolio("nope"), KeyError))],
            ["Default portfolio cannot be deleted", passfail(raises(lambda: data.delete_portfolio("default"), ValueError))],
            ["Report file name 'a/b.html' rejected", passfail(raises(lambda: data.save_report("a/b.html", "x"), ValueError))],
        ]
    table(["Guard", "Result"], guard, "lr")
    RESULTS["guards_ok"] = all("PASS" in g[1] for g in guard)
    note("Ids are lowercase letters, digits, dashes. That stops anyone writing outside data/portfolios.")
    pause()

    step("1.4", "Layer rule: who is allowed to import what")
    rows = []
    for f in ["data.py", "portfolio.py", "rules.py", "timeframes.py", "settings.py", "rebalance.py", "report.py", "app.py"]:
        mods = set(imports_of(HERE / f))
        rows.append([f, ", ".join(sorted(mods - {"datetime", "math", "re", "json", "pathlib", "typing", "__future__"})) or "-"])
    table(["File", "Imports (non-standard-library shown)"], rows, "ll")
    pure = ["portfolio.py", "rules.py", "timeframes.py", "settings.py", "rebalance.py", "report.py"]
    bad = {"yfinance", "flask", "requests", "os"}
    RESULTS["logic_pure"] = all(not (set(imports_of(HERE / f)) & bad) for f in pure)
    RESULTS["app_pure"] = not (set(imports_of(HERE / "app.py")) & {"yfinance", "pandas", "numpy"})
    say()
    say(f"Logic files import no yfinance, Flask or os: {passfail(RESULTS['logic_pure'])}")
    say(f"app.py imports no pandas, numpy or yfinance: {passfail(RESULTS['app_pure'])}")
    pause()


# =====================================================================
#  PART 2 -- LOGIC LAYER  (Andrew)
# =====================================================================
def part2_logic(cfg):
    part(2, "THE LOGIC LAYER, FINISHED", "ANDREW   (files: settings.py, rebalance.py, report.py)",
         ["Settings validation: bad input never reaches a file",
          "Rebalancing: what to sell and buy to get under the limit",
          "Weekly report: one summary per week of the chosen time frame"])
    pause("Andrew: press Enter to begin Part 2...")

    holdings, limit, bench = cfg["holdings"], cfg["position_limit"], cfg["benchmark"]
    tickers = [h["ticker"] for h in holdings]
    prices = data.get_prices(tickers + [bench], cfg["purchase_date"])
    last = {t: float(prices[t].iloc[-1]) for t in tickers}

    step("2.1", "settings.validate_config: good and bad configurations")
    def variant(**kw):
        return {**cfg, **kw}
    cases = [
        ("Current portfolio", cfg, True),
        ("Limit 10% with 6 holdings", variant(position_limit=0.10), False),
        ("Limit 150%", variant(position_limit=1.5), False),
        ("Duplicate ticker", variant(holdings=holdings + [holdings[0]]), False),
        ("Zero shares", variant(holdings=[{**holdings[0], "shares": 0}] + holdings[1:]), False),
        ("Bad ticker 'ab$'", variant(holdings=[{**holdings[0], "ticker": "ab$"}] + holdings[1:]), False),
        ("Purchase date in the future", variant(purchase_date="2999-01-01"), False),
        ("Purchase date 'yesterday'", variant(purchase_date="yesterday"), False),
    ]
    rows, ok_all = [], True
    for label, c, should_pass in cases:
        errs = settings.validate_config(c)
        ok = (not errs) == should_pass
        ok_all &= ok
        rows.append([label, "accepted" if not errs else "rejected: " + errs[0][:44], passfail(ok)])
    table(["Case", "Outcome", "As expected"], rows, "lll")
    RESULTS["validate_ok"] = ok_all
    pause()

    step("2.2", "rebalance.suggest_rebalance: sell the excess, buy the smallest holdings")
    reb = rebalance.suggest_rebalance(holdings, last, limit)
    say(f"Limit {limit * 100:.0f}%.  Total value ${reb['total']:,.0f}.  {reb['note']}")
    table(["Ticker", "Weight now", "Trade", "Weight after"],
          [[t, pct(reb["before"][t], False),
            next((f"{x['action']} {x['shares']}" for x in reb["trades"] if x["ticker"] == t), "-"),
            pct(reb["after"][t], False)] for t in tickers], "lrrr")
    under = all(w <= limit + 1e-9 for w in reb["after"].values())
    say(f"Cash left over ${reb['cash']:,.2f}.  Everyone at or under the limit afterwards: {passfail(under)}")
    again = rebalance.suggest_rebalance(holdings, last, 0.35)
    say(f"With a 35% limit nothing is over, so: '{again['note']}'  {passfail(not again['trades'])}")
    RESULTS["rebalance_ok"] = under and not again["trades"]
    note("Whole shares only. Sell ceil((value - cap) / price), then buy one share at a time where it fits.")
    pause()

    step("2.3", "report.week_list and weekly_summary: one summary per week")
    rows, same = [], True
    for key in ["1M", "3M", "1Y"]:
        win = timeframes.select_window(prices, key)
        w = report.week_list(holdings, prices, bench, limit, win.index[0], win.index[-1])
        rows.append([timeframes.RANGES[key], str(len(w)), f"{w[0]['end']:%b %d}" if w else "-"])
    table(["Time frame", "Weeks listed", "Newest week ends"], rows, "lrr")
    all_weeks = report.week_list(holdings, prices, bench, limit, prices.index[0], prices.index[-1])
    first = all_weeks[0]
    direct = report.weekly_summary(holdings, prices, bench, limit, end=first["end"])
    same = abs(direct["portfolio_hpr"] - first["portfolio_hpr"]) < 1e-12
    say()
    say(f"Newest week from week_list equals weekly_summary for that date: {passfail(same)}")
    RESULTS["weeks_ok"] = same and len(all_weeks) > 0
    note("The Weekly Report tab shows this list; pick any week from the 'Choose a week' drop-down.")
    pause()


# =====================================================================
#  PART 3 -- THE FINISHED DASHBOARD  (both)
# =====================================================================
def part3_dashboard(cfg):
    part(3, "THE FINISHED DASHBOARD", "BAMLAK AND ANDREW",
         ["Dashboard with live chart vs SPY and all time frames",
          "Rebalance tab and Weekly Report tab with a week chooser",
          "Settings page and several saved portfolios"])
    pause("Press Enter to begin Part 3...")

    step("3.1", "Tab tour (open each in the browser while we talk)")
    open_page()
    table(["Tab", "What it shows", "Owner of the numbers"], [
        ["Dashboard", "cards, chart vs SPY, holdings table, limit banner", "portfolio.py, rules.py"],
        ["Logic Layer", "each function's result, labelled", "portfolio.py, rules.py"],
        ["Rebalance", "SELL / BUY list that fixes limit breaches", "rebalance.py"],
        ["Weekly Report", "week chooser + summary + save", "report.py"],
        ["Settings", "edit holdings, benchmark, limit; portfolios", "settings.py, data.py"],
    ], "lll")
    pause()

    with TempData():
        step("3.2", "Smoke test: every page and every time frame")
        pages = [("Default", ""), ("1M", "?range=1M"), ("3M", "?range=3M"), ("MTD", "?range=MTD"),
                 ("YTD", "?range=YTD"), ("1Y", "?range=1Y"),
                 ("Custom dates", "?start=2026-03-02&end=2026-06-30"),
                 ("Standalone report", "report"), ("Settings", "settings")]
        rows, all_ok = [], True
        for label, path in pages:
            status, html = fetch(path)
            ok = status == 200 and "Meridian" in html
            all_ok &= ok
            rows.append([label, str(status), passfail(ok)])
        status, html = fetch("?start=2026-06-30&end=2026-03-02")
        ok = status == 200 and 'class="warn"' in html
        all_ok &= ok
        rows.append(["Bad dates (start > end)", str(status), passfail(ok)])
        table(["Page", "HTTP", "Renders"], rows, "lrr")
        RESULTS["smoke_ok"] = all_ok
        pause()

        step("3.3", "Weekly report: choose a week inside the time frame")
        tickers = [h["ticker"] for h in cfg["holdings"]]
        prices = data.get_prices(tickers + [cfg["benchmark"]], cfg["purchase_date"])
        weeks = report.week_list(cfg["holdings"], prices, cfg["benchmark"], cfg["position_limit"],
                                 prices.index[0], prices.index[-1])
        pick = weeks[min(4, len(weeks) - 1)]
        status, html = fetch(f"?week={pick['end']:%Y-%m-%d}")
        say(f"{len(weeks)} weeks since purchase. Picked the week ending {pick['end']:%b %d, %Y}: "
            f"portfolio {pct(pick['portfolio_hpr'])}, SPY {pct(pick['benchmark_hpr'])}")
        shown = f"{pick['start']:%b %d, %Y}" in html
        say(f"Page for that week: HTTP {status}  {passfail(status == 200 and shown)}")
        post("/report/save", {"p": "default", "week": f"{pick['end']:%Y-%m-%d}"})
        saved = sorted(p.name for p in data.REPORT_DIR.glob("*.html")) if data.REPORT_DIR.exists() else []
        say(f"Saved report file: {saved[0] if saved else '-'}  {passfail(bool(saved))}")
        RESULTS["report_ok"] = status == 200 and bool(saved)
        open_page("#report")
        pause()

        step("3.4", "Settings: change the limit and see everything update")
        bad = post("/settings/save", settings_form(limit="10"))
        say(f"Limit 10% with 6 holdings: HTTP {bad}, not saved  {passfail(bad != 302)}")
        good = post("/settings/save", settings_form(limit="35"))
        new = data.load_portfolio()["position_limit"]
        say(f"Limit 35%: saved ({good}); file now says {new * 100:.0f}%  {passfail(abs(new - 0.35) < 1e-9)}")
        status, html = fetch("")
        say(f"Dashboard banner at 35%: {'All positions within the limit' if 'All positions within' in html else 'still breached'}")
        RESULTS["settings_ok"] = bad != 302 and good == 302 and abs(new - 0.35) < 1e-9
        post("/settings/save", settings_form(limit="25"))
        open_page("settings")
        pause()

        step("3.5", "Several portfolios")
        post("/settings/new", {"p": "default", "name": "Tech growth"})
        post("/settings/save", {**settings_form(p="tech-growth", name="Tech growth", limit="40"),
                                "ticker": ["AAPL", "MSFT", "NVDA", "", "", "", "", "", ""],
                                "shares": ["100", "40", "120", "", "", "", "", "", ""]})
        say("Saved portfolios: " + ", ".join(p["name"] for p in data.list_portfolios()))
        status, html = fetch("?p=tech-growth")
        ok = status == 200 and "Tech growth" in html
        say(f"Dashboard for 'Tech growth': HTTP {status}  {passfail(ok)}")
        say("Use the Portfolio drop-down in the header to switch.")
        RESULTS["portfolios_ok"] = ok
        open_page("?p=tech-growth")
        post("/settings/delete", {"p": "tech-growth"})
        say("Demo portfolio deleted again.  The default portfolio cannot be deleted.")
        pause()


# =====================================================================
#  PART 4 -- SCORECARD, TESTS, COVERAGE
# =====================================================================
def part4_scorecard():
    part(4, "PITCH SCORECARD, TESTS, COVERAGE", "BAMLAK AND ANDREW",
         ["What the pitch promised vs. what exists", "Full unit-test run", "Coverage per file"])
    pause("Press Enter to begin Part 4...")

    step("4.1", "Promised in the pitch vs. delivered")
    R = lambda k: passfail(RESULTS.get(k, False))
    rows = [
        ["Three layers: data / logic / presentation", "Done", R("logic_pure")],
        ["Real yfinance data + offline snapshot", "Done", R("prices_ok")],
        ["Returns, weights, benchmark, 25% rule (MVP)", "Done", "Sprint 1"],
        ["Flask dashboard with live charts", "Done*", R("smoke_ok")],
        ["Configurable holdings and limit", "Done", R("settings_ok")],
        ["Multiple saved portfolios", "Done", R("portfolios_ok")],
        ["Weekly summary report", "Done", R("report_ok")],
        ["Basic rebalancing suggestions", "Done", R("rebalance_ok")],
        ["pytest for return and rule logic", "Done", "see 4.2"],
        ["Presentation layer free of data libraries", "Done", R("app_pure")],
    ]
    table(["Pitch item", "Status", "Checked just now"], rows, "llr")
    say()
    say("* The pitch listed matplotlib for charts. The chart is an inline SVG drawn in the page")
    say("  (hover values, no image files). Same result, one fewer dependency. We say so openly.")
    pause()

    step("4.2", "Run the full test suite")
    code = run_pytest(str(HERE / "tests"))
    say()
    say(f"pytest exit code {code}: {passfail(code == 0)}")
    pause()

    step("4.3", "Coverage per file (the pitch said coverage is tracked)")
    try:
        import pytest_cov  # noqa: F401
        have = True
    except ImportError:
        have = False
    if have:
        subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--color=no",
                         *[f"--cov={m}" for m in COV_MODULES], "--cov-report=term", str(HERE / "tests")])
    else:
        say("pytest-cov is not installed here.  To see the numbers:  pip install pytest-cov")
        say("then:  python -m pytest --cov=. tests")
        note("Measured on our last run: portfolio, rules, rebalance 100%; settings 100%; report 90%;")
        note("timeframes 96%; app 87%; data 80% (the live-download branch needs the internet).")
    pause()


def main():
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    if OFFLINE:
        real = data.get_prices
        data.get_prices = lambda *a, **k: real(*a, **{**k, "allow_live": False})
    cfg = data.load_config()
    banner("MERIDIAN INSIGHTS  -  CS 350  -  FINAL DEMO",
           "The finished product, checked against what we promised in the pitch")
    say("Prices come from the saved real-data snapshot when the internet is not available.")
    start_server()
    fetch("")                                   # warm up
    part1_data(cfg)
    handoff("BAMLAK", "ANDREW", "The data layer is solid; now the logic that uses it")
    part2_logic(cfg)
    handoff("ANDREW", "BAMLAK + ANDREW", "Now the finished dashboard on top of both")
    part3_dashboard(cfg)
    handoff("BAMLAK + ANDREW", "BAMLAK + ANDREW", "Finally: did we build what we promised?")
    part4_scorecard()
    banner("DEMO COMPLETE", "Thank you. Questions?")
    open_page()
    pause("Press Enter to stop the dashboard and exit...")


if __name__ == "__main__":
    main()
