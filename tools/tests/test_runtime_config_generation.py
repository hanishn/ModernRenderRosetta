from __future__ import annotations

import json
import copy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))


class RuntimeConfigGenerationTests(unittest.TestCase):
    def run_generator_with_data(self, data: dict) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            input_path = root / "runtime-tuning.json"
            output = root / "RuntimeConfig.hpp"
            hlsl_output = root / "RuntimeMaterialConfig.hlsl"
            input_path.write_text(json.dumps(data), encoding="utf-8")
            return subprocess.run(
                [
                    sys.executable,
                    "tools/generate_runtime_config.py",
                    "--input",
                    str(input_path),
                    "--output",
                    str(output),
                    "--hlsl-output",
                    str(hlsl_output),
                ],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

    def test_generated_runtime_config_is_current(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "RuntimeConfig.hpp"
            hlsl_output = Path(temp) / "RuntimeMaterialConfig.hlsl"
            proc = subprocess.run(
                [sys.executable, "tools/generate_runtime_config.py", "--output", str(output), "--hlsl-output", str(hlsl_output)],
                cwd=ROOT,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            text = output.read_text(encoding="utf-8")
            self.assertIn("namespace vksample::runtime_config", text)
            self.assertIn("kHeadlessFrameAngleStepRadians", text)
            self.assertIn("kMaterialPresets", text)
            self.assertIn("kSceneGeometries", text)
            self.assertIn("kInputBindings", text)
            self.assertIn("kInputKeyAliases", text)
            self.assertIn("enum class InputDispatchRoute", text)
            self.assertIn("kInputDispatchBindings", text)
            self.assertIn("inputDispatchRouteForKey(int32 keyCode, InputDispatchRoute& outRoute)", text)
            self.assertIn('{49, InputDispatchRoute::RenderMode, "render", "render-lit"}', text)
            self.assertIn('{112, InputDispatchRoute::CameraView, "camera", "view-front"}', text)
            self.assertIn('{37, InputDispatchRoute::CameraAction, "camera", "orbit-left"}', text)
            self.assertIn('{80, InputDispatchRoute::CaptureAction, "capture", "screenshot"}', text)
            self.assertIn('{27, InputDispatchRoute::WindowAction, "window", "close"}', text)
            self.assertIn("kCommandLineUsageParts", text)
            self.assertIn("kStatsHudMetrics", text)
            self.assertIn("kStatsHudSampleIntervalFrames", text)
            self.assertIn("kStatsHudSampleWindowFrames", text)
            self.assertIn("kStatsHudOverlayWidth", text)
            self.assertIn("kStatsHudTextColorR", text)
            self.assertIn("kStatsHudGlyphs", text)
            self.assertIn("kStatsHudGlyphWidth", text)
            self.assertIn("kStatsHudProfiles", text)
            self.assertIn("kStatsHudProfileMetrics", text)
            self.assertIn('kApplicationName = "Vulkan Sample"', text)
            self.assertIn('kInteractiveWindowTitlePrefix = "Vulkan Sample"', text)
            self.assertIn('kFallbackSceneName = "scene"', text)
            self.assertIn('kAnimationPausedLabel = "paused"', text)
            self.assertIn('kSceneVertexBufferLabel = "scene-vertex-buffer"', text)
            self.assertIn('kCameraUniformBufferFrameLabelPrefix = "camera-uniform-buffer-frame-"', text)
            self.assertIn('kStatsHudOverlayUploadBufferLabel = "stats-hud-overlay-upload-buffer"', text)
            self.assertIn('kLogCategoryAppLifecycle = "app.lifecycle"', text)
            self.assertIn('kLogCategoryRendererResourceMemory = "renderer.resource.memory"', text)
            self.assertIn('kLogCategoryRendererValidationStatus = "renderer.validation.status"', text)
            self.assertIn('kDefaultGpuBufferLabel = "gpu-buffer"', text)
            self.assertIn('kDefaultReadbackBufferLabel = "readback-buffer"', text)
            self.assertIn('kVmaAllocatorLabel = "vma-allocator"', text)
            self.assertIn('kOffscreenColorImageLabel = "offscreen-color-image"', text)
            self.assertIn('kDepthImageResourceLabel = "depth-image"', text)
            self.assertIn('kProceduralTextureImageLabel = "procedural-texture-image"', text)
            self.assertIn('kProceduralTextureStagingBufferLabel = "procedural-texture-staging-buffer"', text)
            self.assertIn('kDiagnosticGpuStartupPath = "GPU: starting real Vulkan swapchain scene path"', text)
            self.assertIn('kDiagnosticCameraControlsPrefix = "GPU camera controls: "', text)
            self.assertIn('kDiagnosticInitialReason = "initial"', text)
            self.assertIn('kDiagnosticValidationStatusPrefix = "Vulkan validation status: "', text)
            self.assertIn('kDiagnosticDeviceSelectedPrefix = "GPU device selected: "', text)
            self.assertIn('kDiagnosticGraphicsPipelineCreated = "GPU: graphics pipeline created"', text)
            self.assertIn('kDiagnosticMaterialPrefix = "GPU material: "', text)
            self.assertIn('kDiagnosticRenderObjectsCountPrefix = "GPU render objects: count "', text)
            self.assertIn('kDiagnosticLightingDirectionPrefix = "GPU: lighting direction "', text)
            self.assertIn('kDiagnosticScreenshotRequestedCapturePrefix = "GPU screenshot: requested capture "', text)
            self.assertIn('kDiagnosticScreenshotMetadataSidecarPrefix = "GPU screenshot: wrote metadata sidecar: "', text)
            self.assertIn('kDiagnosticScreenshotErrorDimensionsMustBePositive = "screenshot dimensions must be positive"', text)
            self.assertIn('kDiagnosticScreenshotErrorOutputOpenFailed = "failed to open screenshot output"', text)
            self.assertIn('kDiagnosticScreenshotOffscreenReadbackPrefix = "GPU: wrote offscreen readback screenshot: "', text)
            self.assertIn('kDiagnosticScreenshotWindowCaptureFilePrefix = "window_capture_"', text)
            self.assertIn('kDiagnosticScreenshotFrameDumpFilePrefix = "frame_"', text)
            self.assertIn('kDiagnosticScreenshotWindowHotkeyCaptureKind = "window-hotkey"', text)
            self.assertIn('kDiagnosticScreenshotImageWrittenEvent = "image-written"', text)
            self.assertIn('kDiagnosticScreenshotHeadlessFinalCaptureKind = "headless-final"', text)
            self.assertIn('kDiagnosticWindowTitleTokenSeparator = " "', text)
            self.assertIn('kDiagnosticInputBindingEntrySeparator = ", "', text)
            self.assertIn('kDiagnosticDimensionSeparator = "x"', text)
            self.assertIn('kDiagnosticStatsHudUnavailableValue = "n/a"', text)
            self.assertIn('kDiagnosticResourceEventRegistered = "registered"', text)
            self.assertIn('kDiagnosticMemoryReasonVisibleResourceReady = "visible-resource-ready"', text)
            self.assertIn('kDiagnosticDescriptorEventWritesUpdated = "writes-updated"', text)
            self.assertIn('kDiagnosticPipelineEventSelected = "selected"', text)
            self.assertIn('kInputBindingCategoryCamera = "camera"', text)
            self.assertIn('kInputBindingCategoryRender = "render"', text)
            self.assertIn('kStatsHudMetricSourceFrame = "frame"', text)
            self.assertIn('kStatsHudMetricAggregationInstant = "instant"', text)
            self.assertIn('kDiagnosticSwapchainCapabilitiesPrefix = "GPU swapchain capabilities: selected format="', text)
            self.assertIn('kDiagnosticPresentedFramePrefix = "GPU: presented frame "', text)
            self.assertIn('kDiagnosticFrameMetricsPrefix = "GPU frame metrics: frame "', text)
            self.assertIn('kDiagnosticCameraStatePrefix = "GPU camera: "', text)
            self.assertIn('kDiagnosticAnimationStepRequestedState = "step requested"', text)
            self.assertIn('kDiagnosticScriptedInputFramePrefix = "GPU scripted input: frame "', text)
            self.assertIn('kDiagnosticWindowResizedPrefix = "GPU window: resized to "', text)
            self.assertIn('kDiagnosticErrorStatsHudOverlayCreateFailed = "failed to create stats HUD overlay"', text)
            self.assertIn('kDiagnosticErrorUnsupportedScriptedInputKeyPrefix = "unsupported scripted input key: "', text)
            self.assertIn('kDiagnosticErrorHeadlessGpuRequiresScreenshot = "--headless-gpu requires --screenshot"', text)
            self.assertIn(
                'kDiagnosticErrorRenderPassColorAttachmentRoleInvalid = "render pass descriptor color attachment must use RenderAttachmentRole::Color"',
                text,
            )
            self.assertIn(
                'kDiagnosticErrorPipelineVariantCacheKeyMismatch = "pipeline variant cache key mismatch"',
                text,
            )
            self.assertIn('kDiagnosticErrorFileOpenPrefix = "failed to open "', text)
            self.assertIn(
                'kDiagnosticErrorOneTimeCommandRequiresFenceWaitBeforeCleanup = "one-time command submission requires fence wait before transient cleanup"',
                text,
            )
            self.assertIn('kDiagnosticErrorMissingVulkanFunctionPrefix = "missing vk"', text)
            self.assertIn(
                'kDiagnosticErrorGpuScreenshotOutputOpenFailed = "failed to open GPU screenshot output"',
                text,
            )
            self.assertIn('kDiagnosticErrorVkResultFailureSeparator = " failed with VkResult "', text)
            self.assertIn('kDiagnosticValidationLayerEnabled = "GPU: validation layer enabled: VK_LAYER_KHRONOS_validation"', text)
            self.assertIn('kDiagnosticSyncFramesInFlightPrefix = "GPU sync: frames in flight "', text)
            self.assertIn('kDiagnosticHeadlessStartupPath = "GPU: starting headless offscreen scene path"', text)
            self.assertIn('kDiagnosticAppFatalPrefix = "fatal: "', text)
            self.assertIn('kDiagnosticAppStartup = "Starting Vulkan Sample"', text)
            self.assertIn('kDiagnosticResourceSummaryDefaultState = "live-resource-summary"', text)
            self.assertIn('kDiagnosticAppUnsupportedScenePrefix = "Unsupported scene: "', text)
            self.assertIn('kDiagnosticAppVisibleTriangleWindowShowing = "Showing visible triangle window"', text)
            self.assertIn('kDiagnosticAppErrorUnknownArgumentPrefix = "unknown argument: "', text)
            self.assertIn('kDiagnosticWindowPreviewTitle = "Vulkan Sample first runnable - visible triangle gate"', text)
            self.assertIn('kDiagnosticWindowLogPrefix = "Window: "', text)
            self.assertIn('kDiagnosticWindowErrorGetLastErrorSeparator = " failed with GetLastError="', text)
            self.assertIn('kDiagnosticWindowEnteredMessageLoop = "entered message loop"', text)
            self.assertIn('kDiagnosticLogErrorInvalidSeverityPrefix = "invalid log severity: "', text)
            self.assertIn('kDiagnosticVulkanProbeLoaderApiPrefix = "Vulkan loader API "', text)
            self.assertIn(
                'kDiagnosticVulkanProbeEnumerateInstanceVersionUnavailable = "Vulkan loader present; vkEnumerateInstanceVersion unavailable, assuming Vulkan 1.0"',
                text,
            )
            self.assertIn('kDiagnosticGpuMemorySummaryPrefix = "GPU memory summary: "', text)
            self.assertIn('kDiagnosticGpuAllocatorCreated = "GPU allocator created"', text)
            self.assertIn('kDiagnosticResourceUnregisterUnknownPrefix = "GPU resource unregister requested for unknown id: "', text)
            self.assertIn('kDiagnosticOneTimeCommandBeginPrefix = "GPU one-time command: begin "', text)
            self.assertIn('kDiagnosticTextureUploadCopyExtentSeparator = " extent="', text)
            self.assertIn('kDiagnosticTextureUploadExtentDimensionSeparator = "x"', text)
            self.assertIn('kDiagnosticPipelineVariantCacheHitPrefix = "GPU pipeline variant cache: hit "', text)
            self.assertIn('kDiagnosticPipelineCacheCreatesSeparator = " creates="', text)
            self.assertIn('kDiagnosticResourceRegisteredPrefix = "GPU resource registered: "', text)
            self.assertIn('kDiagnosticBufferUploadInitialDataCopiedPrefix = "GPU buffer upload: initial data copied "', text)
            self.assertIn(
                'kDiagnosticDescriptorModelPrefix = "GPU descriptor model: set=0 sceneTexture=0 sceneSampler=1 cameraUniform=2 lightingUniform=3 bindings="',
                text,
            )
            self.assertIn('kDiagnosticDescriptorSetAllocated = "GPU descriptor set: allocated set=0"', text)
            self.assertIn('kDiagnosticFrameGraphPassPrefix = "GPU frame graph pass: "', text)
            self.assertIn('kDiagnosticLiveResourcesPrefix = "Live resources: "', text)
            self.assertIn('kDiagnosticResourceStillLiveAtShutdownPrefix = "GPU resource still live at shutdown: "', text)
            self.assertIn('kDiagnosticTextureSetProceduralAtlasPrefix = "GPU texture set: procedural atlas "', text)
            self.assertIn('kDiagnosticCameraDistanceSummaryPrefix = "distance="', text)
            self.assertIn('kDiagnosticLightDirectionSummaryPrefix = "direction="', text)
            self.assertIn('kDiagnosticMaterialTintSummaryPrefix = "tint="', text)
            self.assertIn('kDiagnosticMaterialPresetReasonPrefix = "preset-"', text)
            self.assertIn('kFileFormatScreenshotImageExtension = ".ppm"', text)
            self.assertIn('kFileFormatScreenshotMetadataExtension = ".json"', text)
            self.assertIn('kFileFormatSceneVertexShaderFile = "triangle.vert.spv"', text)
            self.assertIn('kFileFormatPpmMagicHeader = "P6\\n"', text)
            self.assertIn("kRenderModeCount = 4", text)
            self.assertIn("kRenderModeLitIndex = 0", text)
            self.assertIn("kRenderModeAlbedoIndex = 1", text)
            self.assertIn("kRenderModeNormalIndex = 2", text)
            self.assertIn("kRenderModeUvIndex = 3", text)
            self.assertIn("renderModeName(uint32 index)", text)
            self.assertIn("kRenderModeInputBindings", text)
            self.assertIn("renderModeIndexForKey(int32 keyCode, uint32& outIndex)", text)
            self.assertIn('{49, 0, "lit"}', text)
            self.assertIn('{52, 3, "uv"}', text)
            self.assertIn("kViewPresetInputBindings", text)
            self.assertIn("viewPresetIndexForKey(int32 keyCode, uint32& outIndex)", text)
            self.assertIn('{112, 0, "front"}', text)
            self.assertIn('{115, 3, "isometric"}', text)
            self.assertIn("kDefaultViewPresetIndex = 0", text)
            self.assertIn('kDefaultViewPresetName = "front"', text)
            self.assertIn('kDefaultViewPreset = "front"', text)
            self.assertIn("enum class CameraInputActionHandle", text)
            self.assertIn("kCameraInputBindings", text)
            self.assertIn("cameraInputActionForKey(int32 keyCode, CameraInputActionHandle& outAction)", text)
            self.assertIn('{37, CameraInputActionHandle::OrbitLeft, "orbit-left"}', text)
            self.assertIn('{107, CameraInputActionHandle::ZoomIn, "zoom-in"}', text)
            self.assertIn('{109, CameraInputActionHandle::ZoomOut, "zoom-out"}', text)
            self.assertIn("enum class AnimationInputActionHandle", text)
            self.assertIn("kAnimationInputBindings", text)
            self.assertIn("animationInputActionForKey(int32 keyCode, AnimationInputActionHandle& outAction)", text)
            self.assertIn('{32, AnimationInputActionHandle::PauseToggle, "pause-toggle"}', text)
            self.assertIn('{78, AnimationInputActionHandle::Step, "step"}', text)
            self.assertIn("enum class LightInputActionHandle", text)
            self.assertIn("kLightInputBindings", text)
            self.assertIn("lightInputActionForKey(int32 keyCode, LightInputActionHandle& outAction)", text)
            self.assertIn('{73, LightInputActionHandle::LightYPlus, "light-y-plus"}', text)
            self.assertIn('{48, LightInputActionHandle::DiffuseUp, "diffuse-up"}', text)
            self.assertIn("enum class CaptureInputActionHandle", text)
            self.assertIn("kCaptureInputBindings", text)
            self.assertIn("captureInputActionForKey(int32 keyCode, CaptureInputActionHandle& outAction)", text)
            self.assertIn('{80, CaptureInputActionHandle::Screenshot, "screenshot"}', text)
            self.assertIn("enum class WindowInputActionHandle", text)
            self.assertIn("kWindowInputBindings", text)
            self.assertIn("windowInputActionForKey(int32 keyCode, WindowInputActionHandle& outAction)", text)
            self.assertIn('{27, WindowInputActionHandle::Close, "close"}', text)
            self.assertIn("--scene triangle|quad|textured-quad|textured-cube|textured-cubes", text)
            hlsl_text = hlsl_output.read_text(encoding="utf-8")
            self.assertIn("runtimeMaterialPresetTint", hlsl_text)
            self.assertIn("runtimeAtlasUvForMaterial", hlsl_text)

    def test_gpu_triangle_uses_generated_render_mode_mapping(self) -> None:
        source = (ROOT / "src" / "GpuTriangle.cpp").read_text(encoding="utf-8")
        utils_source = (ROOT / "src" / "VulkanRendererUtils.cpp").read_text(encoding="utf-8")
        app_source = (ROOT / "src" / "App.cpp").read_text(encoding="utf-8")
        window_source = (ROOT / "src" / "Window.cpp").read_text(encoding="utf-8")
        log_source = (ROOT / "src" / "Log.cpp").read_text(encoding="utf-8")
        probe_source = (ROOT / "src" / "VulkanProbe.cpp").read_text(encoding="utf-8")
        triangle_image_source = (ROOT / "src" / "TriangleImage.cpp").read_text(encoding="utf-8")
        main_source = (ROOT / "src" / "main.cpp").read_text(encoding="utf-8")
        utils_header = (ROOT / "include" / "vksample" / "VulkanRendererUtils.hpp").read_text(encoding="utf-8")
        log_header = (ROOT / "include" / "vksample" / "Log.hpp").read_text(encoding="utf-8")

        self.assertIn("Lit = runtime_config::kRenderModeLitIndex", source)
        self.assertIn("Albedo = runtime_config::kRenderModeAlbedoIndex", source)
        self.assertIn("Normal = runtime_config::kRenderModeNormalIndex", source)
        self.assertIn("Uv = runtime_config::kRenderModeUvIndex", source)
        self.assertIn("for (uint32 index = 0; index < runtime_config::kRenderModeCount; ++index)", source)
        self.assertIn("return runtime_config::renderModeName(static_cast<uint32>(mode));", source)
        self.assertIn("renderModeForInputKey(WPARAM key, RenderMode& outMode)", source)
        self.assertIn("runtime_config::renderModeIndexForKey(static_cast<int32>(key), renderModeIndex)", source)
        self.assertIn("applyGeneratedInputDispatch(WindowState& state, HWND hwnd, WPARAM key, const char* logReason)", source)
        self.assertIn("runtime_config::inputDispatchRouteForKey(static_cast<int32>(key), route)", source)
        self.assertIn("applyGeneratedInputDispatch(state, hwnd, event.key, runtime_config::kDiagnosticControlReasonScripted)", source)
        self.assertIn("applyGeneratedInputDispatch(*state, hwnd, wparam, runtime_config::kDiagnosticControlReasonChanged)", source)
        self.assertIn("runtime_config::kInteractiveWindowTitlePrefix", source)
        self.assertIn("runtime_config::kApplicationName", source)
        self.assertIn("runtime_config::kSceneVertexBufferLabel", source)
        self.assertIn("runtime_config::kCameraUniformBufferFrameLabelPrefix", source)
        self.assertIn("runtime_config::kOffscreenReadbackBufferLabel", source)
        self.assertIn("runtime_config::kLogCategoryAppLifecycle", log_header)
        self.assertIn("runtime_config::kLogCategoryRendererResourceMemory", log_header)
        self.assertIn("runtime_config::kLogCategoryRendererValidationStatus", log_header)
        self.assertIn("runtime_config::kDefaultGpuBufferLabel", utils_header)
        self.assertIn("runtime_config::kDefaultReadbackBufferLabel", utils_header)
        self.assertIn("runtime_config::kDiagnosticResourceSummaryDefaultState", utils_header)
        self.assertIn("runtime_config::kDiagnosticGpuStartupPath", source)
        self.assertIn("runtime_config::kDiagnosticCameraControlsPrefix", source)
        self.assertIn("runtime_config::kDiagnosticInitialReason", source)
        self.assertIn("runtime_config::kDiagnosticValidationStatusPrefix", source)
        self.assertIn("runtime_config::kDiagnosticDeviceSelectedPrefix", source)
        self.assertIn("runtime_config::kDiagnosticGraphicsPipelineCreated", source)
        self.assertIn("runtime_config::kDiagnosticMaterialPrefix", source)
        self.assertIn("runtime_config::kDiagnosticRenderObjectsCountPrefix", source)
        self.assertIn("runtime_config::kDiagnosticLightingDirectionPrefix", source)
        self.assertIn("runtime_config::kDiagnosticScreenshotRequestedCapturePrefix", source)
        self.assertIn("runtime_config::kDiagnosticScreenshotMetadataSidecarPrefix", source)
        self.assertIn("runtime_config::kDiagnosticScreenshotOffscreenReadbackPrefix", source)
        self.assertIn("runtime_config::kDiagnosticScreenshotErrorDimensionsMustBePositive", triangle_image_source)
        self.assertIn("runtime_config::kDiagnosticScreenshotErrorOutputOpenFailed", triangle_image_source)
        self.assertIn("runtime_config::kDiagnosticScreenshotWindowCaptureFilePrefix", source)
        self.assertIn("runtime_config::kDiagnosticScreenshotWindowHotkeyCaptureKind", source)
        self.assertIn("runtime_config::kDiagnosticScreenshotImageWrittenEvent", source)
        self.assertIn("runtime_config::kDiagnosticScreenshotHeadlessFrameCaptureKind", source)
        self.assertIn("runtime_config::kDiagnosticWindowTitleTokenSeparator", source)
        self.assertIn("runtime_config::kDiagnosticInputBindingEntrySeparator", source)
        self.assertIn("runtime_config::kDiagnosticDimensionSeparator", source)
        self.assertIn("runtime_config::kDiagnosticStatsHudUnavailableValue", source)
        self.assertIn("runtime_config::kDiagnosticSwapchainCapabilitiesPrefix", source)
        self.assertIn("runtime_config::kDiagnosticPresentedFramePrefix", source)
        self.assertIn("runtime_config::kDiagnosticFrameMetricsPrefix", source)
        self.assertIn("runtime_config::kDiagnosticCameraStatePrefix", source)
        self.assertIn("runtime_config::kDiagnosticAnimationStepRequestedState", source)
        self.assertIn("runtime_config::kDiagnosticScriptedInputFramePrefix", source)
        self.assertIn("runtime_config::kDiagnosticWindowResizedPrefix", source)
        self.assertIn("runtime_config::kDiagnosticErrorStatsHudOverlayCreateFailed", source)
        self.assertIn("runtime_config::kDiagnosticErrorUnsupportedScriptedInputKeyPrefix", source)
        self.assertIn("runtime_config::kDiagnosticErrorHeadlessGpuRequiresScreenshot", source)
        self.assertIn("runtime_config::kDiagnosticErrorRenderPassColorAttachmentRoleInvalid", utils_source)
        self.assertIn("runtime_config::kDiagnosticErrorPipelineVariantCacheKeyMismatch", utils_source)
        self.assertIn("runtime_config::kDiagnosticErrorFileOpenPrefix", utils_source)
        self.assertIn("runtime_config::kDiagnosticErrorOneTimeCommandRequiresFenceWaitBeforeCleanup", utils_source)
        self.assertIn("runtime_config::kDiagnosticErrorMissingVulkanFunctionPrefix", utils_source)
        self.assertIn("runtime_config::kDiagnosticErrorGpuScreenshotOutputOpenFailed", utils_source)
        self.assertIn("runtime_config::kDiagnosticErrorVkResultFailureSeparator", utils_source)
        self.assertIn("runtime_config::kDiagnosticAppStartup", app_source)
        self.assertIn("vksample::runtime_config::kDiagnosticAppFatalPrefix", main_source)
        self.assertIn("runtime_config::kDiagnosticAppUnsupportedScenePrefix", app_source)
        self.assertIn("runtime_config::kDiagnosticAppVisibleTriangleWindowShowing", app_source)
        self.assertIn("runtime_config::kDiagnosticAppErrorUnknownArgumentPrefix", app_source)
        self.assertIn("runtime_config::kDiagnosticWindowPreviewTitle", window_source)
        self.assertIn("runtime_config::kDiagnosticWindowLogPrefix", window_source)
        self.assertIn("runtime_config::kDiagnosticWindowErrorGetLastErrorSeparator", window_source)
        self.assertIn("runtime_config::kDiagnosticWindowEnteredMessageLoop", window_source)
        self.assertIn("runtime_config::kDiagnosticLogErrorInvalidSeverityPrefix", log_source)
        self.assertIn("runtime_config::kDiagnosticVulkanProbeLoaderNotFound", probe_source)
        self.assertIn("runtime_config::kDiagnosticVulkanProbeLoaderApiPrefix", probe_source)
        self.assertIn("runtime_config::kDiagnosticVulkanProbeWindowsOnly", probe_source)
        self.assertIn("runtime_config::kDiagnosticValidationLayerEnabled", source)
        self.assertIn("runtime_config::kDiagnosticSyncFramesInFlightPrefix", source)
        self.assertIn("runtime_config::kDiagnosticHeadlessStartupPath", source)
        self.assertIn("runtime_config::kDiagnosticGpuMemorySummaryPrefix", utils_source)
        self.assertIn("runtime_config::kDiagnosticGpuAllocatorCreated", utils_source)
        self.assertIn("runtime_config::kDiagnosticMemoryReasonVisibleResourceReady", source)
        self.assertIn("runtime_config::kDiagnosticLifecycleGpuWindowShutdownState", source)
        self.assertIn("runtime_config::kDiagnosticResourceEventRegistered", utils_source)
        self.assertIn("runtime_config::kDiagnosticDescriptorEventWritesUpdated", utils_source)
        self.assertIn("runtime_config::kDiagnosticPipelineEventSelected", utils_source)
        self.assertIn("runtime_config::kFileFormatScreenshotImageExtension", source)
        self.assertIn("runtime_config::kFileFormatScreenshotMetadataExtension", source)
        self.assertIn("runtime_config::kFileFormatSceneVertexShaderFile", utils_source)
        self.assertIn("runtime_config::kFileFormatPpmMagicHeader", utils_source)
        self.assertIn("runtime_config::kFileFormatPpmMagicHeader", triangle_image_source)
        self.assertIn("runtime_config::kFileFormatPpmMaxValueSuffix", triangle_image_source)
        self.assertIn("runtime_config::kInputBindingCategoryCamera", source)
        self.assertIn("runtime_config::kStatsHudMetricSourceFrame", source)
        self.assertNotIn('"Vulkan Sample - "', source)
        self.assertNotIn('app.pApplicationName = "Vulkan Sample"', source)
        self.assertNotIn('"scene-vertex-buffer"', source)
        self.assertNotIn('"camera-uniform-buffer-frame-"', source)
        self.assertNotIn('"offscreen-readback-buffer"', source)
        self.assertNotIn('"app.lifecycle"', log_header)
        self.assertNotIn('"renderer.resource.memory"', log_header)
        self.assertNotIn('"renderer.validation.status"', log_header)
        self.assertNotIn('"gpu-buffer"', utils_header)
        self.assertNotIn('"readback-buffer"', utils_header)
        self.assertNotIn('"live-resource-summary"', utils_header)
        self.assertNotIn('"GPU: starting real Vulkan swapchain scene path"', source)
        self.assertNotIn('"Starting Vulkan Sample"', app_source)
        self.assertNotIn('"fatal: "', main_source)
        self.assertNotIn('"Unsupported scene: "', app_source)
        self.assertNotIn('"Showing visible triangle window"', app_source)
        self.assertNotIn('"unknown argument: "', app_source)
        self.assertNotIn('"Vulkan Sample first runnable - visible triangle gate"', window_source)
        self.assertNotIn('"Window: "', window_source)
        self.assertNotIn('" failed with GetLastError="', window_source)
        self.assertNotIn('"entered message loop"', window_source)
        self.assertNotIn('"invalid log severity: "', log_source)
        self.assertNotIn('"Vulkan loader vulkan-1.dll was not found"', probe_source)
        self.assertNotIn('"Vulkan loader API "', probe_source)
        self.assertNotIn('"Runtime Vulkan probe is currently implemented for Windows"', probe_source)
        self.assertNotIn('"GPU camera controls: "', source)
        self.assertNotIn('"GPU animation: speed "', source)
        self.assertNotIn('"Vulkan validation status: "', source)
        self.assertNotIn('"Vulkan validation: "', source)
        self.assertNotIn('"GPU device selected: "', source)
        self.assertNotIn('"GPU: debug messenger created"', source)
        self.assertNotIn('"GPU: VMA allocator created"', source)
        self.assertNotIn('"GPU: graphics pipeline created"', source)
        self.assertNotIn('"GPU: headless offscreen shutdown complete"', source)
        self.assertNotIn('"GPU material: "', source)
        self.assertNotIn('"GPU material preset "', source)
        self.assertNotIn('"GPU material: scene material id count "', source)
        self.assertNotIn('"GPU render objects: count "', source)
        self.assertNotIn('"GPU frame resource ring: slots "', source)
        self.assertNotIn('"GPU: lighting direction "', source)
        self.assertNotIn('"GPU: scene uses rotating instance transforms"', source)
        self.assertNotIn('"GPU: scene instance count "', source)
        self.assertNotIn('"GPU animation: initial time "', source)
        self.assertNotIn('"GPU screenshot: requested capture "', source)
        self.assertNotIn('"GPU screenshot: wrote metadata sidecar: "', source)
        self.assertNotIn('"GPU screenshot: wrote hotkey capture "', source)
        self.assertNotIn('"GPU: wrote readback screenshot: "', source)
        self.assertNotIn('"GPU: wrote offscreen frame dump "', source)
        self.assertNotIn('"GPU: wrote offscreen readback screenshot: "', source)
        self.assertNotIn('"screenshot dimensions must be positive"', triangle_image_source)
        self.assertNotIn('"failed to open screenshot output"', triangle_image_source)
        self.assertNotIn('"GPU screenshot hotkey disabled: swapchain images do not support transfer source readback"', source)
        self.assertNotIn('"window_capture_"', source)
        self.assertNotIn('"frame_"', source)
        self.assertNotIn('"window-hotkey"', source)
        self.assertNotIn('"window-hotkey-request"', source)
        self.assertNotIn('"image-written"', source)
        self.assertNotIn('"metadata-written"', source)
        self.assertNotIn('"headless-frame"', source)
        self.assertNotIn('"window-final"', source)
        self.assertNotIn('"headless-final"', source)
        self.assertNotIn('reason + " " + renderModeName', source)
        self.assertNotIn('String("n/a")', source)
        self.assertNotIn('out << ", ";', source)
        self.assertNotIn('binding.key << " " << binding.label', source)
        self.assertNotIn('+ "x" +', source)
        self.assertNotIn('+ "," +', source)
        self.assertNotIn('"visible-resource-ready"', source)
        self.assertNotIn('"visible-shutdown"', source)
        self.assertNotIn('"gpu-window-shutdown"', source)
        self.assertNotIn('"headless-resource-ready"', source)
        self.assertNotIn('"headless-shutdown"', source)
        self.assertNotIn('inputBindingSummary("camera")', source)
        self.assertNotIn('inputBindingSummary("render")', source)
        self.assertNotIn('inputBindingSummary("light")', source)
        self.assertNotIn('inputBindingSummary("animation")', source)
        self.assertNotIn('inputBindingSummary("capture")', source)
        self.assertNotIn('source == "frame"', source)
        self.assertNotIn('"GPU swapchain capabilities: selected format="', source)
        self.assertNotIn('"GPU: creating swapchain resources "', source)
        self.assertNotIn('"GPU: swapchain created"', source)
        self.assertNotIn('"GPU: swapchain recreate requested while minimized"', source)
        self.assertNotIn('"GPU: swapchain recreate requested after resize"', source)
        self.assertNotIn('"GPU: swapchain out of date during acquire"', source)
        self.assertNotIn('"GPU: swapchain recreate requested after present"', source)
        self.assertNotIn('"GPU: recreating swapchain resources"', source)
        self.assertNotIn('"GPU: presented frame "', source)
        self.assertNotIn('"GPU frame metrics: frame "', source)
        self.assertNotIn('"GPU: rendered frames total "', source)
        self.assertNotIn('"GPU: offscreen render submitted frame "', source)
        self.assertNotIn('"GPU camera: "', source)
        self.assertNotIn('"GPU camera preset: "', source)
        self.assertNotIn('"GPU render mode: "', source)
        self.assertNotIn('"GPU light: "', source)
        self.assertNotIn('"GPU animation: "', source)
        self.assertNotIn('"step requested"', source)
        self.assertNotIn('"step ignored while running"', source)
        self.assertNotIn('"GPU animation: stepped one frame"', source)
        self.assertNotIn('"GPU scripted input: scheduled "', source)
        self.assertNotIn('"GPU scripted resize: scheduled "', source)
        self.assertNotIn('"GPU scripted input: frame "', source)
        self.assertNotIn('"GPU scripted resize: frame "', source)
        self.assertNotIn('"GPU window: WM_CREATE"', source)
        self.assertNotIn('"GPU window: minimized"', source)
        self.assertNotIn('"GPU window: resized to "', source)
        self.assertNotIn('"GPU window: WM_DESTROY"', source)
        self.assertNotIn('"failed to create stats HUD overlay"', source)
        self.assertNotIn('"unsupported scripted input key: "', source)
        self.assertNotIn('"invalid scripted input; expected FRAME:KEY"', source)
        self.assertNotIn('"invalid scripted input frame: "', source)
        self.assertNotIn('"invalid scripted resize; expected FRAME:WIDTHxHEIGHT"', source)
        self.assertNotIn('"invalid scripted resize: "', source)
        self.assertNotIn('"failed to create GPU window"', source)
        self.assertNotIn('"failed to create stats HUD brush"', source)
        self.assertNotIn('"no Vulkan physical devices found"', source)
        self.assertNotIn('"swapchain images do not support transfer source readback"', source)
        self.assertNotIn('"swapchain images do not support transfer destination HUD overlay"', source)
        self.assertNotIn('"--headless-gpu requires --screenshot"', source)
        self.assertNotIn('"GPU: validation layer enabled: VK_LAYER_KHRONOS_validation"', source)
        self.assertNotIn('"GPU: validation requested but VK_LAYER_KHRONOS_validation is not available"', source)
        self.assertNotIn('"GPU: debug utils extension enabled"', source)
        self.assertNotIn('"GPU: VK_EXT_debug_utils is not available"', source)
        self.assertNotIn('"GPU stats HUD framebuffer overlay: upload buffer created"', source)
        self.assertNotIn('"GPU sync: frames in flight "', source)
        self.assertNotIn('"GPU timestamp query status: enabled validBits="', source)
        self.assertNotIn('"GPU timestamp query status: unavailable validBits="', source)
        self.assertNotIn('" periodNs="', source)
        self.assertNotIn('" frameSlots="', source)
        self.assertNotIn('"GPU: shutdown complete"', source)
        self.assertNotIn('"GPU: starting headless offscreen scene path"', source)
        self.assertNotIn('"GPU: scene geometry: "', source)
        self.assertNotIn('"GPU stats HUD: "', source)
        self.assertNotIn('"distance="', source)
        self.assertNotIn('" fov="', source)
        self.assertNotIn('" yaw="', source)
        self.assertNotIn('" pitch="', source)
        self.assertNotIn('" paused="', source)
        self.assertNotIn('"direction="', source)
        self.assertNotIn('" ambient="', source)
        self.assertNotIn('" diffuse="', source)
        self.assertNotIn('"tint="', source)
        self.assertNotIn('" textureMix="', source)
        self.assertNotIn('" emissive="', source)
        self.assertNotIn('"preset-"', source)
        self.assertNotIn('"GPU memory summary: "', utils_source)
        self.assertNotIn('"GPU allocator created"', utils_source)
        self.assertNotIn('"GPU buffer allocated: "', utils_source)
        self.assertNotIn('"GPU image allocated: "', utils_source)
        self.assertNotIn('"vma-allocator"', utils_source)
        self.assertNotIn('"offscreen-color-image"', utils_source)
        self.assertNotIn('"depth-image"', utils_source)
        self.assertNotIn('"procedural-texture-image"', utils_source)
        self.assertNotIn('"procedural-texture-staging-buffer"', utils_source)
        self.assertNotIn('"GPU resource unregister requested for unknown id: "', utils_source)
        self.assertNotIn('"GPU resource unregistered: "', utils_source)
        self.assertNotIn('"GPU one-time command: resources released "', utils_source)
        self.assertNotIn('"GPU one-time command: begin "', utils_source)
        self.assertNotIn('" queueFamily="', utils_source)
        self.assertNotIn('"GPU one-time command: submit "', utils_source)
        self.assertNotIn('" waitForFence="', utils_source)
        self.assertNotIn('"GPU one-time command: complete "', utils_source)
        self.assertNotIn('" waited=true"', utils_source)
        self.assertNotIn('"GPU texture upload plan: "', utils_source)
        self.assertNotIn('"GPU texture upload: staging buffer ready bytes="', utils_source)
        self.assertNotIn('"GPU texture upload: transition "', utils_source)
        self.assertNotIn('"->"', utils_source)
        self.assertNotIn('"GPU texture upload: copy buffer-to-image bytes="', utils_source)
        self.assertNotIn('" extent="', utils_source)
        self.assertNotIn('"GPU texture upload: submitted and waited fence="', utils_source)
        self.assertNotIn('"GPU texture upload: transient resources released"', utils_source)
        self.assertNotIn('"GPU shader interface contract: "', utils_source)
        self.assertNotIn('"GPU pipeline variant: "', utils_source)
        self.assertNotIn('"GPU pipeline variant cache: hit "', utils_source)
        self.assertNotIn('"GPU pipeline variant cache: miss "', utils_source)
        self.assertNotIn('"GPU pipeline variant cache: created "', utils_source)
        self.assertNotIn('" hits="', utils_source)
        self.assertNotIn('" misses="', utils_source)
        self.assertNotIn('" creates="', utils_source)
        self.assertNotIn('"GPU resource registered: "', utils_source)
        self.assertNotIn('"GPU resource label applied: "', utils_source)
        self.assertNotIn('"GPU buffer upload: initial data copied "', utils_source)
        self.assertNotIn('" bytes="', utils_source)
        self.assertNotIn('"GPU descriptor model: set=0 sceneTexture=0 sceneSampler=1 cameraUniform=2 lightingUniform=3 bindings="', utils_source)
        self.assertNotIn('"GPU descriptor layout: created set=0 bindings="', utils_source)
        self.assertNotIn('"GPU descriptor pool: created set=0 maxSets=1 poolSizes="', utils_source)
        self.assertNotIn('"GPU descriptor set: allocated set=0"', utils_source)
        self.assertNotIn('"GPU descriptor set: wrote bindings=4"', utils_source)
        self.assertNotIn('"GPU frame graph pass: "', utils_source)
        self.assertNotIn('"render pass descriptor color attachment must use RenderAttachmentRole::Color"', utils_source)
        self.assertNotIn('"render pass descriptor color attachment format is undefined"', utils_source)
        self.assertNotIn('"render pass descriptor depth attachment must use RenderAttachmentRole::Depth"', utils_source)
        self.assertNotIn('"render pass descriptor depth attachment format is undefined"', utils_source)
        self.assertNotIn('"unsupported frame graph pass kind"', utils_source)
        self.assertNotIn('"scene frame graph pass must have one color attachment"', utils_source)
        self.assertNotIn('"scene frame graph pass must write depth"', utils_source)
        self.assertNotIn('"pipeline variant cache index is out of range"', utils_source)
        self.assertNotIn('"pipeline variant key does not match frame graph pass"', utils_source)
        self.assertNotIn('"pipeline variant key shader interface version mismatch"', utils_source)
        self.assertNotIn('"pipeline variant cache key mismatch"', utils_source)
        self.assertNotIn('"failed to open "', utils_source)
        self.assertNotIn('"one-time command submission requires fence wait before transient cleanup"', utils_source)
        self.assertNotIn('"one-time command submission is not initialized"', utils_source)
        self.assertNotIn('"vulkan-1.dll not found"', utils_source)
        self.assertNotIn('"vkGetInstanceProcAddr not found"', utils_source)
        self.assertNotIn('"required global Vulkan functions missing"', utils_source)
        self.assertNotIn('"missing vk"', utils_source)
        self.assertNotIn('"no graphics+present queue family found"', utils_source)
        self.assertNotIn('"no graphics queue family found"', utils_source)
        self.assertNotIn('"no compatible Vulkan memory type found"', utils_source)
        self.assertNotIn('"failed to open GPU screenshot output"', utils_source)
        self.assertNotIn('" failed with VkResult "', utils_source)
        self.assertNotIn('".ppm"', source)
        self.assertNotIn('".json"', source)
        self.assertNotIn('"triangle.vert.spv"', utils_source)
        self.assertNotIn('"P6\\n"', triangle_image_source)
        self.assertNotIn('"\\n255\\n"', triangle_image_source)
        self.assertNotIn('"triangle.frag.spv"', utils_source)
        self.assertNotIn('"P6\\n"', utils_source)
        self.assertNotIn('"\\n255\\n"', utils_source)
        self.assertNotIn('" colorAttachments="', utils_source)
        self.assertNotIn('" hasDepth="', utils_source)
        self.assertNotIn('" writesDepth="', utils_source)
        self.assertNotIn('" colorInitial="', utils_source)
        self.assertNotIn('" colorFinal="', utils_source)
        self.assertNotIn('" depthFinal="', utils_source)
        self.assertNotIn('"Live resources: "', utils_source)
        self.assertNotIn('"GPU resource still live at shutdown: "', utils_source)
        self.assertNotIn('"GPU texture set: procedural atlas "', utils_source)
        self.assertNotIn('" textures grid="', utils_source)
        self.assertNotIn('" tile="', utils_source)
        self.assertNotIn('"r8g8b8a8-unorm"', utils_source)
        self.assertNotIn('"registered"', utils_source)
        self.assertNotIn('"unregister-unknown"', utils_source)
        self.assertNotIn('"unregistered"', utils_source)
        self.assertNotIn('context.resource.type = "allocator"', utils_source)
        self.assertNotIn('"allocator-created"', utils_source)
        self.assertNotIn('"model"', utils_source)
        self.assertNotIn('"layout-created"', utils_source)
        self.assertNotIn('"pool-created"', utils_source)
        self.assertNotIn('"set-allocated"', utils_source)
        self.assertNotIn('"writes-updated"', utils_source)
        self.assertNotIn('"selected"', utils_source)
        self.assertIn("applyCameraPresetForInputKey(WindowState& state, WPARAM key)", source)
        self.assertIn("runtime_config::viewPresetIndexForKey(static_cast<int32>(key), viewPresetIndex)", source)
        self.assertIn("runtime_config::kDefaultViewPresetName", source)
        self.assertIn("applyCameraInputAction(WindowState& state, WPARAM key)", source)
        self.assertIn("runtime_config::cameraInputActionForKey(static_cast<int32>(key), action)", source)
        self.assertIn("applyAnimationInputAction(WindowState& state, WPARAM key)", source)
        self.assertIn("runtime_config::animationInputActionForKey(static_cast<int32>(key), action)", source)
        self.assertIn("applyLightInputAction(WindowState& state, WPARAM key)", source)
        self.assertIn("runtime_config::lightInputActionForKey(static_cast<int32>(key), action)", source)
        self.assertIn("applyCaptureInputAction(WindowState& state, WPARAM key)", source)
        self.assertIn("runtime_config::captureInputActionForKey(static_cast<int32>(key), action)", source)
        self.assertIn("applyWindowInputAction(WindowState& state, HWND hwnd, WPARAM key)", source)
        self.assertIn("runtime_config::windowInputActionForKey(static_cast<int32>(key), action)", source)
        self.assertNotIn('if (value == "albedo")', source)
        self.assertNotIn('return "normal";', source)
        self.assertNotIn("case '1':\n        state.renderMode = RenderMode::Lit;", source)
        self.assertNotIn("case '1':\n                state->renderMode = RenderMode::Lit;", source)
        self.assertNotIn("case '4':\n        state.renderMode = RenderMode::Uv;", source)
        self.assertNotIn("case '4':\n                state->renderMode = RenderMode::Uv;", source)
        self.assertNotIn("case VK_F1:", source)
        self.assertNotIn("case VK_F4:", source)
        self.assertNotIn("case VK_LEFT:", source)
        self.assertNotIn("case VK_RIGHT:", source)
        self.assertNotIn("case VK_OEM_PLUS:", source)
        self.assertNotIn("case VK_ADD:", source)
        self.assertNotIn("case VK_SUBTRACT:", source)
        self.assertNotIn("case VK_SPACE:", source)
        self.assertNotIn("case VK_ESCAPE:", source)
        self.assertNotIn("case 'N':", source)
        self.assertNotIn("case 'I':", source)
        self.assertNotIn("case 'K':", source)
        self.assertNotIn("case 'J':", source)
        self.assertNotIn("case 'L':", source)
        self.assertNotIn("case 'U':", source)
        self.assertNotIn("case 'O':", source)
        self.assertNotIn("case '7':", source)
        self.assertNotIn("case '8':", source)
        self.assertNotIn("case '9':", source)
        self.assertNotIn("case '0':", source)
        self.assertNotIn("case 'P':", source)
        self.assertNotIn("case 'R':", source)
        self.assertNotIn("runtime_config::kViewPresets[0].name", source)
        self.assertNotIn("runtime_config::kViewPresets[1].name", source)

    def test_runtime_tuning_drives_scenario_enums(self) -> None:
        import run_scenario

        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        self.assertEqual(run_scenario.ALLOWED_SCENES, set(data["scenes"]))
        self.assertEqual(run_scenario.ALLOWED_SHADER_MODES, set(data["renderModes"]))
        self.assertEqual(run_scenario.ALLOWED_VIEWS, {preset["name"] for preset in data["viewPresets"]})

    def test_semantic_validation_rejects_inverted_camera_range(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["camera"]["distanceMin"] = 9.0
        invalid["camera"]["distanceMax"] = 2.0

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("camera.distance minimum must be <= maximum", proc.stdout)

    def test_semantic_validation_rejects_missing_default_view_preset(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["appDefaults"].pop("viewPreset")

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("appDefaults missing required key: viewPreset", proc.stdout)

    def test_semantic_validation_rejects_unknown_default_view_preset(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["appDefaults"]["viewPreset"] = "diagonal"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("appDefaults.viewPreset must be listed in viewPresets", proc.stdout)

    def test_semantic_validation_rejects_custom_default_view_preset(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["appDefaults"]["viewPreset"] = "custom"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("appDefaults.viewPreset must not be custom", proc.stdout)

    def test_semantic_validation_rejects_bad_scene_geometry(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["sceneGeometry"][0]["indices"] = [0, 1]
        invalid["sceneGeometry"][0]["vertices"][0]["normal"] = [0.0, 0.0, 0.5]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("indices must contain complete triangles", proc.stdout)
        self.assertIn("normal must be unit length", proc.stdout)

    def test_semantic_validation_rejects_duplicate_input_alias(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][1]["aliases"] = [invalid["inputBindings"][0]["key"]]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("inputBindings alias is duplicated", proc.stdout)

    def test_semantic_validation_rejects_missing_render_mode_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][0].pop("renderMode")

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("renderMode must be a non-empty string for render bindings", proc.stdout)
        self.assertIn("inputBindings render bindings missing render modes: lit", proc.stdout)

    def test_semantic_validation_rejects_unknown_render_mode_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][0]["renderMode"] = "wireframe"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("renderMode references unknown render mode: wireframe", proc.stdout)
        self.assertIn("inputBindings render bindings missing render modes: lit", proc.stdout)

    def test_semantic_validation_rejects_missing_view_preset_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][4].pop("viewPreset")

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("viewPreset must be a non-empty string for camera view bindings", proc.stdout)
        self.assertIn("inputBindings camera view bindings missing view presets: front", proc.stdout)

    def test_semantic_validation_rejects_unknown_view_preset_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][4]["viewPreset"] = "diagonal"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("viewPreset references unknown view preset: diagonal", proc.stdout)
        self.assertIn("inputBindings camera view bindings missing view presets: front", proc.stdout)

    def test_semantic_validation_rejects_custom_view_preset_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][4]["viewPreset"] = "custom"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("viewPreset must not target custom", proc.stdout)
        self.assertIn("inputBindings camera view bindings missing view presets: front", proc.stdout)

    def test_semantic_validation_rejects_missing_camera_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"] = [binding for binding in invalid["inputBindings"] if binding["action"] != "orbit-left"]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("inputBindings camera action bindings missing actions: orbit-left", proc.stdout)

    def test_semantic_validation_rejects_unknown_camera_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][8]["action"] = "orbit-diagonal"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("action is not an allowed camera action: orbit-diagonal", proc.stdout)
        self.assertIn("inputBindings camera action bindings missing actions: orbit-left", proc.stdout)

    def test_semantic_validation_rejects_bad_alternate_win32_key(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][12]["alternateWin32Keys"] = ["VK_NOT_REAL"]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("alternateWin32Keys[0] is not an allowed virtual key token: VK_NOT_REAL", proc.stdout)

    def test_semantic_validation_rejects_missing_animation_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"] = [binding for binding in invalid["inputBindings"] if binding["action"] != "pause-toggle"]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("inputBindings animation action bindings missing actions: pause-toggle", proc.stdout)

    def test_semantic_validation_rejects_unknown_animation_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][27]["action"] = "rewind"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("action is not an allowed animation action: rewind", proc.stdout)
        self.assertIn("inputBindings animation action bindings missing actions: pause-toggle", proc.stdout)

    def test_semantic_validation_rejects_missing_light_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"] = [binding for binding in invalid["inputBindings"] if binding["action"] != "light-y-plus"]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("inputBindings light action bindings missing actions: light-y-plus", proc.stdout)

    def test_semantic_validation_rejects_unknown_light_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][17]["action"] = "light-spiral"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("action is not an allowed light action: light-spiral", proc.stdout)
        self.assertIn("inputBindings light action bindings missing actions: light-y-plus", proc.stdout)

    def test_semantic_validation_rejects_missing_capture_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"] = [binding for binding in invalid["inputBindings"] if binding["action"] != "screenshot"]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("inputBindings capture action bindings missing actions: screenshot", proc.stdout)

    def test_semantic_validation_rejects_unknown_capture_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][29]["action"] = "video-record"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("action is not an allowed capture action: video-record", proc.stdout)
        self.assertIn("inputBindings capture action bindings missing actions: screenshot", proc.stdout)

    def test_semantic_validation_rejects_missing_window_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"] = [binding for binding in invalid["inputBindings"] if binding["action"] != "close"]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("inputBindings window action bindings missing actions: close", proc.stdout)

    def test_semantic_validation_rejects_unknown_window_action_input_mapping(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["inputBindings"][30]["action"] = "minimize"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("action is not an allowed window action: minimize", proc.stdout)
        self.assertIn("inputBindings window action bindings missing actions: close", proc.stdout)

    def test_semantic_validation_rejects_unknown_usage_placeholder(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["commandLineUsage"].append("[--bad {notARealPlaceholder}]")

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("unknown placeholder", proc.stdout)

    def test_semantic_validation_rejects_duplicate_command_line_option(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["commandLineOptions"].append(copy.deepcopy(invalid["commandLineOptions"][0]))

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("commandLineOptions name is duplicated", proc.stdout)

    def test_semantic_validation_rejects_bad_scenario_render_option(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["scenarioRenderOptions"].append(copy.deepcopy(invalid["scenarioRenderOptions"][0]))
        invalid["scenarioRenderOptions"][1]["verifierOption"] = "--not-registered"

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("scenarioRenderOptions key is duplicated", proc.stdout)
        self.assertIn("verifierOption is unregistered", proc.stdout)

    def test_semantic_validation_rejects_bad_stats_hud_metric(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["statsHud"]["metrics"].append({
            "id": "mystery",
            "label": "Mystery",
            "unit": "",
            "precision": 1,
            "source": "mystery-source",
            "aggregation": "mystery-aggregation",
        })
        invalid["statsHud"]["sampleIntervalFrames"] = 0
        invalid["statsHud"]["sampleWindowFrames"] = 0
        invalid["statsHud"]["overlay"]["textColor"] = [300, 245, 255]
        invalid["statsHud"]["defaultProfile"] = "missing"
        invalid["statsHud"]["profiles"][0]["metrics"].append("not-a-metric")
        invalid["statsHud"]["metrics"][13]["aggregation"] = "average"
        invalid["statsHud"]["glyphs"]["characters"][0]["rows"][0] = "01210"
        invalid["statsHud"]["glyphs"]["characters"][1]["char"] = invalid["statsHud"]["glyphs"]["characters"][0]["char"]

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("statsHud.sampleIntervalFrames must be >= 1", proc.stdout)
        self.assertIn("statsHud.sampleWindowFrames must be >= 1", proc.stdout)
        self.assertIn("statsHud.metrics[14].source is not supported", proc.stdout)
        self.assertIn("statsHud.metrics[14].aggregation is not supported", proc.stdout)
        self.assertIn("statsHud.metrics[13] cannot aggregate source: frame", proc.stdout)
        self.assertIn("statsHud.overlay.textColor[0] must be <= 255", proc.stdout)
        self.assertIn("statsHud.defaultProfile must reference a defined profile", proc.stdout)
        self.assertIn("references unknown metric", proc.stdout)
        self.assertIn("statsHud.glyphs.characters[0].rows[0] must contain only 0 or 1", proc.stdout)
        self.assertIn("statsHud glyph char is duplicated", proc.stdout)

    def test_semantic_validation_rejects_bad_diagnostic_messages(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        del invalid["diagnosticMessages"]["gpuStartupPath"]
        invalid["diagnosticMessages"]["cameraControlsPrefix"] = ""

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("diagnosticMessages missing required key: gpuStartupPath", proc.stdout)
        self.assertIn("diagnosticMessages.cameraControlsPrefix must be a non-empty string", proc.stdout)

    def test_semantic_validation_rejects_bad_file_format_contracts(self) -> None:
        data = json.loads((ROOT / "data/runtime-tuning.json").read_text(encoding="utf-8"))
        invalid = copy.deepcopy(data)
        invalid["fileFormatContracts"]["screenshotImageExtension"] = "ppm"
        invalid["fileFormatContracts"]["ppmMagicHeader"] = ""

        proc = self.run_generator_with_data(invalid)

        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("fileFormatContracts.screenshotImageExtension must start with .", proc.stdout)
        self.assertIn("fileFormatContracts.ppmMagicHeader must be a non-empty string", proc.stdout)


if __name__ == "__main__":
    unittest.main()
