import vulkan

def main():
    print("Starting Vulkan...")

    app_info = vulkan.VkApplicationInfo(
        sType=vulkan.VK_STRUCTURE_TYPE_APPLICATION_INFO,
        pApplicationName="Vulkan From Scratch",
        applicationVersion=vulkan.VK_MAKE_VERSION(1, 0, 0),
        pEngineName="No Engine",
        engineVersion=vulkan.VK_MAKE_VERSION(1, 0, 0),
        apiVersion=vulkan.VK_API_VERSION_1_0
    )
    print("Application information created.")

    create_info = vulkan.VkInstanceCreateInfo(
        sType=vulkan.VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
        pApplicationInfo=app_info
    )
    print("Instance creation information created.")

    instance = vulkan.vkCreateInstance(create_info, None)
    print("Vulkan instance created!")

    devices = vulkan.vkEnumeratePhysicalDevices(instance)
    print(f"Number of GPUs: {len(devices)}")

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
        pQueueCreateInfos=[queue_create_info]
    )

    logical_device = vulkan.vkCreateDevice(
        selected_device,
        device_create_info,
        None
    )

    print("Logical device create.")

    graphics_queue = vulkan.vkGetDeviceQueue(
        logical_device,
        graphics_queue_family,
        0
    )

    print("Graphics queue retrieved.")

    vulkan.vkDestroyDevice(logical_device, None)    
    vulkan.vkDestroyInstance(instance, None)
    print("Bye Bye!")

if __name__ == "__main__":
    main()