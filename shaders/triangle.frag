
#version 450

layout(push_constant) uniform PushConstants {
    vec4 color;
    vec2 positions[4];
} pushData;

layout(location = 0) out vec4 outColor;

void main() {
    outColor = pushData.color;
}
