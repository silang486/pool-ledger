"""Regression checks with synthetic hourly inputs; the published report uses API data."""
import unittest
import json
import math
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from ledger import ARCHIVE, ROOT, USDC, stable_only, render, main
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


class BenchmarkTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = json.loads(ARCHIVE.read_bytes())
        cls.report = analyse(cls.raw)

    def changes(self, day, filter_stable=False, unit="USD"):
        i = next(i for i, d in enumerate(self.report['dates']) if d.startswith(day))
        return {p['address']: p[unit][i] - p[unit][i-1] for p in self.report['rows']
                if not filter_stable or not p['stable']}

    def test_stable_classification_uses_identity(self):
        stable = [p for p in self.raw['pools'] if stable_only(p)]
        self.assertEqual(sorted(p['name'] for p in stable), ['USDG / USDC','USDT / USDC','USDT / USDC'])
        self.assertFalse(stable_only({'address':'unknown','name':'USDG / USDC'}))
        for order in [(USDC,'Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB'),
                      ('2u1tszSeqZ3qBWF3uNGPFc8TzMk2tdiwknnRMWGWjGWH',USDC)]:
            self.assertTrue(stable_only({'mints':order}))
        self.assertFalse(stable_only({'mints':[USDC,'unknown']}))

    def test_november_26_two_distinct_exclusions(self):
        all_pools = self.changes('2026-11-26')
        self.assertEqual((len(all_pools), sum(n>0 for n in all_pools.values())), (17,11))
        self.assertAlmostEqual(math.fsum(all_pools.values()), -64761446.95, places=2)
        self.assertAlmostEqual(all_pools.pop('EXMcKF76kmBUH8xZ5fi1jv3ezh3eVQCeL4rQbpjCRxvF'), -78350616.66, places=2)
        self.assertAlmostEqual(math.fsum(all_pools.values()), 13589169.71, places=2)
        rows = self.changes('2026-11-26', True)
        self.assertEqual(len(rows), 14)
        self.assertAlmostEqual(math.fsum(rows.values()), 14941135.43, places=2)
        self.assertAlmostEqual(math.fsum(self.changes('2026-11-26',True,'SOL').values()),218793.11,places=2)

    def test_november_10_changes_sign_in_both_categories(self):
        for filtered, usd, sol in [(False,-1230032.67,8308.85),(True,-217697.23,19012.73)]:
            for u, n in [('USD',usd),('SOL',sol)]:
                self.assertAlmostEqual(math.fsum(self.changes('2026-11-10',filtered,u).values()),n,places=2)

    def test_november_23_usd_counterexample(self):
        j = next(i for i,d in enumerate(self.report['dates']) if d.startswith('2026-11-23'))-1
        for filtered, field, count, full_net, wide_net, full_flip, sol_flip in [
                (False,'checks',19,2904991.86,5167433.97,True,True),
                (True,'nonstableChecks',16,-5374727.20,-3112285.09,False,False)]:
            wide = self.report[field][j]
            changes = self.changes('2026-11-23',filtered)
            net=math.fsum(changes.values())
            self.assertAlmostEqual(net,full_net,places=2)
            self.assertEqual(any(net*(net-x)<0 for x in changes.values()),full_flip)
            self.assertEqual(wide['count'],count)
            self.assertAlmostEqual(wide['USD']['net'],wide_net,places=2)
            self.assertFalse(wide['USD']['reversal'])
            self.assertEqual(wide['SOL']['reversal'],sol_flip)

    def test_production_build(self):
        live_path = ROOT / 'snapshot-live.json'
        live = json.loads(live_path.read_bytes()) if live_path.exists() else self.raw
        page = render(live,self.raw)
        self.assertEqual(page,(ROOT/'index.html').read_text(encoding='utf-8'))
        self.assertNotIn('/*APP*/',page)
        self.assertNotIn('/*REPORT*/null',page)
        for day in ['2026-11-26','2026-11-10','2026-11-23']:
            self.assertIn(f'data-case="{day}"',page)

    def test_refresh_preserves_archive_and_validates_before_writing(self):
        # A short real-data window excludes all three November stories.
        shortened = dict(self.raw,days=3)
        original = ARCHIVE.read_bytes()
        with TemporaryDirectory() as folder:
            path, output = Path(folder)/'live.json', Path(folder)/'index.html'
            argv=['ledger.py','--refresh','--snapshot',str(path),'--output',str(output)]
            with patch('sys.argv',argv),patch('ledger.collect',return_value=shortened): main()
            before=output.read_bytes()
            data=json.loads(re.search(r'const bundle = (.*?);\n', before.decode().replace('\r\n','\n')).group(1))
            self.assertEqual(len(data['live']['dates']),3)
            self.assertEqual(len(data['archive']['dates']),29)
            with patch('sys.argv',argv),patch('ledger.collect',return_value=dict(shortened,prices=[])):
                with self.assertRaises(ValueError): main()
            self.assertEqual(before,output.read_bytes())
            self.assertEqual(json.loads(path.read_bytes()),shortened)
        self.assertEqual(ARCHIVE.read_bytes(),original)


if __name__ == "__main__":
    unittest.main()
