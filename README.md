# Pool Ledger

On November 26, eleven of seventeen Solana USDC pools got busier. Together they lost $64.76 million of daily turnover. Removing one Manifest pool turns that drop into a $13.59 million gain. Pool Ledger lets readers try that subtraction, inspect the addresses and check whether the result holds under another unit or sample.

[Rolling monitor](https://silang486.github.io/pool-ledger/) · [Submitted demo on X](https://x.com/mingyu834367/status/2129954395194618247) · [Original walkthrough (MP4)](https://silang486.github.io/pool-ledger/demo.mp4)

## Reproduce the three stories

These links open the December 7, 2026 noon UTC archive even after the live window advances. Changes compare consecutive noon-to-noon UTC windows.

| Pinned case | All 17 matched pools | Exclude all 3 stablecoin-only pools |
| --- | --- | --- |
| [Nov 26 · One pool flips the headline](https://silang486.github.io/pool-ledger/#day=2026-11-26&unit=USD) | Manifest USDG / USDC fell $78.35M. Removing only that address leaves **+$13.59M** across 16 pools. | **+$14.94M** or **+218.79K SOL equivalent** across 14 pools. |
| [Nov 10 · USD falls, SOL rises](https://silang486.github.io/pool-ledger/#day=2026-11-10&unit=USD) | **−$1.23M / +8,309 SOL equivalent** | **−$217.70K / +19,013 SOL equivalent** |
| [Nov 23 · When the reversal breaks](https://silang486.github.io/pool-ledger/#day=2026-11-23&unit=USD) | USD **+$2.90M**. Add two newer pools and USD reaches **+$5.17M**, with no one-address reversal. SOL equivalent still reverses. | USD **−$5.37M** across 14 pools and **−$3.11M** across 16. Neither USD sample reverses. |

## Read and share a view

The homepage opens the live USD reversal with the largest absolute aggregate change, or the latest day if none qualify. The three story links select the benchmark edition. The chart, source table, ranking, USD/SOL comparison and cohort check follow the category filter. Diamonds mark single-address reversals. Hover or focus a bar for the delta to two decimal places. On narrow screens scroll the chart horizontally. The button beside **Change** removes the largest reversing address. The selector also lets readers test any other address. The timeline always describes the category before individual omission.

The view link preserves edition, date, unit, category and omitted address. A legacy date-only link to any of the three stories selects the archive. Explicit `edition=live` selects the rolling edition. Live dates that have rolled out display an explanation and the current default. Download a 1200 × 675 PNG or copy an X post with a link to the active view. CSV includes all daily observations for the visible addresses. Clipboard writing works on localhost and HTTPS, with selectable text available as a fallback.

## How CoinGecko API is used

The CoinGecko `/coins/solana/market_chart` endpoint supplies SOL/USD observations. For each hourly pool bar, interpolate the price at the midpoint between the two surrounding observations. Reject unbracketed hours and gaps longer than two hours. Divide the hour’s USD turnover by that price before adding hours together. SOL equivalent measures the same swaps in a common unit. A change of sign can arise from repricing.

## How Solana is used

GeckoTerminal supplies hourly swap turnover and creation times for Solana liquidity pools. Discovery takes the first page of pools containing the canonical USDC mint, sorted by recent USD turnover. Full-history membership requires a creation time before or at the start and exactly one finite, nonnegative hourly volume per address for 29 days. For each of the 28 comparisons, a second calculation admits all discovered pools with the two required days. Both calculations apply the same category filter.

Live pool classification uses both Solana mint addresses against a curated list covering USDC, USDT, USDG and PYUSD. Unknown mints remain included. The frozen source predates mint capture, so the archive identifies its three stablecoin-only pools by their exact pool addresses. Names are display labels. A reversal requires strictly opposite nonzero signs before and after removing one address. Ranking at collection favors recently active pools. Multi-hop swaps may count in more than one pool. Interpret totals as turnover of the selected cohort.

## Local setup and build

Open `index.html` directly for the offline edition. To build from source using Python 3.10 or newer:

```sh
python -m pip install -r requirements.txt
python ledger.py
python -m unittest -v
python -m http.server 8000 --bind 127.0.0.1
```

The builder embeds the report, benchmark archive and JavaScript into `index.html`. `snapshot.json` is the immutable raw benchmark. Before the first successful refresh it also seeds the rolling edition. `python ledger.py --refresh` retrieves new data, validates it and writes `snapshot-live.json` and `index.html`. `python ledger.py` thereafter uses the saved live data without a network request. `--snapshot PATH` selects a different live input. The default build never needs credentials.

For the optional headless browser regression, install `playwright` and its Chromium browser (`python -m playwright install chromium`), then run `python verify_browser.py`. Set `PLAYWRIGHT_CHANNEL=msedge` to use an installed Edge instead. The regression checks both filter modes, clipboard and downloads, and historical links after the case dates roll out.

## Daily GitHub Actions refresh

`.github/workflows/update-daily-data.yml` runs at **12:35 UTC daily** and supports **Run workflow** on the default branch. Configure Pages to use **GitHub Actions**, allow the workflow to write repository contents, and allow deployment to the `github-pages` environment. Configure a repository secret named `COINGECKO_API_KEY` for consistent access. Demo keys use the default API host. For a Pro key set the repository variable `COINGECKO_API_PLAN=pro`. Without a key the collector tries the public host. Endpoint restrictions and rate limits can cause a run to fail.

Local runs read these values from the shell, as listed in `.env.example`. The collector also accepts the older `COINGECKO_DEMO_API_KEY`. Never commit keys. The job rebuilds and tests, checks the archive for changes, commits only the live snapshot and generated HTML, then deploys the static report and original media. A failed collection or test leaves the existing publication in place. The header shows the most recent successfully built data window.

Built with Codex assistance. Data provided by [CoinGecko](https://www.coingecko.com/en/api) and [GeckoTerminal](https://www.geckoterminal.com/solana/pools).
