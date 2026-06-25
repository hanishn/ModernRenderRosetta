#pragma once

#include "vksample/core/Types.hpp"

namespace vksample {

struct VulkanProbeResult {
    bool loaderAvailable = false;
    uint32 apiVersion = 0;
    String message;
};

VulkanProbeResult probeVulkanLoader();
String formatVulkanVersion(uint32 version);

} // namespace vksample
