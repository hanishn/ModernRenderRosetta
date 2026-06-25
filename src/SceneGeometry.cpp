#include "vksample/SceneGeometry.hpp"

namespace vksample {
namespace {

Vertex makeVertex(const runtime_config::SceneVertexConfig& source) {
    return {
        {source.position[0], source.position[1], source.position[2]},
        {source.normal[0], source.normal[1], source.normal[2]},
        {source.color[0], source.color[1], source.color[2]},
        {source.uv[0], source.uv[1]},
    };
}

SceneInstance makeInstance(const runtime_config::SceneInstanceConfig& source) {
    return {{source.offset[0], source.offset[1], source.offset[2]}, source.scale, source.spinOffset, source.materialId};
}

} // namespace

SceneGeometry makeSceneGeometry(const String& scene) {
    for (const auto& config : runtime_config::kSceneGeometries) {
        if (scene != config.name) {
            continue;
        }

        SceneGeometry geometry{};
        geometry.rotates = config.rotates;
        geometry.vertices.reserve(config.vertexCount);
        for (uint32 index = 0; index < config.vertexCount; ++index) {
            geometry.vertices.push_back(makeVertex(config.vertices[index]));
        }
        geometry.indices.reserve(config.indexCount);
        for (uint32 index = 0; index < config.indexCount; ++index) {
            geometry.indices.push_back(config.indices[index]);
        }
        geometry.instances.reserve(config.instanceCount);
        for (uint32 index = 0; index < config.instanceCount; ++index) {
            geometry.instances.push_back(makeInstance(config.instances[index]));
        }
        return geometry;
    }

    return {};
}

} // namespace vksample
