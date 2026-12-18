---
name: configuration-validation
description: Validate trading modes, strategy parameters, risk limits, exchange symbols and runtime settings before startup or operation.
version: 1.0.0
status: draft
---
# Configuration Validation

## Purpose
Prevent unsafe or ambiguous runtime configuration from reaching strategy, risk or exchange components.

## Workflow
1. Define typed versioned schemas for app, market, strategy, risk, paper and future live settings.
2. Reject unknown critical fields, invalid types, NaN/infinity, negative limits and inconsistent ranges.
3. Use Decimal for monetary and quantity values; never parse financial values through binary float.
4. Validate mode transitions explicitly: Research, Backtest and Paper cannot inherit live permissions.
5. Keep Live disabled by default and require separate human authorization plus all release gates.
6. Validate symbol status, tick/step sizes and minimum notional against current verified Nobitex metadata.
7. Apply safe defaults only where documented; otherwise fail startup with actionable diagnostics.
8. Version and migrate configuration without silently changing risk limits.

## Validation
- Schema tests cover missing, extra, malformed and boundary values.
- Invalid config fails closed before network mutation.
- Mode-isolation tests prove paper settings cannot activate live access.
- Migration tests preserve explicitly configured risk caps and produce an audit record.
