# Rosetta Overview

Generated from roadmap phase mappings and glossary. Do not hand-edit.

## Mapping Policy

- Rosetta mapping required backends: Vulkan, DX12, WebGPU
- Allowed statuses: `supported`, `unsupported`, `rejected`
- Unsupported required fields: `reason`, `impact`, `fallback`, `verification`

## Phase Mapping Matrix

| Phase | Vulkan | DX12 | WebGPU |
|---|---|---|---|
| 0. Roadmap Contract Foundation | supported, supported | supported, supported | supported, supported |
| 1. Render Graph and Synchronization Core | supported, supported | supported, supported | supported, supported |
| 2. Resource and Binding Architecture | supported | supported | supported |
| 3. Pipeline and Shader Architecture | supported, supported | supported, supported | supported, supported |
| 4. Commercial Visual Baseline | supported | supported | supported |
| 5. Content Pipeline Foundation | supported | supported | supported |
| 6. Visibility and GPU Work Submission | supported | supported | supported |
| 7. Image Quality Pipeline | supported | supported | supported |
| 8. VFX Sequencing | supported | supported | supported |
| 9. Developer Tools Platform | supported | supported | supported |
| 10. Cross-Backend Production Parity | supported | supported | supported |
| 11. Performance, CI, and Release Hardening | supported | supported | supported |
| 12. Rosetta Stone Curriculum | supported | supported | supported |
| 13. Commercial Operations Loop | supported | supported | supported |

## Glossary

- `frame graph`: A data-driven graph of render/compute passes and resources with explicit dependencies, states, and synchronization requirements.
- `async compute`: Scheduling compute work on eligible queues with explicit synchronization and measurable benefit requirements.
- `Rosetta mapping`: A structured Vulkan/DX12/WebGPU equivalence record with support status, notes, and unsupported fallback paperwork.
