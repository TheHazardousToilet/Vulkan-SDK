import glfw

def main():
    # Start GLFW.
    if not glfw.init():
        raise RuntimeError("Failed to initialize GLFW")

    # We are creating a Vulkan window, not an OpenGL context.
    glfw.window_hint(glfw.CLIENT_API, glfw.NO_API)

    # Create the window.
    window = glfw.create_window(
        1280,
        720,
        "Vulkan from Scratch",
        None,
        None
    )

    if not window:
        glfw.terminate()
        raise RuntimeError("Failed to create window")

    print("Window created!")

    # Keep the window alve and responsive.
    while not glfw.window_should_close(window):
        glfw.poll_events()

    # Clean ujup when the window closes.
    glfw.destroy_window(window)
    glfw.terminate()

    print("Window destroyed!")

if __name__ == "__main__":
    main()
