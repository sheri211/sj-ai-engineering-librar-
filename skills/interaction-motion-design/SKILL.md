---
name: interaction-motion-design
description: Use when specifying micro-interactions, transitions, animation, feedback, gestures, motion systems or reduced-motion behavior in application interfaces.
version: 1.0.0
status: draft
---

# Interaction and Motion Design

## Purpose
Use interaction feedback and motion to communicate state, causality and spatial relationships while preserving speed, accessibility and user control.

## Workflow
1. Identify the user action, resulting state change, feedback need and whether motion adds information.
2. Define interaction contracts for idle, hover, focus, pressed, selected, loading, success, error, disabled and interrupted states.
3. Use motion for continuity, hierarchy, orientation and feedback—not decoration or delay.
4. Specify duration, easing, distance, opacity, sequencing and interruption behavior consistently through design tokens.
5. Prefer transform and opacity for performant transitions; avoid repeated layout and paint work on critical paths.
6. Respect prefers-reduced-motion and platform accessibility settings; provide non-motion equivalents for essential information.
7. Keep controls responsive and cancellable. Never block critical tasks behind long animations.
8. Define gesture alternatives for keyboard, pointer and assistive technologies.
9. Test on lower-powered devices, high-refresh displays, touch and keyboard input, and under reduced-motion settings.

## Validation
Measure interaction latency and frame performance on representative hardware. Verify focus, hit targets, interruption, reduced motion and state synchronization. Capture before/after evidence for motion-related defects.

## Failure modes
Avoid parallax, autoplay, looping motion and animated counters unless they serve a clear purpose. Never use motion as the only signal for a state change.
