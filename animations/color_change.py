call_color = False

def color(begin, time_func, color_list):
    # One complete rainbow cycle takes 6 seconds.
    elapsed = time_func - begin
    hue = (elapsed / 6.0) % 1.0

    # Convert the hue into RGB.
    h = hue * 6.0
    sector = int(h)
    fraction = h - sector

    if sector == 0:
        rgb = [1.0, fraction, 0.0]
    elif sector == 1:
        rgb = [1.0 - fraction, 1.0, 0.0]
    elif sector == 2:
        rgb = [0.0, 1.0, fraction]
    elif sector == 3:
        rgb = [0.0, 1.0 - fraction, 1.0]
    elif sector == 4:
        rgb = [fraction, 0.0, 1.0]
    else:
        rgb = [1.0, 0.0, 1.0 - fraction]

    color_list[0] = rgb[0]
    color_list[1] = rgb[1]
    color_list[2] = rgb[2]
    color_list[3] = 1.0