import glfw, vulkan
import animations.color_change as acc

print(r'''Run \"glslc .\shaders\triangle.vert -o .\shaders\triangle.vert.spv\" if you want to recompile the vertex shader
Run \"glslc .\shaders\triangle.frag -o .\shaders\triangle.frag.spv\" if you want to recompile the fragment shader.''')

print([
    name for name in dir(vulkan)
    if "SurfaceKHR" in name
])

def main():

    key_press = None
    move_keys = ['w','a','s','d']
    triangle_color = [1.0, 1.0, 1.0, 1.0]
    cooldown_done_A = True
    cooldown_done_B = True
    positions = [
        (-0.5, -0.5),
        (0.5, -0.5),
        (-0.5, 0.5),
        (0.5, 0.5)
    ]

    class key_handler():
        def __init__(self):
            self.key = None
            self.current_time = 0
            self.key_dict = {90 : [3, 0, acc.color, False],
                             88 : [3, 0, acc.tp_1, False],
                             67 : [3, 0, acc.tp_2, False]}

        def key_action(self, window, key, scancode, action, mods):
            if key in self.key_dict and action == glfw.PRESS:
                self.key = key
                self.key_dict[self.key][1] = glfw.get_time()
                self.key_dict[self.key][3] = not(self.key_dict[self.key][3])

        def key_cooldown(key, begin_time, current_time, cooldown_time):
            if (current_time - begin_time) >= cooldown_time:
                return True
            return False
        
    def record_command_buffer(index, command_buffer, color, positions):

        # Begin recording
        vulkan.vkBeginCommandBuffer(
            command_buffer,
            command_buffer_begin_info
        )

        # Use the framebuffer matching this command buffer
        render_pass_begin_info = vulkan.VkRenderPassBeginInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,
            renderPass=render_pass,
            framebuffer=framebuffers[index],
            renderArea=vulkan.VkRect2D(
                offset=vulkan.VkOffset2D(x=0, y=0),
                extent=extent
            ),
            clearValueCount=1,
            pClearValues=[
                vulkan.VkClearValue(
                    color=vulkan.VkClearColorValue(
                        float32=[0.0, 0.0, 0.0, 1.0]
                    )
                )
            ]
        )

        # Begin the render pass
        vulkan.vkCmdBeginRenderPass(
            command_buffer,
            render_pass_begin_info,
            vulkan.VK_SUBPASS_CONTENTS_INLINE
        )

        # Set the viewport and scissor because they are dynamic
        vulkan.vkCmdSetViewport(command_buffer, 0, 1, [viewport])
        vulkan.vkCmdSetScissor(command_buffer, 0, 1, [scissor])

        vulkan.vkCmdBindPipeline(
            command_buffer,
            vulkan.VK_PIPELINE_BIND_POINT_GRAPHICS,
            graphics_pipeline
        )

        push_data = vulkan.ffi.new(
            "float[12]",
            [
                *color,
                *positions[0],
                *positions[1],
                *positions[2],
                *positions[3],
            ]
        )

        # Select our graphics pipeline
        vulkan.vkCmdPushConstants(
            command_buffer,
            pipeline_layout,
            vulkan.VK_SHADER_STAGE_FRAGMENT_BIT |
            vulkan.VK_SHADER_STAGE_VERTEX_BIT,
            0,
            48,
            vulkan.ffi.cast(
                "void *",
                push_data
            )
        )

        vulkan.vkCmdDraw(command_buffer, 4, 1, 0, 0)

        # Finish the render pass
        vulkan.vkCmdEndRenderPass(command_buffer)

        # Finish recording
        vulkan.vkEndCommandBuffer(command_buffer)

    def draw_frame():
        
        # Wait until the GPU has finished the previous frame.
        vulkan.vkWaitForFences(
            logical_device,
            1,
            [in_flight_fence],
            vulkan.VK_TRUE,
            0xFFFFFFFFFFFFFFFF
        )

        # Reset the fence so it can track this frame.
        vulkan.vkResetFences(
            logical_device,
            1,
            [in_flight_fence]
        )

        # Get an available swapchain image.
        image_index = acquire_next_image(
            logical_device,
            swapchain,
            0xFFFFFFFFFFFFFFFF,
            image_available_semaphore,
            vulkan.VK_NULL_HANDLE
        )

        # Reset the command buffer so it can be recorded again
        vulkan.vkResetCommandBuffer(
            command_buffers[image_index],
            0
        )

        # Record this frame's commands using the latest colour
        record_command_buffer(
            image_index,
            command_buffers[image_index],
            triangle_color,
            positions
        )

        # Tell the GPU which recorded commands to execute.
        submit_info = vulkan.VkSubmitInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_SUBMIT_INFO,
            waitSemaphoreCount=1,
            pWaitSemaphores=[image_available_semaphore],
            pWaitDstStageMask=[
                vulkan.VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT
            ],
            commandBufferCount=1,
            pCommandBuffers=[command_buffers[image_index]],
            signalSemaphoreCount=1,
            pSignalSemaphores=[render_finished_semaphore]
        )

        vulkan.vkQueueSubmit(
            graphics_queue,
            1,
            [submit_info],
            in_flight_fence
        )

        # Present the completed image.
        present_info = vulkan.VkPresentInfoKHR(
            sType=vulkan.VK_STRUCTURE_TYPE_PRESENT_INFO_KHR,
            waitSemaphoreCount=1,
            pWaitSemaphores=[render_finished_semaphore],
            swapchainCount=1,
            pSwapchains=[swapchain],
            pImageIndices=[image_index],
            pResults=None
        )

        queue_present(graphics_queue, present_info)
    
    # Initialize GLFW.
    if not glfw.init():
        raise RuntimeError("Failed to initialize GLFW")

    # We want Vulkan, not an OpenGL context.
    glfw.window_hint(glfw.CLIENT_API, glfw.NO_API)

    window = glfw.create_window(
        1280,
        720,
        "Vulkan From Scratch",
        None,
        None
    )

    if not window:
        glfw.terminate()
        raise RuntimeError("Failed to create window")

    instance = None
    surface = None

    try:
        # Ask GLFW which Vulkan instance extensions it needs.
        extensions = glfw.get_required_instance_extensions()

        if not extensions:
            raise RuntimeError(
                "GLFW could not provide Vulkan instance extensions"
            )

        print("Required extensions:", extensions)

        # Describe our application.
        app_info = vulkan.VkApplicationInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_APPLICATION_INFO,
            pApplicationName="Vulkan From Scratch",
            applicationVersion=vulkan.VK_MAKE_VERSION(1, 0, 0),
            pEngineName="No Engine",
            engineVersion=vulkan.VK_MAKE_VERSION(1, 0, 0),
            apiVersion=vulkan.VK_API_VERSION_1_0
        )

        # Request the extensions GLFW needs.
        create_info = vulkan.VkInstanceCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
            pApplicationInfo=app_info,
            enabledExtensionCount=len(extensions),
            ppEnabledExtensionNames=extensions
        )

        instance = vulkan.vkCreateInstance(create_info, None)
        print("Vulkan instance created!")

        # Create the Vulkan surface for our GLFW window.
        surface_out = vulkan.ffi.new("VkSurfaceKHR*")

        result = glfw.create_window_surface(
            instance,
            window,
            None,
            surface_out
        )

        if result != vulkan.VK_SUCCESS:
            raise RuntimeError(
                f"Failed to create Vulkan surface: {result}"
            )

        surface = surface_out[0]

        print("Vulkan surface created!")

        devices = vulkan.vkEnumeratePhysicalDevices(instance)
        print(f"Number of GPUs: {len(devices)}")

        selected_device = None
        fallback_device = None

        for device in devices:
            properties = vulkan.vkGetPhysicalDeviceProperties(device)

            print("GPU:", properties.deviceName)
            print("Type:", properties.deviceType)

            if properties.deviceType == vulkan.VK_PHYSICAL_DEVICE_TYPE_DISCRETE_GPU:
                selected_device = device
                break

            elif properties.deviceType == vulkan.VK_PHYSICAL_DEVICE_TYPE_INTEGRATED_GPU:
                fallback_device = device

            if selected_device is None:
                selected_device = fallback_device

            if selected_device is None:
                raise RuntimeError("No suitable GPU found")

        properties = vulkan.vkGetPhysicalDeviceProperties(selected_device)
        print(f"Selected GPU: {properties.deviceName}")

        queue_families = vulkan.vkGetPhysicalDeviceQueueFamilyProperties(
            selected_device
        )

        print(f"Number of queue families: {len(queue_families)}")

        graphics_queue_family = None

        for index, family in enumerate(queue_families):
            print(f"\nQueue family: {index}")
            print(f"Queue count: {family.queueCount}")
            print(f"Flags: {family.queueFlags}")

            if family.queueFlags & vulkan.VK_QUEUE_GRAPHICS_BIT:
                graphics_queue_family = index
                print("  - Graphics")
                supports_present = glfw.get_physical_device_presentation_support(
                    instance,
                    selected_device,
                    graphics_queue_family
                )

                print("    - Graphics queue supports presentation:", bool(supports_present))

                surface_support = vulkan.vkGetInstanceProcAddr(
                    instance,
                    "vkGetPhysicalDeviceSurfaceSupportKHR"
                )

                supports_surface = surface_support(
                    selected_device,
                    graphics_queue_family,
                    surface
                )

                print(f"    - Selected GPU supports the window: {bool(supports_surface)}")

            if family.queueFlags & vulkan.VK_QUEUE_COMPUTE_BIT:
                print("  - Compute")

            if family.queueFlags & vulkan.VK_QUEUE_TRANSFER_BIT:
                print("  - Transfer")

        if graphics_queue_family is None:
            raise RuntimeError("No graphics queue family found.")

        print(f"\nGraphics queue family: {graphics_queue_family}")

        queue_priority = [1.0]

        queue_create_info = vulkan.VkDeviceQueueCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
            queueFamilyIndex=graphics_queue_family,
            queueCount=1,
            pQueuePriorities=queue_priority
        )

        device_create_info = vulkan.VkDeviceCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
            queueCreateInfoCount=1,
            pQueueCreateInfos=[queue_create_info],
            enabledExtensionCount=1,
            ppEnabledExtensionNames=["VK_KHR_swapchain"]
        )

        logical_device = vulkan.vkCreateDevice(
            selected_device,
            device_create_info,
            None
        )
        print("\nLogical device created with swapchain support!")

        create_swapchain = vulkan.vkGetDeviceProcAddr(
            logical_device,
            "vkCreateSwapchainKHR"
        )

        print("Swapchain creation function loaded!")

        image_usage = vulkan.VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT

        print("Image usage configured for color rendering.")

        graphics_queue = vulkan.vkGetDeviceQueue(
            logical_device,
            graphics_queue_family,
            0
        )
        print("Graphics queue retrieved!")

        get_surface_capabilities = vulkan.vkGetInstanceProcAddr(
            instance,
            "vkGetPhysicalDeviceSurfaceCapabilitiesKHR"
        )

        get_surface_formats = vulkan.vkGetInstanceProcAddr(
            instance,
            "vkGetPhysicalDeviceSurfaceFormatsKHR"
        )

        get_surface_modes = vulkan.vkGetInstanceProcAddr(
            instance,
            "vkGetPhysicalDeviceSurfacePresentModesKHR"
        )

        print("Surface-query functions loaded!")

        surface_capabilities = get_surface_capabilities(
            selected_device,
            surface
        )

        print('''\n--- Surface Capabilities ---
Minimum image count: {surface_capabilities.minImageCount}
Maximum image count: {surface_capabilities.maxImageCount}
Current width: {surface_capabilities.currentExtent.width}
Current height: {surface_capabilities.currentExtent.height}
Minimum image width: {surface_capabilities.minImageExtent.width}
Minimum image height: {surface_capabilities.minImageExtent.height}
Maximum image width: {surface_capabilities.maxImageExtent.width}
Maximum image height: {surface_capabilities.maxImageExtent.height}''')

        surface_formats = get_surface_formats(
            selected_device,
            surface
        )

        print(f'''\n--- Supported Surface Formats ---
Number of formats: {len(surface_formats)}''')

        for surface_format in surface_formats:
            print(f'''Format: {surface_format.format}
| Colour space: {surface_format.colorSpace}''')

        present_modes = get_surface_modes(
            selected_device,
            surface
        )

        print(f'''\n--- Supported Present Modes ---
Number of modes: {len(present_modes)}''')

        for mode in present_modes:
            print(f"Present mode: {mode}")

        preferred_format = next(
            (
                fmt for fmt in surface_formats
                if fmt.format == vulkan.VK_FORMAT_B8G8R8A8_SRGB
                and fmt.colorSpace == vulkan.VK_COLOR_SPACE_SRGB_NONLINEAR_KHR
            ),
            surface_formats[0]
        )
        
        present_mode = vulkan.VK_PRESENT_MODE_FIFO_KHR

        image_count = surface_capabilities.minImageCount + 1

        if surface_capabilities.maxImageCount > 0:
            image_count = min(
                image_count,
                surface_capabilities.maxImageCount
            )

        extent = surface_capabilities.currentExtent

        print(f'''\n--- Selected Swapchain Settings ---
Format: {preferred_format.format}
Colour space: {preferred_format.colorSpace}
Present mode: {present_mode}
Image count: {image_count}
Extent: {extent.width} x {extent.height}''')

        swapchain_create_info = vulkan.VkSwapchainCreateInfoKHR(
            sType=vulkan.VK_STRUCTURE_TYPE_SWAPCHAIN_CREATE_INFO_KHR,
            surface=surface,
            minImageCount=image_count,
            imageFormat=preferred_format.format,
            imageColorSpace=preferred_format.colorSpace,
            imageExtent=extent,
            imageArrayLayers=1,
            imageUsage=image_usage,
            imageSharingMode=vulkan.VK_SHARING_MODE_EXCLUSIVE,
            queueFamilyIndexCount=0,
            pQueueFamilyIndices=None,
            preTransform=surface_capabilities.currentTransform,
            compositeAlpha=vulkan.VK_COMPOSITE_ALPHA_OPAQUE_BIT_KHR,
            presentMode=present_mode,
            clipped=True,
            oldSwapchain=None
        )

        print("Swapchain creation information configured!")

        swapchain = create_swapchain(
            logical_device,
            swapchain_create_info,
            None
        )

        print("Swapchain created successfully!")

        get_swapchain_images = vulkan.vkGetInstanceProcAddr(
            instance,
            "vkGetSwapchainImagesKHR"
        )

        swapchain_images = get_swapchain_images(
            logical_device,
            swapchain
        )

        print(f'''\n--- Swapchain Images ---
Number of Images: {len(swapchain_images)}''')

        for index, image in enumerate(swapchain_images):
            print(f"Image {index} retrieved: {image}")

        swapchain_image_views = []

        print("Image-view list created.")
        
        # Describe how Vulkan should interpret a swapchain image
        image_view_create_info = vulkan.VkImageViewCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,
            image=swapchain_images[0],
            viewType=vulkan.VK_IMAGE_VIEW_TYPE_2D,
            format=preferred_format.format,
            components=vulkan.VkComponentMapping(
                r=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY,
                g=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY,
                b=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY,
                a=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY
            ),
            subresourceRange=vulkan.VkImageSubresourceRange(
                aspectMask=vulkan.VK_IMAGE_ASPECT_COLOR_BIT,
                baseMipLevel=0,
                levelCount=1,
                baseArrayLayer=0,
                layerCount=1
            )
        )

        print("Image-view creation information configured.")

        # Create an image view for every swapchain image
        swapchain_image_views = []

        for index, image in enumerate(swapchain_images):
            image_view_create_info = vulkan.VkImageViewCreateInfo(
                sType=vulkan.VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO,
                image=image,
                viewType=vulkan.VK_IMAGE_VIEW_TYPE_2D,
                format=preferred_format.format,
                components=vulkan.VkComponentMapping(
                    r=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY,
                    g=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY,
                    b=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY,
                    a=vulkan.VK_COMPONENT_SWIZZLE_IDENTITY
                ),
                subresourceRange=vulkan.VkImageSubresourceRange(
                    aspectMask=vulkan.VK_IMAGE_ASPECT_COLOR_BIT,
                    baseMipLevel=0,
                    levelCount=1,
                    baseArrayLayer=0,
                    layerCount=1
                )
            )

            image_view = vulkan.vkCreateImageView(
                logical_device,
                image_view_create_info,
                None
            )

            swapchain_image_views.append(image_view)
            print(f"Created image view {index}")

        print("Total image views:", len(swapchain_image_views))

        color_attachment = vulkan.VkAttachmentDescription(
            format=preferred_format.format,
            samples=vulkan.VK_SAMPLE_COUNT_1_BIT,
            loadOp=vulkan.VK_ATTACHMENT_LOAD_OP_CLEAR,
            storeOp=vulkan.VK_ATTACHMENT_STORE_OP_STORE,
            stencilLoadOp=vulkan.VK_ATTACHMENT_LOAD_OP_DONT_CARE,
            stencilStoreOp=vulkan.VK_ATTACHMENT_STORE_OP_DONT_CARE,
            initialLayout=vulkan.VK_IMAGE_LAYOUT_UNDEFINED,
            finalLayout=vulkan.VK_IMAGE_LAYOUT_PRESENT_SRC_KHR
        )

        print("Colour attachment configured!")

        color_attachment_ref = vulkan.VkAttachmentReference(
            attachment=0,
            layout=vulkan.VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL
        )

        print("Colour attachment reference configured!")

        subpass = vulkan.VkSubpassDescription(
            pipelineBindPoint=vulkan.VK_PIPELINE_BIND_POINT_GRAPHICS,
            colorAttachmentCount=1,
            pColorAttachments=[color_attachment_ref]
        )

        print("Graphics subpass configured!")

        render_pass_create_info = vulkan.VkRenderPassCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO,
            attachmentCount=1,
            pAttachments=[color_attachment],
            subpassCount=1,
            pSubpasses=[subpass],
            dependencyCount=0,
            pDependencies=None
        )

        print("Render pass configuration created!")

        render_pass = vulkan.vkCreateRenderPass(
            logical_device,
            render_pass_create_info,
            None
        )

        print("Render pass created successfully!")

        framebuffers = []

        print("Framebuffer list created!")

        # Create a framebuffer for each swapchain image view
        for image_view in swapchain_image_views:
            framebuffer_create_info = vulkan.VkFramebufferCreateInfo(
                sType=vulkan.VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO,
                renderPass=render_pass,
                attachmentCount=1,
                pAttachments=[image_view],
                width=extent.width,
                height=extent.height,
                layers=1
            )

            framebuffer = vulkan.vkCreateFramebuffer(
                logical_device,
                framebuffer_create_info,
                None
            )

            framebuffers.append(framebuffer)

        print(f"Created {len(framebuffers)} framebuffers!")

        with open("shaders/triangle.vert.spv", "rb") as shader_files:
            vertex_shader_code = shader_files.read()
        
        with open("shaders/triangle.frag.spv", "rb") as shader_files:
            fragment_shader_code = shader_files.read()

        print(f"Vertex shader loaded: {len(vertex_shader_code)} bytes")
        print(f"Fragment shader loaded: {len(fragment_shader_code)} bytes")

        vertex_shader_create_info = vulkan.VkShaderModuleCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
            codeSize=len(vertex_shader_code),
            pCode=vertex_shader_code
        )

        vertex_shader_module = vulkan.vkCreateShaderModule(
            logical_device,
            vertex_shader_create_info,
            None
        )

        print("Vertex shader module created!")

        fragment_shader_create_info = vulkan.VkShaderModuleCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO,
            codeSize=len(fragment_shader_code),
            pCode=fragment_shader_code
        )

        fragment_shader_module = vulkan.vkCreateShaderModule(
            logical_device,
            fragment_shader_create_info,
            None
        )

        print("Fragment shader module created!")

        vertex_shader_stage = vulkan.VkPipelineShaderStageCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,
            stage=vulkan.VK_SHADER_STAGE_VERTEX_BIT,
            module=vertex_shader_module,
            pName="main"
        )

        print("Vertex shader stage created!")

        fragment_shader_stage = vulkan.VkPipelineShaderStageCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO,
            stage=vulkan.VK_SHADER_STAGE_FRAGMENT_BIT,
            module=fragment_shader_module,
            pName="main"
        )

        print("Fragment shader stage created!")

        vertex_input_info = vulkan.VkPipelineVertexInputStateCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO,
            vertexBindingDescriptionCount=0,
            pVertexBindingDescriptions=0,
            vertexAttributeDescriptionCount=0,
            pVertexAttributeDescriptions=None
        )

        print("Vertex input configured!")

        input_assembly_info = vulkan.VkPipelineInputAssemblyStateCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO,
            topology=vulkan.VK_PRIMITIVE_TOPOLOGY_TRIANGLE_STRIP,
            primitiveRestartEnable=False
        )

        print("Input assembly configured!")

        viewport = vulkan.VkViewport(
            x=0.0,
            y=0.0,
            width=float(extent.width),
            height=float(extent.height),
            minDepth=0.0,
            maxDepth=1.0
        )

        print("Viewport configured!")

        scissor = vulkan.VkRect2D(
            offset=vulkan.VkOffset2D(x=0, y=0),
            extent=extent
        )

        print("Scissor rectangle configured!")

        rasterization_info = vulkan.VkPipelineRasterizationStateCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO,
            depthClampEnable=False,
            rasterizerDiscardEnable=False,
            polygonMode=vulkan.VK_POLYGON_MODE_FILL,
            cullMode=vulkan.VK_FRONT_FACE_COUNTER_CLOCKWISE,
            depthBiasEnable=False,
            lineWidth=1.0
        )

        print("Rasterization configured!")

        multisampling_info = vulkan.VkPipelineMultisampleStateCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO,
            rasterizationSamples=vulkan.VK_SAMPLE_COUNT_1_BIT,
            sampleShadingEnable=False
        )

        print("Multisampling configured!")

        color_blend_attachment = vulkan.VkPipelineColorBlendAttachmentState(
           colorWriteMask=(
            vulkan.VK_COLOR_COMPONENT_R_BIT
            | vulkan.VK_COLOR_COMPONENT_G_BIT
            | vulkan.VK_COLOR_COMPONENT_B_BIT
            | vulkan.VK_COLOR_COMPONENT_A_BIT
           ),
           blendEnable=False
        )

        print("Colour blend attachment configured!")

        color_blending_info = vulkan.VkPipelineColorBlendStateCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO,
            logicOpEnable=False,
            attachmentCount=1,
            pAttachments=[color_blend_attachment]
        )

        print("Colour blending configured!")

        dynamic_states = [
            vulkan.VK_DYNAMIC_STATE_VIEWPORT,
            vulkan.VK_DYNAMIC_STATE_SCISSOR
        ]

        dynamic_state_info = vulkan.VkPipelineDynamicStateCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_DYNAMIC_STATE_CREATE_INFO,
            dynamicStateCount=len(dynamic_states),
            pDynamicStates=dynamic_states
        )

        print("Dynamic viewport and scissor state configured!")

        push_constant_range = vulkan.VkPushConstantRange(
            stageFlags=vulkan.VK_SHADER_STAGE_FRAGMENT_BIT |
                vulkan.VK_SHADER_STAGE_VERTEX_BIT,
            offset=0,
            size=48
        )

        print("Push constant range created!")

        pipeline_layout_create_info = vulkan.VkPipelineLayoutCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO,
            setLayoutCount=0,
            pSetLayouts=None,
            pushConstantRangeCount=1,
            pPushConstantRanges=[push_constant_range]
        )

        print("Pipeline layout configuration created!")

        pipeline_layout = vulkan.vkCreatePipelineLayout(
            logical_device,
            pipeline_layout_create_info,
            None
        )

        print("Pipeline layout created successfully!")

        viewport_state_info = vulkan.VkPipelineViewportStateCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO,
            viewportCount=1,
            pViewports=None,
            scissorCount=1,
            pScissors=None
        )

        graphics_pipeline_info = vulkan.VkGraphicsPipelineCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO,

            stageCount=2,
            pStages=[
                vertex_shader_stage,
                fragment_shader_stage
                ],

            pVertexInputState=vertex_input_info,
            pInputAssemblyState=input_assembly_info,
            pViewportState=viewport_state_info,
            pRasterizationState=rasterization_info,
            pMultisampleState=multisampling_info,

            pDepthStencilState=None,
            pColorBlendState=color_blending_info,
            pDynamicState=dynamic_state_info,

            layout=pipeline_layout,
            renderPass=render_pass,
            subpass=0,

            basePipelineHandle=None,
            basePipelineIndex=1
        )

        print("Graphics pipeline configuration created!")

        graphics_pipelines = vulkan.vkCreateGraphicsPipelines(
            logical_device,
            vulkan.VK_NULL_HANDLE,
            1,
            [graphics_pipeline_info],
            None
        )

        graphics_pipeline = graphics_pipelines[0]

        print("Graphics pipeline created successfully!")

        command_pool_create_info = vulkan.VkCommandPoolCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
            flags=vulkan.VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT,
            queueFamilyIndex=graphics_queue_family
        )

        command_pool = vulkan.vkCreateCommandPool(
            logical_device,
            command_pool_create_info,
            None
        )

        print("Command pool created succesfully!")

        command_buffer_allocate_info = vulkan.VkCommandBufferAllocateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
            commandPool=command_pool,
            level=vulkan.VK_COMMAND_BUFFER_LEVEL_PRIMARY,
            commandBufferCount=len(framebuffers)
        )

        command_buffers = vulkan.vkAllocateCommandBuffers(
            logical_device,
            command_buffer_allocate_info
        )

        print(f"Allocated {len(command_buffers)} command buffers!")

        command_buffer_begin_info = vulkan.VkCommandBufferBeginInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO,
            flags=vulkan.VK_COMMAND_BUFFER_USAGE_SIMULTANEOUS_USE_BIT
        )

        print("Command buffer recording settings configured!")

        render_pass_begin_info = vulkan.VkRenderPassBeginInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO,
            renderPass=render_pass,
            framebuffer=framebuffers[0],
            renderArea=vulkan.VkRect2D(
                offset=vulkan.VkOffset2D(x=0, y=0),
                extent=extent
            ),
            clearValueCount=1,
            pClearValues=[
                vulkan.VkClearValue(
                    color=vulkan.VkClearColorValue(
                        float32=[0.0, 0.0, 0.0, 1.0]
                    )
                )
            ]
        )

        print("Render pass begin information configured!")

        for index, command_buffer in enumerate(command_buffers):
            record_command_buffer(index, command_buffer, triangle_color, positions)

        print("Recorded drawing commands into all command buffers!")

        semaphore_create_info = vulkan.VkSemaphoreCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_SEMAPHORE_CREATE_INFO
        )

        image_available_semaphore = vulkan.vkCreateSemaphore(
            logical_device,
            semaphore_create_info,
            None
        )

        render_finished_semaphore = vulkan.vkCreateSemaphore(
            logical_device,
            semaphore_create_info,
            None
        )

        print("Rendering semaphores created!")

        fence_create_info = vulkan.VkFenceCreateInfo(
            sType=vulkan.VK_STRUCTURE_TYPE_FENCE_CREATE_INFO,
            flags=vulkan.VK_FENCE_CREATE_SIGNALED_BIT
        )

        in_flight_fence = vulkan.vkCreateFence(
            logical_device,
            fence_create_info,
            None
        )

        print("Rendering fence created!")

        acquire_next_image = vulkan.vkGetDeviceProcAddr(
            logical_device,
            "vkAcquireNextImageKHR"
        )

        queue_present = vulkan.vkGetDeviceProcAddr(
            logical_device,
            "vkQueuePresentKHR"
        )

        print("Swapchan rendering functions loaded!")

        print("Start rendering loop...")

        key = key_handler()
        
        glfw.set_key_callback(window, key.key_action)

        while not glfw.window_should_close(window):
            glfw.poll_events()

            key.current_time = glfw.get_time()

            if key.key_dict[90][3]:
                key.key_dict[90][2](key.key_dict[90][1], key.current_time, triangle_color) 
            if key.key_dict[88][3]:
                key.key_dict[88][2](key.key_dict[88][1], key.current_time, positions)
            if key.key_dict[67][3]:
                key.key_dict[67][2](key.key_dict[67][1], key.current_time, positions)



            draw_frame()

        print("Window closed.")

        # Keep the window responsive.
        while not glfw.window_should_close(window):
            glfw.poll_events()

    finally:
        # Destroy objects in reverse dependency order.
        if surface is not None and instance is not None:
            destroy_surface = vulkan.vkGetInstanceProcAddr(
                instance,
                "vkDestroySurfaceKHR"
            )

            destroy_surface(instance, surface, None)

        if instance is not None:
            vulkan.vkDestroyInstance(instance, None)

        glfw.destroy_window(window)
        glfw.terminate()

        print("\nCleaned up Vulkan and GLFW.")

if __name__ == "__main__":
    main()
