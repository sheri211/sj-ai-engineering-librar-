---
name: market-microstructure
description: Analyze spot-market structure, liquidity, spread, depth, volatility and adverse selection before strategy design.
version: 1.0.0
status: draft
---
# Market Microstructure

## Purpose
Determine whether a BTCIRT spot strategy has a plausible execution environment after spread, depth, fees and adverse selection. This skill is analytical only and grants no order authority.

## Workflow
1. Freeze venue, symbol, UTC window and sampling method; use Nobitex as the only execution venue in this product.
2. Distinguish trades, best bid/ask snapshots, full depth and OHLC candles; never infer order-book depth from candles.
3. Calculate mid-price, quoted spread, relative spread, depth by price band, imbalance and realized volatility from timestamp-aligned snapshots.
4. Detect crossed/locked books, stale snapshots, empty sides, outliers and discontinuities; abstain when book quality is inadequate.
5. Estimate market impact at the proposed notional using visible depth with conservative haircut; state that displayed liquidity can disappear.
6. Separate maker/taker assumptions and include adverse selection, queue uncertainty and fees.
7. Classify conditions as liquid, thin, wide-spread, unstable or unknown with explicit thresholds calibrated from historical BTCIRT data.
8. Save source timestamps, raw snapshot hashes, calculation version and rejected windows.

## Validation
- Fixtures verify spread and depth arithmetic, crossed/empty books, stale snapshots and timestamp skew.
- Synthetic order-book tests prove imbalance is bounded and not confused with executable liquidity.
- A strategy must abstain on stale, malformed or insufficient-depth inputs.
- No market-impact estimate may be represented as a guaranteed fill price.
