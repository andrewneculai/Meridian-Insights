MERIDIAN INSIGHTS - CS 350 - FINAL SPRINT (the finished product)
================================================================
Presenters: Bamlak  (Part 1: data layer)
            Andrew  (Part 2: logic layer)
            Both    (Part 3: finished dashboard, Part 4: pitch scorecard and tests)
(Change the names in demo_final.py and the slides if you split the parts differently.)

WHAT IS IN THIS FOLDER
  START_DASHBOARD.bat            Double-click: starts the web app and opens it in the browser
  RUN_FINAL_DEMO.bat             The scripted final demo (console + browser)
  RUN_FINAL_DEMO_OFFLINE.bat     Same, but never tries the internet (use this in class if Wi-Fi is doubtful)
  RUN_TESTS.bat                  All 121 unit tests (data, logic, presentation)
  docs\                          Word documents (final walkthrough, Sprint 1 and 2 walkthroughs) and slides
  app.py, templates\             PRESENTATION layer (Flask dashboard)
  portfolio.py, rules.py,
  timeframes.py, rebalance.py,
  report.py, settings.py         LOGIC layer (pure pandas, no internet, no files)
  weekly_report.py               Writes the weekly HTML report(s) to reports\ (schedule it for automatic reports)
  data.py, data\                 DATA layer (yfinance, cache, bundled real snapshot, saved portfolios)
  tests\                         pytest tests for all three layers
  runtime\, libs\                Portable Python 3.12 + libraries, so nothing needs installing
  present.py, demo_final.py      Console helpers and the scripted demo

HOW TO RUN FROM A MEMORY STICK
  1. Copy the whole Meridian_Final folder to the stick (about 130 MB).
  2. On the classroom PC, open the folder and double-click RUN_FINAL_DEMO_OFFLINE.bat
     (or START_DASHBOARD.bat to just show the dashboard).
  3. The browser opens at http://127.0.0.1:5000 . If the port is busy the demo picks the next free one
     and prints the address.
  If the PC has Python installed, the launcher falls back to it (pip install -r requirements.txt).

DEMO FLOW (about 15 minutes; the demo edits a temporary copy, your real data is never changed)
  Part 1 - Bamlak, data layer
    1.1 Where prices come from (cache, live Yahoo, bundled snapshot) + six price-table checks
    1.2 Saved portfolios: save, list, load, delete
    1.3 Guard rails: unsafe ids, default portfolio cannot be deleted, bad report file names
    1.4 Layer rule: which file imports what (logic files import no yfinance / Flask)
  Part 2 - Andrew, logic layer
    2.1 Settings validation: one good case, seven bad ones, each rejected with a clear message
    2.2 Rebalancing: SELL 30 NVDA, BUY JPM / XOM / JNJ, $167 cash left; no trades at a 35% limit
    2.3 Weekly report: 4 weeks in 1M, 13 in 3M, 52 in 1Y; the newest equals weekly_summary
  Part 3 - Both, finished dashboard
    3.1 Tab tour    3.2 Smoke test of every page and time frame    3.3 Choose a week and save the report
    3.4 Settings: impossible limit rejected, 35% saved    3.5 A second portfolio
  Part 4 - Both
    4.1 Pitch scorecard: promised vs delivered, checked live
    4.2 All 121 tests pass    4.3 Coverage per file (needs: pip install pytest-cov)
  Keep the dashboard open for questions. Press Enter in the console to finish.

NOTES
  - Rehearse with:  RUN_FINAL_DEMO.bat --auto --no-browser   (no pauses)
  - The pitch listed matplotlib for charts. The chart is an inline SVG drawn in the page instead
    (hover values, no image files, one fewer dependency). Say so if asked.
  - With internet, prices come live from Yahoo Finance and are cached in data\cache.
    Without it, the bundled real snapshot (Oct 9, 2025 to Oct 9, 2026) is used. Numbers differ slightly when live.
