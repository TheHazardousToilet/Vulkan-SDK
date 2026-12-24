
#version 450

layout(push_constant) uniform PushConstants {
    vec4 color;
    vec2 positions[4];
} pushData;

void main() {
    gl_Position = vec4(pushData.positions[gl_VertexIndex], 0.0, 1.0);
}
