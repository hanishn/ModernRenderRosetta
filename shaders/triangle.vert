#version 450
layout(location = 0) out vec3 outColor;

vec2 positions[3] = vec2[](
    vec2(0.0, -0.62),
    vec2(0.62, 0.52),
    vec2(-0.62, 0.52)
);

vec3 colors[3] = vec3[](
    vec3(0.1, 0.9, 0.7),
    vec3(0.95, 0.78, 0.22),
    vec3(0.35, 0.55, 1.0)
);

void main() {
    gl_Position = vec4(positions[gl_VertexIndex], 0.0, 1.0);
    outColor = colors[gl_VertexIndex];
}
