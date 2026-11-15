"""weekly_report.py: the script that writes a report for every saved portfolio (run weekly)."""
import data
import weekly_report


def _isolate(tmp_path, monkeypatch):
    import shutil
    shutil.copy(data.HOLDINGS_FILE, tmp_path / "holdings.json")
    monkeypatch.setattr(data, "HOLDINGS_FILE", tmp_path / "holdings.json")
    monkeypatch.setattr(data, "PORTFOLIO_DIR", tmp_path / "portfolios")
    monkeypatch.setattr(data, "REPORT_DIR", tmp_path / "reports")
    real = data.get_prices
    monkeypatch.setattr(data, "get_prices", lambda *a, **k: real(*a, **{**k, "allow_live": False}))


def test_writes_one_report_per_portfolio(tmp_path, monkeypatch, capsys):
    _isolate(tmp_path, monkeypatch)
    cfg = data.load_portfolio()
    data.save_portfolio("second", {**cfg, "name": "Second"})
    weekly_report.main(["--offline"])
    files = sorted(p.name for p in (tmp_path / "reports").glob("*.html"))
    assert len(files) == 2
    assert capsys.readouterr().out.count("Wrote") == 2


def test_single_portfolio_option(tmp_path, monkeypatch):
    _isolate(tmp_path, monkeypatch)
    data.save_portfolio("second", {**data.load_portfolio(), "name": "Second"})
    weekly_report.main(["--offline", "--portfolio", "second"])
    assert len(list((tmp_path / "reports").glob("*.html"))) == 1
