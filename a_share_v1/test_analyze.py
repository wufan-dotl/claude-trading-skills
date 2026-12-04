import copy
import unittest
from datetime import date, timedelta
from analyze import analyze


def fixture():
    rows = [{"date": str(date(2025, 1, 1) + timedelta(days=i)), "close": 100+i}
            for i in range(65)]
    return {"as_of": rows[-1]["date"], "last_session": rows[-1]["date"],
            "provider": "synthetic_test", "credits": None,
            "assets": [{"symbol": "TEST", "kind": "dividend", "basis": "total_return",
                        "source_url": "https://example.org/test", "retrieved_at": "2025-04-01T00:00:00Z",
                        "rows": rows}]}


class Tests(unittest.TestCase):
    def test_up(self):
        r = analyze(fixture())["assets"][0]
        self.assertEqual(r["trend"], "up")
        self.assertAlmostEqual(r["ma20"], 154.5)
        self.assertAlmostEqual(r["ma60"], 134.5)
        self.assertEqual(r["max_drawdown_pct"], 0)
        self.assertAlmostEqual(r["return_20_pct"], (164/144-1)*100)

    def test_down(self):
        d = fixture()
        for i, row in enumerate(d["assets"][0]["rows"]):
            row["close"] = 200-i
        r = analyze(d)["assets"][0]
        self.assertEqual(r["trend"], "down")
        self.assertAlmostEqual(r["max_drawdown_pct"], 32)

    def test_flat(self):
        d = fixture()
        for row in d["assets"][0]["rows"]:
            row["close"] = 100
        r = analyze(d)["assets"][0]
        self.assertEqual(r["trend"], "mixed")
        self.assertEqual(r["annualized_volatility_pct"], 0)

    def test_four_kinds(self):
        d = fixture()
        a = d["assets"][0]
        d["assets"] = [dict(copy.deepcopy(a), symbol=k, kind=k)
                       for k in ("index", "dividend", "bond", "etf")]
        r = analyze(d)
        self.assertEqual(len(r["assets"]), 4)
        self.assertEqual(r["currency"], "CNY")

    def test_short(self):
        d = fixture()
        d["assets"][0]["rows"].pop(0)
        with self.assertRaises(ValueError):
            analyze(d)

    def test_duplicate_date(self):
        d = fixture()
        rows = d["assets"][0]["rows"]
        rows[1]["date"] = rows[0]["date"]
        with self.assertRaises(ValueError):
            analyze(d)

    def test_stale(self):
        d = fixture()
        d["as_of"] = d["last_session"] = "2025-04-01"
        with self.assertRaises(ValueError):
            analyze(d)

    def test_invalid_close(self):
        for value in (0, -1, float("nan"), float("inf"), True, "100"):
            d = fixture()
            d["assets"][0]["rows"][0]["close"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                analyze(d)

    def test_currency(self):
        d = fixture()
        d["currency"] = "USD"
        with self.assertRaises(ValueError):
            analyze(d)

    def test_source(self):
        d = fixture()
        d["assets"][0]["source_url"] = "missing"
        with self.assertRaises(ValueError):
            analyze(d)


if __name__ == "__main__":
    unittest.main()
