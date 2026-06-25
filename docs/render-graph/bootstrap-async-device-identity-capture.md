# Bootstrap Async Device Identity Capture

Generated from `data/render-graph/async-device-identity-capture.json`. Do not hand-edit.

- Graph: `bootstrap-render-graph`
- Source capture plan: `data/render-graph/async-device-identity-capture.json`
- Source truth table: `data/render-graph/async-device-truth-table.json`
- Dry run only: `True`
- Writes truth-table rows: `False`
- Output row ready count: `0`
- Async default allowed: `False`

## Evidence

| Kind | Evidence |
|---|---|
| Captured | `device-identity` |
| Captured | `driver-version` |
| Captured | `queue-family-topology` |
| Deferred | `gpu-timing` |
| Deferred | `cpu-timing` |
| Deferred | `regression-window` |

## Backend Capture Rows

| Backend | Mode | Identity source | Driver source | Queue topology source | Row ready | Async default |
|---|---|---|---|---|---|---|
| `vulkan` | `dry-run` | `VkPhysicalDeviceProperties` | `VkPhysicalDeviceProperties.driverVersion` | `vkGetPhysicalDeviceQueueFamilyProperties` | `False` | `False` |
| `dx12` | `dry-run` | `DXGI_ADAPTER_DESC` | `DXGI adapter driver version query` | `D3D12 command queue capability probe` | `False` | `False` |
| `webgpu` | `dry-run` | `GPUAdapterInfo` | `browser adapter info when available` | `WebGPU queue model` | `False` | `False` |
