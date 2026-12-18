---
name: sj-maintenance-domain
description: Use for SJ Maintenance vehicle profiles, service records, VIN data, workshop workflows, diagnostics integrations, and automotive technical content.
version: 1.0.0
status: draft
---

# SJ Maintenance Domain Engineering

## Purpose
Design reliable automotive ownership, workshop, vehicle-data, and diagnostics workflows without presenting unsupported vehicle capabilities as operational.

## Scope and trust boundaries
Separate owner-facing garage features, workshop operations, vehicle technical reference data, diagnostic hardware integrations, and privileged programming/coding workflows. A vehicle record is not proof of a physical ECU connection.

## Workflow
1. Identify vehicle identity confidence: VIN decode source, market, model year, engine/gearbox code, trim, production range, and applicability evidence.
2. Store every technical datum with source, revision/access date, market, model applicability, units, confidence, and license/provenance.
3. Distinguish generic OBD-II emissions data from OEM enhanced diagnostics. Record protocol, ECU address, session/security prerequisites, adapter capability, and tested vehicle coverage.
4. For DTCs, preserve raw code, ECU, status (current/pending/permanent/history where supported), timestamp, freeze-frame, and source. Never invent manufacturer-specific definitions.
5. Gate live data, bidirectional tests, coding, adaptations, and resets on verified adapter/vehicle support and explicit user confirmation.
6. Keep maintenance schedules, fluid specs, torque values, wiring, fuse maps, and exploded diagrams tied to exact vehicle applicability and authoritative source.
7. Model service records with odometer unit, event time, performed-by identity, parts/fluids, costs/currency, evidence, and correction history.
8. Handle offline capture and sync with stable IDs, idempotency, conflict resolution, tombstones, and audit history.
9. Treat safety systems (SRS, brakes, steering, ADAS, HV battery) as high-risk domains; require source-backed procedures and qualified human review.
10. Test with simulated fixtures for parser/unit tests, then separately validate physical hardware on documented vehicles. Never use simulator success as proof of real vehicle support.

## Deliverables
Vehicle applicability model, provenance schema, diagnostic capability matrix, workflow rules, safety classification, and test evidence.

## Validation
Test VIN parsing with known fixtures and confidence labels; DTC parser against documented examples; unit conversions; offline-sync conflicts; role permissions; and hardware integration against named adapter/vehicle/ECU combinations.

## Failure modes
Do not claim universal VIN coverage, all-brand ECU scans, coding, or real-time live data without measured compatibility. Never clear faults or actuate components silently.

## Security and safety
Protect owner/workshop personal data, tenant boundaries, hardware credentials, and audit logs. Require explicit confirmation for destructive resets and any control-capable operation.

## Sources
- NHTSA vPIC API: https://vpic.nhtsa.dot.gov/api/
- SAE J1979 metadata: https://www.sae.org/standards/content/j1979_202202/ (licensed standard text may be restricted)
- ISO 14229 metadata: https://www.iso.org/standard/72439.html (licensed standard text may be restricted)
