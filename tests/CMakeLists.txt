find_package(Python3 COMPONENTS Interpreter REQUIRED)

add_executable(
    vksample_types_contract
    types_contract.cpp
    gpu_resource_contract.cpp
    render_graph_contract.cpp
    ${CMAKE_SOURCE_DIR}/src/Log.cpp
    ${CMAKE_SOURCE_DIR}/src/VulkanRendererUtils.cpp
)
target_include_directories(
    vksample_types_contract
    PRIVATE ${CMAKE_SOURCE_DIR}/include "${CMAKE_BINARY_DIR}/generated/include" "${vulkanmemoryallocator_SOURCE_DIR}/include"
)
add_dependencies(vksample_types_contract runtime_config)
target_link_libraries(vksample_types_contract PRIVATE Vulkan::Headers)
target_compile_features(vksample_types_contract PRIVATE cxx_std_20)
if(MSVC)
    target_compile_options(vksample_types_contract PRIVATE /W4 /permissive-)
else()
    target_compile_options(vksample_types_contract PRIVATE -Wall -Wextra -Wpedantic)
endif()

add_test(NAME vksample_types_contract COMMAND vksample_types_contract)

function(expect_compile_failure name source_file)
    if(MSVC)
        set(_include_flag "/I${CMAKE_SOURCE_DIR}/include")
    else()
        set(_include_flag "-I${CMAKE_SOURCE_DIR}/include")
    endif()

    try_compile(
        _compiled
        "${CMAKE_BINARY_DIR}/compile-fail/${name}"
        "${source_file}"
        CMAKE_FLAGS
            "-DCMAKE_CXX_STANDARD=20"
            "-DCMAKE_CXX_STANDARD_REQUIRED=ON"
            "-DCMAKE_CXX_EXTENSIONS=OFF"
        COMPILE_DEFINITIONS "${_include_flag}"
        OUTPUT_VARIABLE _output
    )

    if(_compiled)
        message(FATAL_ERROR "Expected ${name} to fail compilation, but it compiled successfully.")
    else()
        message(STATUS "Verified compile-fail contract: ${name}")
    endif()
endfunction()

expect_compile_failure(
    strongtype_to_underlying
    "${CMAKE_CURRENT_SOURCE_DIR}/compile_fail/strongtype_to_underlying.cpp"
)
expect_compile_failure(
    strongtype_cross_assignment
    "${CMAKE_CURRENT_SOURCE_DIR}/compile_fail/strongtype_cross_assignment.cpp"
)
expect_compile_failure(
    strongtype_increment_bytesize
    "${CMAKE_CURRENT_SOURCE_DIR}/compile_fail/strongtype_increment_bytesize.cpp"
)

add_test(
    NAME verify_headless_triangle
    COMMAND
        ${Python3_EXECUTABLE}
        ${CMAKE_SOURCE_DIR}/tools/verify_render.py
        --exe $<TARGET_FILE:vulkan_sample>
        --out ${CMAKE_BINARY_DIR}/verify-headless-triangle
        --scene triangle
        --frames 3
        --width 640
        --height 480
        --headless-gpu
        --require-screenshot
)

add_test(
    NAME verify_headless_quad
    COMMAND
        ${Python3_EXECUTABLE}
        ${CMAKE_SOURCE_DIR}/tools/verify_render.py
        --exe $<TARGET_FILE:vulkan_sample>
        --out ${CMAKE_BINARY_DIR}/verify-headless-quad
        --scene quad
        --frames 5
        --width 800
        --height 600
        --headless-gpu
        --require-screenshot
        --require-frame-diff
)

add_test(
    NAME verify_headless_quad_from_build_cwd
    COMMAND
        ${Python3_EXECUTABLE}
        ${CMAKE_SOURCE_DIR}/tools/verify_render.py
        --exe $<TARGET_FILE:vulkan_sample>
        --out ${CMAKE_BINARY_DIR}/verify-headless-quad-build-cwd
        --scene quad
        --frames 5
        --width 960
        --height 640
        --headless-gpu
        --cwd ${CMAKE_BINARY_DIR}
        --require-screenshot
        --require-frame-diff
)
add_test(
    NAME verify_headless_textured_quad
    COMMAND
        ${Python3_EXECUTABLE}
        ${CMAKE_SOURCE_DIR}/tools/verify_render.py
        --exe $<TARGET_FILE:vulkan_sample>
        --out ${CMAKE_BINARY_DIR}/verify-headless-textured-quad
        --scene textured-quad
        --frames 5
        --width 960
        --height 640
        --headless-gpu
        --require-screenshot
        --require-frame-diff
)
add_test(
    NAME verify_headless_textured_cube
    COMMAND
        ${Python3_EXECUTABLE}
        ${CMAKE_SOURCE_DIR}/tools/verify_render.py
        --exe $<TARGET_FILE:vulkan_sample>
        --out ${CMAKE_BINARY_DIR}/verify-headless-textured-cube
        --scene textured-cube
        --frames 6
        --width 960
        --height 640
        --headless-gpu
        --require-screenshot
        --require-frame-diff
)
add_test(
    NAME verify_headless_textured_cubes
    COMMAND
        ${Python3_EXECUTABLE}
        ${CMAKE_SOURCE_DIR}/tools/verify_render.py
        --exe $<TARGET_FILE:vulkan_sample>
        --out ${CMAKE_BINARY_DIR}/verify-headless-textured-cubes
        --scene textured-cubes
        --frames 6
        --width 960
        --height 640
        --view isometric
        --camera-distance 3.10
        --camera-fov 38.00
        --animation-time 1.25
        --headless-gpu
        --require-screenshot
        --require-frame-diff
)
set_tests_properties(verify_headless_triangle PROPERTIES WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
set_tests_properties(verify_headless_quad PROPERTIES WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
set_tests_properties(verify_headless_quad_from_build_cwd PROPERTIES WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
set_tests_properties(verify_headless_textured_quad PROPERTIES WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
set_tests_properties(verify_headless_textured_cube PROPERTIES WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
set_tests_properties(verify_headless_textured_cubes PROPERTIES WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
