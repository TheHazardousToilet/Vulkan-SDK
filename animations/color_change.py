from math import *

#tp stands for triangle_pattern and the number after is just identification

color_transform = [pi/6, (5*pi)/6, (9*pi)/6]
vert_transformations = [(-1.0,-1.0),(1.0,-1.0),(-1.0,1.0),(1.0,1.0)]

def color(begin, time_func, color_list):
    # One complete rainbow cycle takes 6 seconds.
    x = radians((time_func - begin) *90)

    for i in range(3):
        color_list[i] = max(0.0001, min(0.9999, cos(x - color_transform[i])))

def tp_1(begin, time_func, vert_list):
    # One complete rainbow cycle takes 6 seconds.
    x = radians((time_func - begin) *90)


    for i in range(4):

        x_pos,y_pos = vert_transformations[i]
        
        vert_list[i] = (x_pos* cos(x), y_pos* cos(x))

def tp_2(begin, time_func, vert_list):
    # One complete rainbow cycle takes 6 seconds.
    x = radians((time_func - begin) *90) 
    angle = 0.01
    for i in range(4):

        for i, (x, y) in enumerate(vert_list):
            new_x = x * cos(angle) - y * sin(angle)
            new_y = x * sin(angle) + y * cos(angle)

            vert_list[i] = (new_x, new_y)
