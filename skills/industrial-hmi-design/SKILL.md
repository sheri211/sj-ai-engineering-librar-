---
name: industrial-hmi-design
description: Use when designing operator interfaces for industrial processes, warehouses, machinery, SCADA-like systems, alarms or safety-relevant human-machine interaction.
version: 1.0.0
status: draft
---

# Industrial HMI Design

## Purpose
Design clear, consistent operator interfaces for industrial environments with emphasis on situational awareness, alarm quality, operational safety and human factors.

## Workflow
1. Identify operator roles, process states, control authority, operating environment, display hardware, response time and consequences of incorrect action.
2. Identify applicable standards and site rules, such as ISA-101, ISA-18.2 and IEC 62682 where relevant; verify current editions and applicability with qualified stakeholders.
3. Separate monitoring from control. Show process state, equipment mode, interlocks, communication health, data quality and command availability explicitly.
4. Establish a consistent visual hierarchy: normal process information should be visually quiet; abnormal conditions should be prominent and prioritized by consequence.
5. Define alarm philosophy, priority, acknowledgment, shelving, suppression, escalation and audit trail with process safety owners. Never invent alarm thresholds.
6. Use restrained color with consistent semantics. Do not make the entire display saturated; use shape, text, position and sound in addition to color.
7. Design overview-to-detail navigation, equipment faceplates, trends, event lists and maintenance context around operator tasks.
8. Require confirmation and clear feedback for consequential commands. Display command source, target, current state, requested state and result; support safe failure and recovery.
9. Test alarm floods, stale or bad-quality data, disconnected devices, sensor failure, network loss, slow updates, shift handover and degraded modes.
10. Review with representative operators and qualified safety/process engineers before operational deployment.

## Validation
Verify alarm behavior against approved philosophy, command permissions, state transitions, stale-data indication, time synchronization, audit logs, display consistency and usability under realistic workload. Record simulator/test-bench evidence and human review sign-off. Visual review alone does not establish process safety.

## Failure modes
Do not infer safety integrity or certify compliance from a UI review. Never invent setpoints, bypass interlocks, conceal alarms or present stale telemetry as live. Production control changes require authorized human approval and site procedures.
