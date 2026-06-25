#pragma once

#include "vksample/RuntimeConfig.hpp"
#include "vksample/core/Types.hpp"

namespace vksample {

inline constexpr uint32 MaterialPresetCount = runtime_config::kMaterialPresetCount;
inline constexpr uint32 TextureAtlasColumns = runtime_config::kTextureAtlasColumns;
inline constexpr uint32 TextureAtlasRows = runtime_config::kTextureAtlasRows;
inline constexpr uint32 TextureSetCount = TextureAtlasColumns * TextureAtlasRows;
inline constexpr uint32 TextureAtlasTileSize = runtime_config::kTextureAtlasTileSize;

struct Vertex {
    float32 position[3];
    float32 normal[3];
    float32 color[3];
    float32 uv[2];
};

struct SceneInstance {
    float32 offset[3];
    float32 scale;
    float32 spinOffset;
    uint32 materialId;
};

struct InstanceTransformRows {
    float32 row0[4];
    float32 row1[4];
    float32 row2[4];
    float32 row3[4];
};

struct InstanceDrawData {
    InstanceTransformRows transform;
    float32 material[4];
};

struct SceneRenderObject {
    InstanceTransformRows transform;
    uint32 materialId;
};

struct SceneGeometry {
    Vector<Vertex> vertices;
    Vector<uint16> indices;
    bool rotates = false;
    Vector<SceneInstance> instances;
};

SceneGeometry makeSceneGeometry(const String& scene);

} // namespace vksample
