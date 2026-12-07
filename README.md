# Pool Ledger

Volume can fall while most pools get busier. Pool Ledger lets a Solana market researcher check which addresses drove a daily move, whether one pool can reverse the headline, and whether the conclusion survives a change of unit.

[Live report](https://silang486.github.io/pool-ledger/) · [November 26 case](https://silang486.github.io/pool-ledger/#day=2026-11-26&unit=USD) · [Video walkthrough on X](https://x.com/mingyu834367/status/2129954395194618247) · [Direct MP4](https://silang486.github.io/pool-ledger/demo.mp4)

## One month, four reversals

The December 7 snapshot contains 29 complete days for 17 Solana USDC pools, or 28 consecutive day-over-day comparisons. In four comparisons, dropping a single pool reversed the sign of aggregate USD volume change. This describes the selected addresses during this period.

To test sensitivity to the age requirement, repeat each comparison with all discovered pools that have the two days of data it needs. Three of the four USD reversal days survive. On [November 23](https://silang486.github.io/pool-ledger/#day=2026-11-23&unit=USD), adding two newer addresses removes the reversal. Expand the cohort check on any day to compare the counts, totals and reversal status.

On November 26, **11 of 17 pools increased** while their combined turnover fell **$64.76 million**. One USDG / USDC pool on Manifest fell **$78.35 million**. Remove that address and the other 16 pools show a **$13.59 million increase**. Click “Explore a reversal” to see the largest such case. November 10 provides a different check: the same cohort fell $1.23 million in dollar terms but rose by about 8,309 SOL equivalent.

![Historical volume changes and the November 26 reversal](usd.png)

## Use the report

Select a bar to inspect a day. Diamonds mark days whose sign can be reversed by excluding one address. The timeline keeps the full matched cohort; the exclusion control changes the selected day's totals and table. “Link to this view” preserves the date, unit and excluded address. The CSV export contains all daily observations for all matched pools in both units.

![The other sixteen pools after excluding the largest mover](sol.png)

## Run it

Open `index.html` directly to use the included snapshot offline. For Python 3.10+:

```sh
python -m pip install -r requirements.txt
python ledger.py
python ledger.py --refresh
```

The default command reproduces the report from `snapshot.json`. Refresh retrieves a new first-page cohort and ends the history at the latest completed noon UTC for which a CoinGecko price is available. Public endpoints are rate-limited. The optional Demo API key is read from the shell, as shown in `.env.example`. An older two-day snapshot remains usable and produces one daily comparison.

## How CoinGecko API is used

CoinGecko’s SOL/USD market chart supplies the price observations. For each hourly pool bar, interpolate SOL/USD at the midpoint using the two surrounding prices; reject an unbracketed hour or a gap longer than two hours. Divide that hour’s USD volume by its interpolated price before summing. SOL equivalent describes purchasing-power units and can move in a different direction from USD turnover. It is not a count of SOL transferred.

## How Solana is used

GeckoTerminal provides hourly swap turnover and creation times for individual Solana liquidity pools. Discover the first page of pools containing the canonical Solana USDC mint, requesting descending 24-hour USD volume. Use the pool address for identity and source links. Displayed token names come from upstream.

## Sample and interpretation

Use one fixed cohort across the entire history: require a valid creation date before the first window and exactly one nonnegative, finite observation per address per hour. Keep zero-volume bars supplied by the API. Exclude pools with missing or duplicate hours. Three of the 20 discovered pools were too young for the published 29-day case study. Extending the cohort requirement from two days to 29 changes which addresses qualify.

For each day, sum pool changes and then subtract each individual change in turn. A reversal requires opposite nonzero signs before and after subtraction. It is a sensitivity check, not a causal claim. Ranking at collection time favors recently active venues. Multi-hop swaps can count toward more than one pool. The report does not estimate turnover across the entire network or predict price movements.

Built during the December 2026 Long Tail hackathon window with Codex assistance. Data provided by [CoinGecko](https://www.coingecko.com/en/api) and [GeckoTerminal](https://www.geckoterminal.com/solana/pools).
