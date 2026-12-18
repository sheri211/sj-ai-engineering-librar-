---
name: dashboard-data-visualization
description: Use when designing analytics dashboards, KPI cards, charts, operational metrics, filters, data tables or responsive data-heavy interfaces.
version: 1.0.0
status: draft
---

# Dashboard and Data Visualization Design

## Purpose
Build dashboards that communicate correct data and support decisions, rather than decorating screens with arbitrary KPI cards and charts.

## Workflow
1. Identify the audience, decision or task, metric definitions, refresh cadence, data provenance and consequence of a wrong interpretation.
2. Define a data contract for each visual: grain, dimensions, measures, units, denominator, aggregation, timezone, nulls, outliers and freshness.
3. Choose the visualization by analytical purpose: comparison, trend, distribution, relationship, composition, ranking, hierarchy or geography. Prefer a table when exact lookup is the real task.
4. Design hierarchy around the key decision. Use KPI cards only when each metric has context, period, unit, comparison and a meaningful interpretation.
5. Specify filters, date ranges, sorting, drill-down, cross-filtering, tooltips, export and empty/error/loading states. Keep filter state visible and shareable when appropriate.
6. Use consistent scales, honest baselines, clear labels, accessible palettes and non-color encodings. Do not truncate axes or imply precision unsupported by the data.
7. Design dense desktop layouts and narrow mobile layouts separately; prioritize tasks rather than shrinking every chart.
8. Provide accessible chart summaries and tabular alternatives for essential values. Ensure keyboard operation and screen-reader labels.
9. Validate calculations independently against source data and inspect the rendered dashboard with representative, sparse, dense and anomalous datasets.

## Validation
Check formulas, aggregation, units, date/time boundaries, missing data, stale data indicators, responsive layout, color contrast, chart labels and interaction behavior. Record source dataset/version and test cases. Distinguish visual tests from numerical correctness tests.

## Failure modes
Never fabricate KPI values or present sample data as live. Avoid pie charts for precise comparisons, dual axes without strong justification, misleading truncated scales, unlabeled units and charts that conceal missing data.
