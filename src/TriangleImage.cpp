#include "vksample/TriangleImage.hpp"
#include "vksample/RuntimeConfig.hpp"

#include <algorithm>
#include <array>
#include <cstdint>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <vector>

namespace vksample {

namespace {
struct Vec2 {
    float32 x = 0.0f;
    float32 y = 0.0f;
};

float32 edge(Vec2 a, Vec2 b, Vec2 c) {
    return (c.x - a.x) * (b.y - a.y) - (c.y - a.y) * (b.x - a.x);
}
} // namespace

void writeTrianglePpm(const std::filesystem::path& path, int width, int height) {
    if (width <= 0 || height <= 0) {
        throw std::runtime_error(runtime_config::kDiagnosticScreenshotErrorDimensionsMustBePositive);
    }

    std::filesystem::create_directories(path.parent_path());
    Vector<uint8> pixels(static_cast<std::size_t>(width) * static_cast<std::size_t>(height) * 3U, 24U);

    const Vec2 a{width * 0.50f, height * 0.16f};
    const Vec2 b{width * 0.18f, height * 0.82f};
    const Vec2 c{width * 0.84f, height * 0.78f};
    const float32 area = edge(a, b, c);

    for (int y = 0; y < height; ++y) {
        for (int x = 0; x < width; ++x) {
            const Vec2 p{static_cast<float32>(x) + 0.5f, static_cast<float32>(y) + 0.5f};
            const float32 w0 = edge(b, c, p) / area;
            const float32 w1 = edge(c, a, p) / area;
            const float32 w2 = edge(a, b, p) / area;
            if (w0 >= 0.0f && w1 >= 0.0f && w2 >= 0.0f) {
                const auto offset = (static_cast<std::size_t>(y) * static_cast<std::size_t>(width) + static_cast<std::size_t>(x)) * 3U;
                pixels[offset + 0] = static_cast<uint8>(std::clamp(w0 * 255.0f, 0.0f, 255.0f));
                pixels[offset + 1] = static_cast<uint8>(std::clamp(w1 * 255.0f, 0.0f, 255.0f));
                pixels[offset + 2] = static_cast<uint8>(std::clamp(w2 * 255.0f, 0.0f, 255.0f));
            }
        }
    }

    std::ofstream out(path, std::ios::binary | std::ios::trunc);
    if (!out) {
        throw std::runtime_error(runtime_config::kDiagnosticScreenshotErrorOutputOpenFailed);
    }
    out << runtime_config::kFileFormatPpmMagicHeader << width << runtime_config::kFileFormatPpmDimensionSeparator << height
        << runtime_config::kFileFormatPpmMaxValueSuffix;
    out.write(reinterpret_cast<const char*>(pixels.data()), static_cast<std::streamsize>(pixels.size()));
}

} // namespace vksample
