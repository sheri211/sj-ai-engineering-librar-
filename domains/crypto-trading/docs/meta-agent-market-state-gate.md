# Meta-Agent Market-State Execution Gate

## Scope

The Paper bridge now applies the Market State risk gate to **every** Paper execution entry point, including both the generic evidence API and the specialist-adapter API. Analysis without execution remains available for research. This is a Paper-only control and does not create a Live execution route.

## Required conditions

A Paper execution request is blocked unless the caller supplies a `MarketStateReport` that:

- identifies the `BTCIRT` market;
- contains at least one observation;
- has a latest observation no later than the evaluation time;
- is no older than the Meta-Agent's configured maximum evidence age;
- has a composite state other than `UNKNOWN`, `LIQUIDITY_STRESS`, or `INSUFFICIENT_DIRECTIONAL_HISTORY`;
- has `liquidity_regime == NORMAL`.

A missing, stale, future-dated, mismatched, or non-normal report changes the decision to `ABSTAIN`, sets confidence to zero, records a reason, and prevents Paper order submission.

## Separation of concerns

Displayed bid/ask depth is not signed aggressive trade flow and is not treated as a directional trade signal by this gate. A normal regime only means this specific liquidity risk filter did not block the request. It does not establish predictive edge, profitable execution, adequate portfolio risk, or permission for Live trading.

## Evidence and remaining limitations

- The Meta-Agent still uses configured deterministic weights; these are not statistically calibrated.
- Evidence provenance and correlated-source independence are not yet cryptographically bound to immutable datasets.
- The Market State report is supplied by the caller; this bridge does not fetch it or independently prove that the local capture process was uninterrupted.
- Paper execution remains governed by the existing Paper controller and RiskGuard.
- Live trading remains unavailable and must not be inferred from Paper success.

## Validation

Tests cover fresh normal state, missing state, stale state, liquidity stress, and the generic execution path to ensure it cannot bypass the Market State gate. The latest GitHub Actions run must pass on both Windows and Ubuntu before treating the change as validated.
