---
name: threejs-3d-interface-engineering
description: Use when building interactive browser-based 3D interfaces, product configurators, exploded technical views or vehicle/industrial models with Three.js or React Three Fiber.
version: 1.0.0
status: draft
---

# Three.js 3D Interface Engineering

## Purpose
Build reliable, accessible and performant 3D interfaces for product exploration, vehicle components, exploded views and technical visualization using Three.js or React Three Fiber.

## Workflow
1. Inspect the existing framework, installed Three.js/R3F versions, bundler, target devices, asset pipeline and rendering constraints before selecting APIs. Do not assume examples match the installed release.
2. Define the 3D task: passive visualization, orbit inspection, part selection, exploded assembly, animation, measurement or configuration. Keep business/diagnostic state outside render-only scene objects.
3. Establish a scene lifecycle with explicit renderer, camera, controls, resize handling, context-loss recovery and deterministic disposal. Avoid duplicate render loops and leaked geometries, materials, textures or event listeners.
4. Prefer glTF/GLB for delivery. Validate scale, orientation, pivots, naming, material mapping, texture color spaces, animation clips and hierarchy before integration.
5. Optimize assets offline where possible: mesh simplification, instancing, texture atlases, KTX2/Basis textures, Draco or Meshopt compression where appropriate. Measure download size and decode cost; compression is not automatically beneficial for every device.
6. Set a device-aware render budget: cap device pixel ratio, use demand rendering for static scenes, limit shadow maps/post-processing, select LODs and avoid excessive draw calls and transparent overdraw.
7. Implement semantic picking with stable part identifiers and a mapping from mesh/node to domain records. Do not make mesh names the only persistent data contract.
8. For exploded views, preserve a canonical assembled transform and derive exploded offsets from explicit component metadata. Provide reset, isolate, show/hide, labels and a non-3D parts list alternative.
9. Make interaction usable without precision mouse gestures: keyboard-accessible controls, visible selected state, focus management, touch-friendly controls and textual part navigation. Respect reduced-motion preferences.
10. Provide a 2D fallback or static technical image when WebGL is unavailable, the context is lost, or the device cannot meet the render budget.
11. Profile real target hardware. Record frame-time distribution, memory, asset load time, draw calls and interaction latency; optimize measured bottlenecks rather than adding effects speculatively.

## Validation
Test initial load, resize/orientation change, low-memory/mobile devices, WebGL unavailable/context loss, repeated mount/unmount, model loading failures, malformed assets, selection mapping, keyboard/touch operation and reduced motion. Verify no GPU resource leaks and compare representative screenshots at fixed camera and viewport settings.

## Boundaries
A 3D illustration is not proof of engineering geometry, fitment or repair procedure. Never infer torque, clearance, assembly order or vehicle applicability from visual appearance alone. Technical parts must link to sourced part identifiers and applicability metadata. Do not ship copyrighted CAD/model assets without redistribution rights.
