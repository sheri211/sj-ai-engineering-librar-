# SJ Trader ML Research Model

## Scope
This module adds a deterministic three-class softmax classifier as a research-only forecast for BTCIRT. It predicts the next-horizon direction class (down/flat/up) from causal candle features. It has no exchange client, API credentials, order interface, or Paper/Live execution capability.

## Data and validation controls
- Input must be a contiguous, interval-aligned candle sequence.
- At least 250 candles are required; minimum train/test sample and per-class counts are enforced.
- Chronological split only; no random shuffling.
- Training examples whose forward label horizon crosses the split are purged.
- Feature scaling is fitted on training data only.
- Test segment remains later and untouched during fitting.
- Dataset content is fingerprinted with SHA-256.
- Metrics include accuracy, balanced accuracy, multiclass Brier score and log loss.
- Probabilities are model outputs, not calibrated real-world odds. No automatic retraining or online learning occurs.

## Important limitations
This is a baseline research model, not evidence of alpha or profitability. The current report is a single chronological holdout, not yet a full nested walk-forward study. Before any Paper integration, add expanding-window evaluation, calibration diagnostics, regime-specific breakdowns, cost-aware decision thresholds, model-drift monitoring and a minimum out-of-sample evidence gate. A model must not be promoted based on accuracy alone.

## Research references
- FinRL (AI4Finance): https://github.com/AI4Finance-Foundation/FinRL — financial RL research framework; its current README points production-oriented development to FinRL-X.
- Freqtrade: https://github.com/freqtrade/freqtrade — mature crypto bot with backtesting, dry-run, hyperparameter optimization and FreqAI; its docs warn about backtest distortions and provide lookahead analysis.
- NautilusTrader: https://github.com/nautechsystems/nautilus_trader — event-driven architecture designed to keep research, simulation and live semantics aligned.
- Hummingbot: https://github.com/hummingbot/hummingbot — modular controllers/executors for independent strategies and order lifecycle management.
- QuantConnect LEAN: https://github.com/QuantConnect/Lean — event-driven research and execution engine.

Only design ideas are used; no third-party code is copied into this module.
