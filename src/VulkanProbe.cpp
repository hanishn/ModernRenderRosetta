#include "vksample/VulkanProbe.hpp"
#include "vksample/RuntimeConfig.hpp"

#if defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#endif

#include <sstream>

namespace vksample {

namespace {
constexpr uint32 VK_MAKE_API_VERSION_LOCAL(uint32 variant, uint32 major, uint32 minor, uint32 patch) {
    return (variant << 29U) | (major << 22U) | (minor << 12U) | patch;
}
} // namespace

VulkanProbeResult probeVulkanLoader() {
    VulkanProbeResult result;
#if defined(_WIN32)
    HMODULE loader = LoadLibraryA("vulkan-1.dll");
    if (!loader) {
        result.message = runtime_config::kDiagnosticVulkanProbeLoaderNotFound;
        return result;
    }

    using EnumerateInstanceVersionFn = int(__stdcall*)(uint32*);
    auto enumerateInstanceVersion = reinterpret_cast<EnumerateInstanceVersionFn>(GetProcAddress(loader, "vkEnumerateInstanceVersion"));

    result.loaderAvailable = true;
    if (enumerateInstanceVersion) {
        uint32 version = 0;
        const int status = enumerateInstanceVersion(&version);
        if (status == 0 && version != 0) {
            result.apiVersion = version;
            result.message = String(runtime_config::kDiagnosticVulkanProbeLoaderApiPrefix) + formatVulkanVersion(version);
        } else {
            result.apiVersion = VK_MAKE_API_VERSION_LOCAL(0, 1, 0, 0);
            result.message = runtime_config::kDiagnosticVulkanProbeLoaderNoApiVersion;
        }
    } else {
        result.apiVersion = VK_MAKE_API_VERSION_LOCAL(0, 1, 0, 0);
        result.message = runtime_config::kDiagnosticVulkanProbeEnumerateInstanceVersionUnavailable;
    }
    FreeLibrary(loader);
#else
    result.message = runtime_config::kDiagnosticVulkanProbeWindowsOnly;
#endif
    return result;
}

String formatVulkanVersion(uint32 version) {
    const auto major = (version >> 22U) & 0x7FU;
    const auto minor = (version >> 12U) & 0x3FFU;
    const auto patch = version & 0xFFFU;
    std::ostringstream out;
    out << major << '.' << minor << '.' << patch;
    return out.str();
}

} // namespace vksample
