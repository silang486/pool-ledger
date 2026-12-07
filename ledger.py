"""Compare consecutive 24-hour windows for a matched sample of Solana USDC pools."""
import argparse
import bisect
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests


ROOT = Path(__file__).resolve().parent
USDC = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
GECKO = "https://api.geckoterminal.com/api/v2/networks/solana"
HOUR = 3600


def iso(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def fetch(url, params, headers=None):
    for attempt in range(4):
        response = requests.get(url, params=params, headers=headers, timeout=25)
        if response.status_code != 429 or attempt == 3:
            response.raise_for_status()
            return response.json()
        retry = response.headers.get("Retry-After", "")
        time.sleep(max(15 * (attempt + 1), int(retry) if retry.isdigit() else 0))


def collect():
    key = os.getenv("COINGECKO_DEMO_API_KEY")
    prices = fetch("https://api.coingecko.com/api/v3/coins/solana/market_chart",
                   {"vs_currency": "usd", "days": 3},
                   {"x-cg-demo-api-key": key} if key else {})["prices"]
    end = int(min(time.time(), prices[-1][0] / 1000)) // HOUR * HOUR
    pool_url = f"{GECKO}/tokens/{USDC}/pools"
    pools = fetch(pool_url, {"page": 1, "sort": "h24_volume_usd_desc"})["data"]
    result = []
    for pool in pools:
        attrs = pool["attributes"]
        addr = attrs["address"]
        rel = pool["relationships"]
        if "solana_" + USDC not in [rel[k]["data"]["id"] for k in ("base_token", "quote_token")]:
            raise ValueError("Unexpected token returned by discovery")
        bars = []
        created = attrs.get("pool_created_at")
        if created and datetime.fromisoformat(created.replace("Z","+00:00")).timestamp() <= end - 48 * HOUR:
            time.sleep(5)
            bars = fetch(f"{GECKO}/pools/{addr}/ohlcv/hour",
                         {"aggregate": 1, "limit": 50, "before_timestamp": end, "currency": "usd",
                          "include_empty_intervals": "true"})["data"]["attributes"]["ohlcv_list"]
        result.append({"name": attrs["name"], "address": addr, "dex": rel["dex"]["data"]["id"],
                       "created": attrs.get("pool_created_at"), "bars": bars})
    if not result:
        raise ValueError("Pool discovery was empty")
    return {"end": end, "retrieved": iso(time.time()), "prices": prices, "pools": result,
            "discovery": pool_url + "?page=1&sort=h24_volume_usd_desc"}


def analyse(snapshot):
    end = snapshot["end"]
    start = end - 48 * HOUR
    price_points = sorted((t / 1000, p) for t, p in snapshot["prices"] if math.isfinite(p) and p > 0)
    ticks = [t for t, _ in price_points]
    denominators = {}
    for hour in range(start, end, HOUR):
        mid = hour + HOUR / 2
        idx = bisect.bisect_left(ticks, mid)
        if not 0 < idx < len(ticks) or ticks[idx] - ticks[idx-1] > 2 * HOUR:
            raise ValueError("CoinGecko hourly SOL/USD coverage is incomplete")
        t0, p0 = price_points[idx-1]
        t1, p1 = price_points[idx]
        denominators[hour] = p0 + (p1-p0) * (mid-t0) / (t1-t0)
    rows, excluded = [], []
    seen = set()
    for pool in snapshot["pools"]:
        if pool["address"] in seen:
            raise ValueError("Duplicate pool in discovery")
        seen.add(pool["address"])
        volumes = {b[0]: b[5] for b in pool["bars"] if start <= b[0] < end}
        reason = ""
        if not pool.get("created") or datetime.fromisoformat(pool["created"].replace("Z","+00:00")).timestamp() > start:
            reason = "Pool age does not cover both windows"
        elif set(volumes) != set(denominators) or any(not math.isfinite(v) or v < 0 for v in volumes.values()):
            reason = "Incomplete or invalid hourly volume"
        if reason:
            excluded.append({"name":pool["name"],"address":pool["address"],"reason":reason})
            continue
        row = {k: pool[k] for k in ("name","address","dex")}
        for unit in ("USD","SOL"):
            values = [volumes[t] if unit == "USD" else volumes[t]/p for t,p in denominators.items()]
            row[unit] = [sum(values[:24]),sum(values[24:])]
        rows.append(row)
    if not rows:
        raise ValueError("No pools qualify for the matched sample")
    return {"start":iso(start),"split":iso(end-24*HOUR),"end":iso(end),"retrieved":snapshot["retrieved"],
            "rows":rows,"excluded":excluded,"scanned":len(seen)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh",action="store_true",help="retrieve a fresh public snapshot")
    parser.add_argument("--snapshot",type=Path,default=ROOT/"snapshot.json")
    parser.add_argument("--output",type=Path,default=ROOT/"index.html")
    args=parser.parse_args()
    snapshot=collect() if args.refresh else json.loads(args.snapshot.read_text(encoding="utf-8"))
    report=analyse(snapshot)
    page=(ROOT/"template.html").read_text(encoding="utf-8").replace("/*REPORT*/null",json.dumps(report).replace("<","\\u003c"))
    args.output.write_text(page,encoding="utf-8")
    if args.refresh:
        args.snapshot.write_text(json.dumps(snapshot,separators=(",",":")),encoding="utf-8")
    print(f"{len(report['rows'])}/{report['scanned']} pools, through {report['end']}")


if __name__ == "__main__":
    main()
