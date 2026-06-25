#pragma once

#include <filesystem>

#include "vksample/RuntimeConfig.hpp"
#include "vksample/core/Types.hpp"

namespace vksample {

class Logger;

struct GpuRunOptions {
    int32 width = runtime_config::kDefaultGpuWidth;
    int32 height = runtime_config::kDefaultGpuHeight;
    int32 frames = runtime_config::kDefaultGpuFrames;
    int32 holdSeconds = runtime_config::kDefaultHoldSeconds;
    bool validate = false;
    bool isolateInput = false;
    bool statsHud = runtime_config::kDefaultStatsHudEnabled;
    String statsHudProfile = runtime_config::kDefaultStatsHudProfile;
    String scene = runtime_config::kDefaultScene;
    std::filesystem::path screenshot;
    std::filesystem::path frameDumpDir;
    std::filesystem::path shaderDir;
    float32 lightDirection[3] = {runtime_config::kDefaultLightDirectionX, runtime_config::kDefaultLightDirectionY,
                                 runtime_config::kDefaultLightDirectionZ};
    float32 lightAmbient = runtime_config::kDefaultLightAmbient;
    float32 lightDiffuse = runtime_config::kDefaultLightDiffuse;
    float32 clearColor[3] = {runtime_config::kDefaultClearColorR, runtime_config::kDefaultClearColorG, runtime_config::kDefaultClearColorB};
    float32 materialTint[3] = {runtime_config::kDefaultMaterialTintR, runtime_config::kDefaultMaterialTintG,
                               runtime_config::kDefaultMaterialTintB};
    float32 materialTextureMix = runtime_config::kDefaultMaterialTextureMix;
    float32 materialEmissive = runtime_config::kDefaultMaterialEmissive;
    String renderMode = runtime_config::kRenderModes[0];
    String viewPreset = runtime_config::kViewPresets[0].name;
    float32 cameraDistance = runtime_config::kDefaultCameraDistance;
    float32 cameraFovDegrees = runtime_config::kDefaultCameraFovDegrees;
    bool hasCameraYaw = false;
    float32 cameraYawRadians = runtime_config::kDefaultCameraYawRadians;
    bool hasCameraPitch = false;
    float32 cameraPitchRadians = runtime_config::kDefaultCameraPitchRadians;
    float32 animationTimeSeconds = runtime_config::kDefaultAnimationTimeSeconds;
    float32 animationSpeed = runtime_config::kDefaultAnimationSpeed;
    Vector<String> scriptedInputs;
    Vector<String> scriptedResizes;
};

void runGpuTriangle(const GpuRunOptions& options, Logger& logger);
void runGpuOffscreen(const GpuRunOptions& options, Logger& logger);

} // namespace vksample
