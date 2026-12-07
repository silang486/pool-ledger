"""Regression checks with synthetic hourly inputs; the published report uses API data."""
import unittest
from datetime import datetime, timezone
from ledger import analyse, DAY, HOUR


class MatchedWindowsTest(unittest.TestCase):
    def setUp(self):
        start = 1700006400
        def pool(name, daily, born):
            bars = [[start + day*DAY + hour*HOUR, 0, 0, 0, 0, volume]
                    for day, volume in enumerate(daily) for hour in range(24)]
            return {"name":name, "dex":"example", "address":name, "bars":bars,
                    "created":datetime.fromtimestamp(born, timezone.utc).isoformat()}
        self.snapshot = {
            "end":start+3*DAY, "days":3, "retrieved":"fixture",
            "prices":[[(start+i*HOUR)*1000, 2] for i in range(73)],
            "pools":[pool("declining", [10, 10, 2], start), pool("rising", [1, 1, 4], start),
                     pool("younger", [0, 2, 20], start+DAY)]
        }

    def test_later_pool_changes_the_comparison(self):
        result = analyse(self.snapshot)
        self.assertEqual([r["address"] for r in result["rows"]], ["declining","rising"])
        self.assertEqual(result["rows"][0]["SOL"], [120,120,24])
        self.assertEqual([r["count"] for r in result["checks"]], [2,3])
        self.assertEqual(result["checks"][0]["USD"], {"net":0,"reversal":False})
        self.assertEqual(result["checks"][1]["USD"], {"net":312,"reversal":True})

    def test_missing_and_duplicate_hours_do_not_pass_coverage(self):
        for kind in ["missing","duplicate"]:
            with self.subTest(kind=kind):
                bars=self.snapshot["pools"][0]["bars"]
                original=bars.copy()
                if kind=="missing":
                    bars.pop(0)
                else:
                    bars.append(bars[0])
                result=analyse(self.snapshot)
                self.assertEqual([r["address"] for r in result["rows"]], ["rising"])
                self.assertEqual([r["count"] for r in result["checks"]], [1,3])
                bars[:]=original

    def test_missing_sol_price_fails_explicitly(self):
        del self.snapshot["prices"][2:6]
        with self.assertRaisesRegex(ValueError,"SOL/USD coverage"):
            analyse(self.snapshot)


if __name__ == "__main__":
    unittest.main()
