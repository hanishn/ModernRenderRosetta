#pragma once

#include <filesystem>

#include "vksample/core/Types.hpp"

namespace vksample {

void writeTrianglePpm(const std::filesystem::path& path, int32 width, int32 height);

} // namespace vksample
