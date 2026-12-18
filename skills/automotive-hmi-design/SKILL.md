---
name: automotive-hmi-design
description: Use when designing vehicle infotainment, instrument-cluster, diagnostic, workshop or connected-vehicle interfaces where glanceability, driving context and trustworthy vehicle state matter.
version: 1.0.0
status: draft
---

# Automotive HMI Design

## Purpose
Design vehicle and workshop interfaces that communicate vehicle state accurately, minimize distraction in driving contexts, and distinguish driver-facing interaction from stationary diagnostic workflows.

## Workflow
1. Classify the context before designing: moving vehicle, parked vehicle, workshop bay, technician workstation, passenger interface or simulation. Apply the strictest relevant interaction constraints.
2. Identify user role, vehicle class, display size, viewing distance, input method, ambient conditions, language/script, connectivity and consequences of misunderstanding.
3. For driver-facing screens, prioritize glanceable information, short task paths, large readable targets, minimal text entry and hands-on-wheel interaction. Defer complex setup, typing, browsing and diagnostic workflows until parked.
4. For workshop/diagnostic screens, organize by vehicle → ECU/system → DTC/status → evidence → test plan. Distinguish confirmed, pending, permanent and historical codes where supported; never imply that a generic OBD reader can access every OEM module.
5. Define each signal's contract: source ECU/sensor, unit, update timestamp, sample rate, validity, quality, operating conditions and supported vehicle/adapter coverage.
6. Make stale, missing, substituted, estimated, simulated and live data visually and textually distinct. A gauge must not animate as if live when the source is disconnected or invalid.
7. Design warning hierarchy with severity, urgency, consequence, recommended safe next step and acknowledgement rules. Do not invent vehicle warning thresholds or override OEM warning behavior.
8. Use consistent units and locale-aware formatting. Support metric/imperial conversion without changing the underlying measurement; preserve precision and show unavailable values as unavailable, not zero.
9. Ensure color is never the only status cue. Provide labels, icons, shape, contrast, keyboard/switch access for stationary tools, and accessible text alternatives for charts.
10. Validate on representative display sizes, sunlight/night conditions, vibration/touch constraints, language expansion, RTL layouts and degraded connectivity. Test with realistic vehicle data and disconnected/unsupported adapter cases.

## Validation
Verify glanceability and task completion separately for moving and parked contexts. Check every displayed value against its source and unit, test timestamp/quality propagation, disconnected-state behavior, warning semantics, RTL/LTR, contrast, touch-target size and screen-reader labels. For driver-facing deployment, require applicable OEM/platform review and qualified human-factors assessment.

## Safety and truthfulness boundaries
Never design or imply a UI action that controls steering, braking, propulsion, airbags or other safety-critical vehicle functions unless the system is explicitly authorized, engineered and validated for that purpose. A diagnostic screen must not clear, suppress or downgrade a warning merely to make the dashboard appear healthy. Never label guessed, cached or simulated telemetry as live. Follow applicable OEM, platform, legal and human-factors requirements; this skill is not a certification.
