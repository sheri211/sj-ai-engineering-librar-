---
name: automotive-engineering
description: Use when researching vehicle systems, diagnosing faults, interpreting technical data, or planning automotive repair and diagnostic software.
version: 1.0.0
status: draft
---

# Automotive Engineering

## Applicability

Vehicle-specific information must be matched to make, model, model year, market, engine, transmission, ECU/system, and where possible VIN/build configuration. Similar models are not proof of identical specifications.

## Workflow

1. Capture exact vehicle identity and the customer's symptoms, operating conditions, and repair history.
2. Separate observed facts, measured values, hypotheses, and confirmed faults.
3. Start with low-risk visual, electrical, and scan-tool checks before invasive tests.
4. Use manufacturer service information and authoritative technical sources for specifications, wiring, torque, fluid, and procedures.
5. Record DTC status, freeze-frame context, live-data conditions, tool/interface, and software version.
6. Build a test sequence that can falsify competing hypotheses; do not replace parts based only on a code description.
7. State required tools, hazards, isolation steps, and stop conditions.
8. Verify repair under the original failure conditions and document before/after evidence.

## Diagnostic software boundaries

Distinguish generic OBD-II emissions data from enhanced OEM diagnostics. Do not claim ECU coding, bidirectional control, module coverage, or protocol support unless verified for the exact adapter, vehicle, ECU, and software.

## Safety

High-voltage EV systems, airbags/SRS, fuel systems, lifting, rotating machinery, and ECU programming require appropriate training and procedures. Never guess torque values, pinouts, fluid specifications, or safety steps.

## Data provenance

Store source, document identifier/version/date, market, vehicle applicability, confidence, and review status with technical data. Do not redistribute copyrighted OEM manuals or proprietary datasets without permission.

## Purpose

Support evidence-based vehicle diagnosis and repair planning while respecting vehicle-specific applicability and physical safety.

## Validation

Confirm vehicle identity and source applicability; compare measured results with authoritative specifications; verify the repair under the original conditions; retain before/after evidence and tool details.
