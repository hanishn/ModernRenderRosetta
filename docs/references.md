# References And Dependency Policy

This workspace may use external renderer repositories as references, but reference code should not be copied wholesale into the sample.

## Dependency Policy

- CMake and Visual Studio 2022 are the primary build tools.
- The first runnable avoids compile-time Vulkan SDK dependencies by dynamically probing `vulkan-1.dll`.
- Future Vulkan renderer work should add official Vulkan headers, GLFW, VMA, and shader tooling through explicit CMake configuration or documented local installation requirements.

## Reference Repositories

- Khronos Vulkan Samples: architecture and dynamic rendering reference.
- VulkanMemoryAllocator: allocator integration reference for future resource work.
- Sascha Willems Vulkan examples: triangle/screenshot reference patterns.
- Cauldron: larger renderer architecture reference.
