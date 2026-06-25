#pragma once

#include <filesystem>

#include "vksample/Log.hpp"
#include "vksample/RuntimeConfig.hpp"
#include "vksample/core/Types.hpp"

namespace vksample {

struct AppOptions {
    String scene = runtime_config::kDefaultScene;
    int32 frames = runtime_config::kDefaultAppFrames;
    int32 width = runtime_config::kDefaultAppWidth;
    int32 height = runtime_config::kDefaultAppHeight;
    bool validate = false;
    bool showWindow = false;
    bool gpu = false;
    bool headlessGpu = false;
    bool isolateInput = false;
    bool statsHud = runtime_config::kDefaultStatsHudEnabled;
    String statsHudProfile = runtime_config::kDefaultStatsHudProfile;
    int32 holdSeconds = runtime_config::kDefaultHoldSeconds;
    std::filesystem::path logFile;
    std::filesystem::path screenshot;
    std::filesystem::path frameDumpDir;
    std::filesystem::path shaderDir;
    LogFilterOptions logFilters;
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

int run(const AppOptions& options);
AppOptions parseArgs(int argc, char** argv);

} // namespace vksample
