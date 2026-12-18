---
name: responsive-rtl-engineering
description: Use when building responsive layouts, mobile navigation, bidirectional interfaces, RTL localization, translated content or cross-device interaction behavior.
version: 1.0.0
status: draft
---

# Responsive and RTL Engineering

## Purpose
Deliver layouts that adapt to real content, input methods, viewport constraints and writing directions without clipping, broken navigation or mirrored semantics.

## Workflow
1. Identify supported platforms, viewport ranges, orientation, input types, safe areas, browser chrome and localization requirements.
2. Design content-first breakpoints from layout failure points; do not target device model names or assume one fixed mobile width.
3. Prefer fluid sizing, intrinsic layout, flexible grids and logical CSS properties; avoid hard-coded widths and left/right assumptions.
4. Define navigation transformations across breakpoints, including drawer behavior, focus handling, scroll locking and back navigation.
5. Apply direction at the correct document or component boundary. Use logical properties such as inline-start/end and block-start/end.
6. Mirror spatial relationships only when semantics permit. Keep playback, media, logos, charts, vehicle diagrams, phone numbers and directional icons according to their meaning.
7. Handle mixed-direction strings, identifiers, VINs, codes, URLs, dates, currency, decimal values and units with appropriate bidi isolation and locale formatting.
8. Test long translated strings, font fallback, line wrapping, truncation, tables, dialogs, charts, touch targets and keyboard behavior.
9. Verify real device/browser screenshots at narrow, medium and wide widths and both LTR and RTL locales.

## Validation
Check horizontal overflow, clipped controls, safe-area collisions, focus visibility, scroll behavior, text expansion, mirrored icon correctness and mixed-direction rendering. Include viewport, locale and browser in evidence.

## Failure modes
Do not implement RTL as text-align:right alone. Do not blindly flip every icon or diagram. Do not hide essential table data on mobile without an accessible alternative.
