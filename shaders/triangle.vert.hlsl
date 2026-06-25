struct CameraUniform {
    float4 row0;
    float4 row1;
    float4 row2;
    float4 row3;
};

[[vk::binding(2, 0)]]
ConstantBuffer<CameraUniform> camera;

struct VSIn {
    float3 position : POSITION0;
    float3 normal : NORMAL0;
    float3 color : COLOR0;
    float2 uv : TEXCOORD0;
    float4 row0 : TEXCOORD1;
    float4 row1 : TEXCOORD2;
    float4 row2 : TEXCOORD3;
    float4 row3 : TEXCOORD4;
    float materialId : TEXCOORD5;
};

struct VSOut {
    float4 position : SV_Position;
    float3 color : COLOR0;
    float3 normal : NORMAL0;
    float2 uv : TEXCOORD0;
    float materialId : TEXCOORD1;
};

VSOut main(VSIn input) {
    float4 localPosition = float4(input.position, 1.0);
    float4 worldPosition = float4(
        dot(input.row0, localPosition),
        dot(input.row1, localPosition),
        dot(input.row2, localPosition),
        dot(input.row3, localPosition)
    );

    VSOut output;
    output.position = float4(
        dot(camera.row0, worldPosition),
        dot(camera.row1, worldPosition),
        dot(camera.row2, worldPosition),
        dot(camera.row3, worldPosition)
    );
    output.color = input.color;
    output.normal = normalize(float3(
        dot(input.row0.xyz, input.normal),
        dot(input.row1.xyz, input.normal),
        dot(input.row2.xyz, input.normal)
    ));
    output.uv = input.uv;
    output.materialId = input.materialId;
    return output;
}
