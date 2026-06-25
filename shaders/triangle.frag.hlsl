[[vk::binding(0, 0)]]
Texture2D<float4> sceneTexture;

[[vk::binding(1, 0)]]
SamplerState sceneSampler;

#include "RuntimeMaterialConfig.hlsl"

struct LightingUniform {
    float4 direction;
    float4 params;
    float4 materialColor;
    float4 materialParams;
};

[[vk::binding(3, 0)]]
ConstantBuffer<LightingUniform> lighting;

struct VSOut {
    float4 position : SV_Position;
    float3 color : COLOR0;
    float3 normal : NORMAL0;
    float2 uv : TEXCOORD0;
    float materialId : TEXCOORD1;
};

float4 main(VSOut input) : SV_Target {
    float materialId = floor(input.materialId + 0.5);
    float3 texel = sceneTexture.Sample(sceneSampler, runtimeAtlasUvForMaterial(materialId, input.uv)).rgb;
    float3 tintedColor = input.color * lighting.materialColor.rgb * runtimeMaterialPresetTint(materialId);
    float textureMix = saturate(lighting.materialColor.a);
    float3 baseColor = lerp(tintedColor, tintedColor * texel, textureMix);
    float emissive = max(lighting.materialParams.x + runtimeMaterialPresetEmissive(materialId), 0.0);
    float mode = lighting.params.z;
    if (mode > kRenderModeUvThreshold) {
        return float4(input.uv, 0.0, 1.0);
    }
    float3 normal = normalize(input.normal);
    if (mode > kRenderModeNormalThreshold) {
        return float4(normal * 0.5 + 0.5, 1.0);
    }
    if (mode > kRenderModeAlbedoThreshold) {
        return float4(baseColor + tintedColor * emissive, 1.0);
    }
    float3 lightDirection = normalize(lighting.direction.xyz);
    float diffuse = max(dot(normal, lightDirection), 0.0);
    float lightAmount = lighting.params.x + diffuse * lighting.params.y;
    return float4(baseColor * lightAmount + tintedColor * emissive, 1.0);
}
