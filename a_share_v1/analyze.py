"""Offline CN/CNY daily-close analysis; no orders or network requests."""
import argparse
import json
import math
import statistics as st
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

KINDS = {"index", "dividend", "bond", "etf"}
BASES = {"price", "adjusted", "total_return", "nav"}


def day(value):
    return date.fromisoformat(value)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("numeric values required")
    if not math.isfinite(value) or value <= 0:
        raise ValueError("positive finite values required")
    return float(value)


def analyze(data):
    if data.get("market", "CN") != "CN" or data.get("currency", "CNY") != "CNY":
        raise ValueError("CN/CNY only")
    as_of = day(data["as_of"])
    expected = day(data["last_session"])
    if expected > as_of or as_of > datetime.now(timezone.utc).date():
        raise ValueError("invalid as_of or last_session")
    assets = data["assets"]
    if not isinstance(assets, list) or not assets:
        raise ValueError("assets required")
    reports, seen = [], set()
    for a in assets:
        symbol = a["symbol"]
        if not isinstance(symbol, str) or not symbol.strip() or symbol in seen:
            raise ValueError("unique symbol required")
        seen.add(symbol)
        kind, basis = a["kind"], a["basis"]
        if kind not in KINDS or basis not in BASES:
            raise ValueError("unsupported kind or basis")
        url = urlparse(a["source_url"])
        if url.scheme not in {"https", "http"} or not url.netloc:
            raise ValueError("source URL required")
        fetched = datetime.fromisoformat(a["retrieved_at"].replace("Z", "+00:00"))
        if fetched.tzinfo is None or fetched > datetime.now(timezone.utc):
            raise ValueError("valid retrieval timestamp with timezone required")
        rows = a["rows"]
        dates = [day(r["date"]) for r in rows]
        if len(rows) < 65 or dates != sorted(set(dates)) or dates[-1] != expected:
            raise ValueError(f"{symbol}: require 65+ unique sorted closes ending at last_session")
        if fetched.date() < dates[-1]:
            raise ValueError("retrieval predates last observation")
        closes = [number(r["close"]) for r in rows]
        last = closes[-1]
        ma20, ma60 = st.mean(closes[-20:]), st.mean(closes[-60:])
        prior60 = st.mean(closes[-65:-5])
        trend = "up" if last > ma20 > ma60 and ma60 > prior60 else (
            "down" if last < ma20 < ma60 and ma60 < prior60 else "mixed")
        peak = closes[0]
        drawdown = 0.0
        for close in closes:
            peak = max(peak, close)
            drawdown = max(drawdown, 1 - close / peak)
        returns = [b / x - 1 for x, b in zip(closes, closes[1:])]
        reports.append({"symbol": symbol, "kind": kind, "basis": basis,
                        "source_url": a["source_url"], "retrieved_at": a["retrieved_at"],
                        "observations": len(rows), "first_date": str(dates[0]),
                        "last_date": str(dates[-1]), "close": last,
                        "ma20": ma20, "ma60": ma60, "trend": trend,
                        "return_1_pct": 100 * returns[-1],
                        "return_20_pct": 100 * (last / closes[-21] - 1),
                        "return_60_pct": 100 * (last / closes[-61] - 1),
                        "max_drawdown_pct": 100 * drawdown,
                        "annualized_volatility_pct": 100 * st.stdev(returns) * math.sqrt(252),
                        "support_proxy_20": min(closes[-20:]),
                        "resistance_proxy_20": max(closes[-20:])})
    return {"version": "1.0", "market": "CN", "currency": "CNY",
            "as_of": str(as_of), "last_session": str(expected),
            "provider": data.get("provider", "manual"),
            "credits": data.get("credits"), "assets": reports,
            "limitations": ["Observation-based windows; trading-calendar gaps not verified.",
                            "Price returns exclude distributions unless basis is total_return.",
                            "Volatility assumes 252 sessions; support/resistance are close proxies.",
                            "Source authenticity and actual last session require external verification."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    try:
        report = analyze(json.loads(args.input.read_text(encoding="utf-8")))
        result = json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(result, encoding="utf-8")
        else:
            print(result, end="")
    except (ValueError, KeyError, TypeError, OSError, AttributeError) as exc:
        p.exit(2, f"Invalid input: {exc}\n")


if __name__ == "__main__":
    main()
