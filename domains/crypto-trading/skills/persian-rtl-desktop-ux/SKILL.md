---
name: persian-rtl-desktop-ux
description: Design accessible Persian-first RTL Windows desktop workflows for trading, research, risk and operational status.
version: 1.0.0
status: draft
---
# Persian RTL Desktop UX

## Purpose
Make SJ Trader understandable and safe for Persian-speaking users while preserving precise financial and operational information.

## Workflow
1. Set Persian as the default locale with correct RTL layout and bidirectional isolation for symbols, numbers, hashes and English identifiers.
2. Use consistent Persian terminology for balances, orders, risk, paper mode and exchange states.
3. Display IRT/BTC denominations explicitly and avoid ambiguous separators or localized decimal parsing errors.
4. Make Research, Backtest, Paper and Live visually distinct; Live remains disabled by default.
5. Require confirmation and clear consequences for sensitive mode or risk-setting changes.
6. Surface stale data, API errors, unresolved reconciliation and kill-switch state prominently.
7. Support keyboard navigation, readable contrast, scalable typography and accessible focus order.
8. Keep diagnostic detail available without overwhelming the default dashboard.

## Validation
RTL screenshot and interaction tests cover mixed Persian/Latin text, decimals, symbols, tables and dialogs. Accessibility checks cover keyboard and contrast. UI must never imply a simulated fill is a real exchange order. This skill grants no order authority and cannot enable live trading.
