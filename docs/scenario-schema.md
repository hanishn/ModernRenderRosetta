# Scenario Schema Reference

Generated from `tools/run_scenario.py`. Update this file with `python tools/write_scenario_schema.py` after changing scenario validation constants.

The scenario runner treats structured logs as the diagnostic source of truth. Return codes can fail to tell the whole story; JSONL contract evidence is what the scenarios validate.

## Top-level keys

`render` is required. All other top-level keys are optional.

Allowed values:

`appArgs`, `description`, `expectations`, `feature`, `inputs`, `log`, `name`, `preset`, `render`, `report`

## Render keys

`baseline` and artifact paths must be non-empty relative paths that stay inside the scenario output tree.

Allowed values:

`animationSpeed`, `animationTime`, `baseline`, `baselineMaxChangedByteRatio`, `baselineMaxMeanByteDelta`, `cameraDistance`, `cameraFov`, `cameraPitch`, `cameraYaw`, `clearColor`, `expectScreenshotRenderMode`, `expectScreenshotView`, `frames`, `height`, `holdSeconds`, `lightAmbient`, `lightDiffuse`, `lightDir`, `materialEmissive`, `materialTextureMix`, `materialTint`, `mode`, `renderMode`, `requireFrameDiff`, `requireScreenshot`, `scene`, `skipLogMarkerChecks`, `statsHud`, `statsHudProfile`, `view`, `width`

## Render modes

Allowed values:

`gpu`, `headless-gpu`

## Scenes

Allowed values:

`quad`, `textured-cube`, `textured-cubes`, `textured-quad`, `triangle`

## Shader render modes

Allowed values:

`albedo`, `lit`, `normal`, `uv`

## Views

Allowed values:

`custom`, `front`, `isometric`, `right`, `top`

## Scripted input keys

Allowed values:

`+`, `-`, `0`, `1`, `2`, `3`, `4`, `7`, `8`, `9`, `BracketLeft`, `BracketRight`, `Down`, `Escape`, `F1`, `F2`, `F3`, `F4`, `I`, `J`, `K`, `L`, `Left`, `Minus`, `N`, `O`, `P`, `Plus`, `R`, `Right`, `Space`, `U`, `Up`, `[`, `]`, `bracketleft`, `bracketright`, `down`, `esc`, `escape`, `f1`, `f2`, `f3`, `f4`, `i`, `j`, `k`, `l`, `left`, `minus`, `n`, `o`, `p`, `plus`, `r`, `right`, `space`, `u`, `up`

## Log keys

`include` and `exclude` accept a string or list of strings. `minSeverity` accepts lowercase severity names.

Allowed values:

`exclude`, `include`, `minSeverity`

## Expectation keys

Allowed values:

`artifacts`, `events`, `negative`

## Event expectation keys

Allowed values:

`category`, `context`, `fields`, `messageContains`, `severity`

## Negative expectation keys

`noCategoryOutside` accepts a string or list. `noCategoryMatching` accepts a list and supports the same category glob style used by runtime filters, such as `renderer.validation.message` or `renderer.resource.*`.

Allowed values:

`messageNotContains`, `noCategoryMatching`, `noCategoryOutside`, `noSeverityAtOrAbove`, `noValidationMessages`

## Report keys

Allowed values:

`hints`, `lastEvents`

## Known log categories

Every JSONL event must use one of these categories. New categories should be added deliberately with tests and docs.

Allowed values:

`app.lifecycle`, `renderer.device.adapter`, `renderer.frame.metrics`, `renderer.material.state`, `renderer.render_graph.contract`, `renderer.resource.label`, `renderer.resource.leak`, `renderer.resource.lifecycle`, `renderer.resource.memory`, `renderer.stats.hud`, `renderer.validation.message`, `renderer.validation.status`

## Known log context blocks

The log contract validator rejects unknown context blocks before expectation checks are treated as trustworthy.

Allowed values:

`animation`, `bufferUpload`, `camera`, `descriptor`, `device`, `frame`, `frameGraph`, `frameResource`, `input`, `lifecycle`, `light`, `logFilter`, `material`, `memory`, `oneTimeCommand`, `pipeline`, `render`, `renderGraphContract`, `resource`, `screenshot`, `shaderInterface`, `statsHud`, `swapchain`, `swapchainCapabilities`, `textureUpload`, `validation`, `vulkan`

## Field Type Rules

- `render.frames`, `render.width`, and `render.height` must be positive integers.
- `render.holdSeconds` must be a non-negative integer.
- `render.requireScreenshot`, `render.requireFrameDiff`, and `render.skipLogMarkerChecks` must be booleans.
- `render.lightDir`, `render.lightAmbient`, `render.lightDiffuse`, `render.materialTint`, `render.materialTextureMix`, `render.materialEmissive`, `render.cameraDistance`, `render.cameraFov`, `render.cameraYaw`, `render.cameraPitch`, `render.animationTime`, and `render.animationSpeed` must be strings or numbers.
- `render.baselineMaxChangedByteRatio` and `render.baselineMaxMeanByteDelta` must be numbers.
- `inputs[].frame` must be a positive integer and each input must include exactly one of `key` or `resize`.
- `inputs[].resize` must use `WIDTHxHEIGHT` with positive integers.
- `expectations.events[].severity` must be one of the canonical severities.
- `expectations.events[].context.frameGraph` and `.pipeline` must include render graph mapping fields when they assert a data-defined frame graph pass.
- `expectations.artifacts[].path` and `render.baseline` must stay inside the scenario output directory.
- `expectations.artifacts[].jsonContains.contracts` must include the render graph mapping fields from `data/render-graph/bootstrap-graph.json` and async scheduler fallback fields from `docs/render-graph/bootstrap-async-measured-defaults.json` when it asserts screenshot contract metadata.

## Minimal Example

```json
{
  "name": "visible textured cubes smoke",
  "feature": "Visible renderer smoke",
  "render": {
    "mode": "gpu",
    "scene": "textured-cubes",
    "frames": 12,
    "width": 960,
    "height": 640,
    "requireScreenshot": true,
    "renderMode": "lit",
    "view": "isometric",
    "baselineMaxChangedByteRatio": 0.01,
    "baselineMaxMeanByteDelta": 0.5
  },
  "inputs": [
    {
      "frame": 4,
      "key": "P"
    }
  ],
  "log": {
    "include": [
      "app.*",
      "renderer.*"
    ],
    "minSeverity": "debug"
  },
  "expectations": {
    "events": [
      {
        "category": "renderer.device.adapter",
        "severity": "Info",
        "context": {
          "device": {
            "graphics": true,
            "present": true
          }
        }
      }
    ],
    "negative": {
      "noSeverityAtOrAbove": [
        "Error",
        "Fatal"
      ],
      "noCategoryMatching": [
        "renderer.validation.message"
      ]
    },
    "artifacts": [
      {
        "path": "screenshot.ppm",
        "minBytes": 128
      }
    ]
  },
  "report": {
    "lastEvents": 20,
    "hints": [
      "Read app.log before trusting return codes."
    ]
  }
}
```
