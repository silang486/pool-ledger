# Pool Ledger

When trading volume rises or falls in Solana USDC pools, did most venues move together, or did one address drive the headline? Pool Ledger compares consecutive 24-hour windows. Switch units or exclude one pool to see whether the direction or magnitude changes. Each row links to the pool by its Solana address.

[Open the live report](https://silang486.github.io/pool-ledger/) · [Download the 23-second walkthrough](https://raw.githubusercontent.com/silang486/pool-ledger/main/demo.mp4)

Open **index.html** in a browser. The included report uses the real data in **snapshot.json** and works offline. To reproduce the report or collect a newer snapshot with Python 3.10+:

```sh
python -m pip install -r requirements.txt
python ledger.py
python ledger.py --refresh
```

The first command after installation rebuilds from the bundled snapshot. The refresh command needs internet access and waits between public API calls. It exits with an error if the shared time window cannot be verified. The optional environment setting in `.env.example` is read from the shell.

## How CoinGecko API is used

CoinGecko's SOL/USD market chart supplies observed prices for the last three days. Pool Ledger interpolates the midpoint price of each hour and divides that hour's USD turnover by it before summing the two windows. The comparison can therefore be expressed in SOL-equivalent units even for a pool whose tokens do not include SOL. This is a denomination comparison, not a count of SOL actually traded.

## How Solana is used

GeckoTerminal provides observed hourly swap turnover for individual Solana liquidity pools. Discovery is restricted to pools containing the official Solana USDC mint. The first page is requested in descending 24-hour USD volume order. We keep addresses distinct, including when two pools use the same token names. Token names come from the upstream service and do not verify the identity of an issuer.

## Coverage

The report uses 48 completed UTC hours and the same addresses in both windows. The latest boundary is floored to the hour of the most recent available SOL price or collection time, whichever is earlier. Pools created after the start, missing creation times and incomplete volume series are omitted. Missing observations are not filled locally. Source-supplied zero-volume bars are retained.

Selection by today's volume favors today's active pools. Totals describe this sample, not the entire Solana network. Multi-hop routes can produce turnover in multiple pools. The absolute-change share compares one address's change to the sum of all absolute changes; it is not a market share. Excluding a pool is a sensitivity check and does not establish causation.

## Walkthrough

![Matched pools in US dollars](usd.png)

![Pool turnover expressed in SOL](sol.png)

The USD view orders pools by their contribution to the observed change. Switch to SOL equivalent to account for the changing dollar price of SOL. In either view, exclude an address and compare the totals. Expand the table to reconcile the figures.

Original project built during the December 2026 Long Tail hackathon window, with Codex assistance. The offline snapshot is included for reproducibility.

Sources: [CoinGecko API](https://www.coingecko.com/en/api) and [GeckoTerminal](https://www.geckoterminal.com/solana/pools).
