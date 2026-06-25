cmake_minimum_required(VERSION 3.25)

project(VulkanSample LANGUAGES CXX)

find_package(Python3 COMPONENTS Interpreter REQUIRED)

include(FetchContent)
FetchContent_Declare(
    VulkanHeaders
    GIT_REPOSITORY https://github.com/KhronosGroup/Vulkan-Headers.git
    GIT_TAG v1.4.341
)
FetchContent_Declare(
    VulkanMemoryAllocator
    GIT_REPOSITORY https://github.com/GPUOpen-LibrariesAndSDKs/VulkanMemoryAllocator.git
    GIT_TAG v3.1.0
)
FetchContent_MakeAvailable(VulkanHeaders)
FetchContent_MakeAvailable(VulkanMemoryAllocator)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")

set(_DXC_HINTS
    "$ENV{VULKAN_SDK}/Bin"
    "$ENV{VULKAN_SDK}/Bin32"
    "$ENV{APPDATA}/clairvoyance/Vulkan Sample/references/Cauldron/libs/DXC/bin/x64"
    "${CMAKE_SOURCE_DIR}/third_party/tools/dxc/bin/x64"
)
find_program(DXC_SPIRV_EXECUTABLE
    NAMES dxc dxc.exe
    HINTS ${_DXC_HINTS}
    NO_DEFAULT_PATH
)
if(DXC_SPIRV_EXECUTABLE)
    set(DXC_EXECUTABLE "${DXC_SPIRV_EXECUTABLE}" CACHE FILEPATH "SPIR-V-capable DXC executable" FORCE)
endif()
if(NOT DXC_EXECUTABLE)
    find_program(DXC_EXECUTABLE NAMES dxc dxc.exe)
endif()
if(NOT DXC_EXECUTABLE)
    message(FATAL_ERROR "A SPIR-V-capable dxc.exe is required to compile shaders.")
endif()

set(SHADER_OUTPUT_DIR "${CMAKE_BINARY_DIR}/shaders")
file(MAKE_DIRECTORY "${SHADER_OUTPUT_DIR}")
configure_file(
    "${CMAKE_SOURCE_DIR}/include/vksample/BuildConfig.hpp.in"
    "${CMAKE_BINARY_DIR}/generated/include/vksample/BuildConfig.hpp"
    @ONLY
)
add_custom_command(
    OUTPUT
        "${CMAKE_BINARY_DIR}/generated/include/vksample/RuntimeConfig.hpp"
        "${CMAKE_BINARY_DIR}/generated/shaders/RuntimeMaterialConfig.hlsl"
    COMMAND "${Python3_EXECUTABLE}" "${CMAKE_SOURCE_DIR}/tools/generate_runtime_config.py"
            --input "${CMAKE_SOURCE_DIR}/data/runtime-tuning.json"
            --output "${CMAKE_BINARY_DIR}/generated/include/vksample/RuntimeConfig.hpp"
            --hlsl-output "${CMAKE_BINARY_DIR}/generated/shaders/RuntimeMaterialConfig.hlsl"
    DEPENDS "${CMAKE_SOURCE_DIR}/tools/generate_runtime_config.py" "${CMAKE_SOURCE_DIR}/data/runtime-tuning.json"
    VERBATIM
)
add_custom_target(
    runtime_config
    DEPENDS
        "${CMAKE_BINARY_DIR}/generated/include/vksample/RuntimeConfig.hpp"
        "${CMAKE_BINARY_DIR}/generated/shaders/RuntimeMaterialConfig.hlsl"
)
file(WRITE "${CMAKE_BINARY_DIR}/dxc_spirv_probe.hlsl" "float4 main() : SV_Position { return float4(0, 0, 0, 1); }\n")
execute_process(
    COMMAND "${DXC_EXECUTABLE}" -nologo -spirv -T vs_6_0 -E main
            -Fo "${CMAKE_BINARY_DIR}/dxc_spirv_probe.spv"
            "${CMAKE_BINARY_DIR}/dxc_spirv_probe.hlsl"
    RESULT_VARIABLE DXC_SPIRV_RESULT
    OUTPUT_VARIABLE DXC_SPIRV_STDOUT
    ERROR_VARIABLE DXC_SPIRV_STDERR
)
if(NOT DXC_SPIRV_RESULT EQUAL 0)
    message(FATAL_ERROR
        "dxc.exe was found but does not support SPIR-V code generation:\n"
        "  ${DXC_EXECUTABLE}\n"
        "${DXC_SPIRV_STDOUT}${DXC_SPIRV_STDERR}"
    )
endif()
message(STATUS "Using DXC for HLSL to SPIR-V: ${DXC_EXECUTABLE}")

add_custom_command(
    OUTPUT "${SHADER_OUTPUT_DIR}/triangle.vert.spv"
    COMMAND "${DXC_EXECUTABLE}" -nologo -spirv -T vs_6_0 -E main
            -I "${CMAKE_BINARY_DIR}/generated/shaders"
            -Fo "${SHADER_OUTPUT_DIR}/triangle.vert.spv"
            "${CMAKE_SOURCE_DIR}/shaders/triangle.vert.hlsl"
    DEPENDS "${CMAKE_SOURCE_DIR}/shaders/triangle.vert.hlsl" "${CMAKE_BINARY_DIR}/generated/shaders/RuntimeMaterialConfig.hlsl"
    VERBATIM
)
add_custom_command(
    OUTPUT "${SHADER_OUTPUT_DIR}/triangle.frag.spv"
    COMMAND "${DXC_EXECUTABLE}" -nologo -spirv -T ps_6_0 -E main
            -I "${CMAKE_BINARY_DIR}/generated/shaders"
            -Fo "${SHADER_OUTPUT_DIR}/triangle.frag.spv"
            "${CMAKE_SOURCE_DIR}/shaders/triangle.frag.hlsl"
    DEPENDS "${CMAKE_SOURCE_DIR}/shaders/triangle.frag.hlsl" "${CMAKE_BINARY_DIR}/generated/shaders/RuntimeMaterialConfig.hlsl"
    VERBATIM
)
add_custom_target(shaders DEPENDS "${SHADER_OUTPUT_DIR}/triangle.vert.spv" "${SHADER_OUTPUT_DIR}/triangle.frag.spv")

add_executable(vulkan_sample
    src/main.cpp
    src/App.cpp
    src/Log.cpp
    src/VulkanProbe.cpp
    src/TriangleImage.cpp
    src/Window.cpp
    src/SceneGeometry.cpp
    src/VulkanRendererUtils.cpp
    src/GpuTriangle.cpp
)
add_dependencies(vulkan_sample shaders runtime_config)

target_include_directories(vulkan_sample PRIVATE include "${CMAKE_BINARY_DIR}/generated/include" "${vulkanmemoryallocator_SOURCE_DIR}/include")
target_link_libraries(vulkan_sample PRIVATE Vulkan::Headers user32 gdi32)

if(MSVC)
    target_compile_options(vulkan_sample PRIVATE /W4 /permissive-)
else()
    target_compile_options(vulkan_sample PRIVATE -Wall -Wextra -Wpedantic)
endif()

enable_testing()
add_subdirectory(tests)
