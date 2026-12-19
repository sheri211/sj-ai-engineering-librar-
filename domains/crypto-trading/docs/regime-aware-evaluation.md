# Regime-aware forecast evaluation

## Purpose

`sj_trader.regime_evaluation.evaluate_by_regime` reports out-of-sample forecast quality separately for the causal regime labels emitted by `regimes.classify_regimes`: trend up, trend down, range, high volatility and unknown.

The evaluator accepts already-generated probabilities, realised classes and aligned `RegimePoint` values. It does not train models, tune regime thresholds, fetch exchange data, access credentials, execute Paper trades or submit orders.

## Abstention and coverage

A forecast is counted as acted-on for this diagnostic only when its maximum class probability meets the explicit `confidence_threshold` (default 0.55). Other forecasts count as abstentions. Each regime slice reports sample count, acted count, abstained count, coverage, accuracy and balanced accuracy among acted-on forecasts. If no forecasts meet the threshold, acted-on accuracy is `None`, not zero.

Brier score and log-loss are calculated over every forecast in the regime, including abstentions. This prevents a model from appearing probabilistically better merely by abstaining on difficult samples. Always-flat accuracy is included as a simple reference, not as a trading strategy or profitability benchmark.

## Research protocol

1. Generate predictions strictly causally at candle close.
2. Freeze the model and calibration parameters before the outer test window.
3. Derive each regime using only data available through that same candle close.
4. Attach realised labels only after the forecast horizon has matured.
5. Evaluate only untouched out-of-sample predictions; never use these results to retune the same test period.
6. Report per-regime sample counts and coverage. Tiny regime slices are descriptive only and should not support promotion decisions.

Regime labels can change when configuration changes. Record the regime configuration, dataset fingerprint, model artifact digest, timeframe, horizon, confidence threshold and code revision alongside every experiment.

## Limitations

This report is not evidence of profitability, does not account for fees/slippage/order-book execution, and does not establish statistical significance. A confidence threshold is not a calibrated probability guarantee. The module is research-only and is not connected to Paper or Live execution.
