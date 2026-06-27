from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import time
import random
from collections import deque

WINDOW_WIDTH, WINDOW_HEIGHT = 600, 600
score = 0
player_x, player_y = 0, -250
target_radius = 20
target_speed = 3
enemies = []
LAST_SPAWN = time.time()
SPAWN_INTERVAL = 0.9

BARREL_OFFSET = 8
BARREL_LEN = 28
ENEMY_MIN_RADIUS = 18
ENEMY_MAX_RADIUS = 24
HIT_PAD = 10

target_alive = True
target_dead_until = 0.0
RESPAWN_DELAY = 1.0
stars = []
NUM_STARS = 120
particles = []
bullet_trail = deque(maxlen=16)
shooter_recoil = 0.0
RECOIL_TIME = 0.12
last_time = time.time()

bullet_x, bullet_y = 0, 0
bullet_vx, bullet_vy = 0, 0
bullet_active = False
bullet_speed = 900.0
GRAVITY = 300.0
mouse_x, mouse_y = 0, 0

def draw_pixel(x, y):
    glBegin(GL_POINTS)
    glVertex2i(int(round(x)), int(round(y)))
    glEnd()

def bresenham_line(x1, y1, x2, y2, r, g, b):
    glColor3f(r, g, b)
    dx = abs(x2 - x1)
    dy = abs(y2 - y1)
    sx = 1 if x2 > x1 else -1
    sy = 1 if y2 > y1 else -1    
    x = x1
    y = y1
    
    if dx > dy:
        p = 2 * dy - dx
        for i in range(int(dx)):
            draw_pixel(x, y)
            x += sx
            if p < 0:
                p += 2 * dy
            else:
                y += sy
                p += 2 * (dy - dx)
    else:
        p = 2 * dx - dy
        for i in range(int(dy)):
            draw_pixel(x, y)
            y += sy
            if p < 0:
                p += 2 * dx
            else:
                x += sx
                p += 2 * (dx - dy)
    draw_pixel(x, y)

def plotCirclePoints(xc, yc, x, y):
    draw_pixel(xc + x, yc + y)
    draw_pixel(xc - x, yc + y)
    draw_pixel(xc + x, yc - y)
    draw_pixel(xc - x, yc - y)
    draw_pixel(xc + y, yc + x)
    draw_pixel(xc - y, yc + x)
    draw_pixel(xc + y, yc - x)
    draw_pixel(xc - y, yc - x)

def midpointCircle(xc, yc, r, red, green, blue):
    glColor3f(red, green, blue)
    x = 0
    y = r
    d = 1 - r
    plotCirclePoints(xc, yc, x, y)
    while x < y:
        if d < 0:
            d = d + 2 * x + 3
        else:
            d = d + 2 * (x - y) + 5
            y -= 1
        x += 1
        plotCirclePoints(xc, yc, x, y)

def draw_circle_hollow(cx, cy, r, red, green, blue, segments=100):
    glColor3f(red, green, blue)
    glBegin(GL_LINE_LOOP)
    for i in range(segments):
        angle = 2 * math.pi * i / segments
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        glVertex2f(x, y)
    glEnd()

def draw_filled_circle(xc, yc, r, red, green, blue, segments=64):
    glColor3f(red, green, blue)
    glBegin(GL_POLYGON)
    for i in range(segments):
        theta = 2.0 * math.pi * float(i) / float(segments)
        x = xc + r * math.cos(theta)
        y = yc + r * math.sin(theta)
        glVertex2f(x, y)
    glEnd()

def get_animated_color():
    t = time.time() * 5
    r = (math.sin(t) + 1.0) / 2.0
    g = (math.sin(t + 2.0) + 1.0) / 2.0
    b = (math.sin(t + 4.0) + 1.0) / 2.0
    return r, g, b

def init_stars():
    stars.clear()
    for i in range(NUM_STARS):
        x = random.uniform(-300, 300)
        y = random.uniform(-300, 300)
        speed = random.uniform(0.1, 0.6)
        size = random.uniform(1.0, 3.0)
        stars.append([x, y, speed, size])

def spawn_enemy():
    x = random.randint(-260, 260)
    y = 220
    r = random.randint(ENEMY_MIN_RADIUS, ENEMY_MAX_RADIUS)
    fall_speed = random.uniform(30.0, 80.0)
    enemies.append({'x': x, 'y': y, 'r': r, 'alive': True, 'fall': fall_speed})

def update_enemies(dt):
    now = time.time()
    for e in enemies:
        if not e['alive']:
            continue
        e['y'] -= e['fall'] * dt
        e['x'] += math.sin(now + e['x'] * 0.35) * 8.0 * dt
        if e['y'] < -240:
            e['alive'] = False

def draw_enemy(e):
    body_color = (0.9, 0.7, 0.5)
    head_color = (0.95, 0.8, 0.6)
    hr, hg, hb = get_animated_color()
    
    draw_filled_circle(e['x'], e['y'] - e['r']*0.3, e['r'] * 1.05,
                       body_color[0]*0.8, body_color[1]*0.8, body_color[2]*0.8)
    
    hx = e['x']
    hy = e['y'] + e['r']*0.55
    hradius = e['r'] * 0.65
    
    draw_filled_circle(hx, hy, hradius, head_color[0]*hr, head_color[1]*hg, head_color[2]*hb)
    
    glColor3f(0.05, 0.05, 0.05)
    glPointSize(4)
    glBegin(GL_POINTS)
    glVertex2f(hx - hradius*0.35, hy + hradius*0.1)
    glVertex2f(hx + hradius*0.35, hy + hradius*0.1)
    glEnd()
    
    glColor3f(0.03, 0.03, 0.03)
    glBegin(GL_LINE_STRIP)
    for a in [math.radians(d) for d in range(-20, 21, 4)]:
        sx = hx + math.cos(a) * hradius * 0.52
        sy = hy - math.sin(a) * hradius * 0.36
        glVertex2f(sx, sy)
    glEnd()
    
    bresenham_line(hx - hradius*0.4, hy - hradius*0.15, hx - hradius*0.05, hy - hradius*0.2, 0.1, 0.1, 0.1)
    bresenham_line(hx + hradius*0.05, hy - hradius*0.2, hx + hradius*0.4, hy - hradius*0.15, 0.1, 0.1, 0.1)

def update_bullet(dt):
    global bullet_active, bullet_x, bullet_y, bullet_vx, bullet_vy, score
    if not bullet_active:
        return
    bullet_x += bullet_vx * dt
    bullet_y += bullet_vy * dt
    bullet_vy -= GRAVITY * dt
    bullet_trail.append((bullet_x, bullet_y))
    if bullet_x < -360 or bullet_x > 360 or bullet_y < -360 or bullet_y > 360:
        bullet_active = False
        return
    for e in enemies:
        if not e['alive']:
            continue
        distance = math.hypot(bullet_x - e['x'], bullet_y - e['y'])
        if distance < e['r'] + HIT_PAD:
            e['alive'] = False
            bullet_active = False
            score += 1
            spawn_particles(e['x'], e['y'], count=32)
            break

def draw_bullet():
    global bullet_active
    if not bullet_active:
        return
    draw_filled_circle(bullet_x, bullet_y, 8, 0.9, 0.35, 0.2)
    alpha = 0.2
    for i, (tx, ty) in enumerate(reversed(bullet_trail)):
        a = alpha + (i / len(bullet_trail)) * 0.8
        glColor4f(1.0, 0.35, 0.2, a)
        draw_filled_circle(tx, ty, max(1, 6 * (i / len(bullet_trail))), 1.0, 0.35, 0.2)

def timer(value):
    glutPostRedisplay()
    glutTimerFunc(16, timer, 0)

def draw_crosshair(x, y):
    bresenham_line(x - 12, y, x + 12, y, 1.0, 1.0, 0.2)
    bresenham_line(x, y - 12, x, y + 12, 1.0, 1.0, 0.2)

def spawn_particles(x, y, count=18):
    for i in range(count):
        angle = random.uniform(0, math.tau if hasattr(math, 'tau') else 2*math.pi)
        speed = random.uniform(1.0, 5.0)
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed
        life = random.uniform(0.6, 1.4)
        color = (random.random(), random.random(), random.random())
        particles.append({
            'x': x, 'y': y, 'vx': vx, 'vy': vy, 'life': life, 'max_life': life, 'color': color
        })

def draw_score():
    global score
    glColor3f(1.0, 1.0, 1.0)
    glRasterPos2f(-280, 270)
    score_str = f"Score: {score}"
    for char in score_str:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(char))

def display():
    global target_x, target_y, target_speed, bullet_x, bullet_y, bullet_vx, bullet_vy, bullet_active
    global target_alive, target_dead_until, shooter_recoil, last_time
    
    glClear(GL_COLOR_BUFFER_BIT)
    glDisable(GL_TEXTURE_2D)
    
    glBegin(GL_QUADS)
    glColor3f(0.6, 0.85, 1.0)
    glVertex2f(-300, -300)
    glVertex2f(300, -300)
    glColor3f(0.15, 0.5, 0.85)
    glVertex2f(300, 300)
    glVertex2f(-300, 300)
    glEnd()
    
    glColor3f(0.12, 0.45, 0.18)
    glBegin(GL_POLYGON)
    for x in range(-320, 321, 10):
        y = -160 + 40 * math.sin(x * 0.02) + 20 * math.cos(x * 0.05)
        glVertex2f(x, y)
    glVertex2f(320, -300)
    glVertex2f(-320, -300)
    glEnd()
    
    glColor3f(0.06, 0.33, 0.12)
    glBegin(GL_POLYGON)
    for x in range(-320, 321, 10):
        y = -200 + 30 * math.sin(x * 0.018 + 1.2)
        glVertex2f(x, y)
    glVertex2f(320, -300)
    glVertex2f(-320, -300)
    glEnd()
    
    for cx in [-200, -60, 80, 200]:
        draw_filled_circle(cx, 180, 26, 1.0, 1.0, 1.0)
        draw_filled_circle(cx + 24, 170, 22, 1.0, 1.0, 1.0)
        draw_filled_circle(cx - 24, 170, 20, 1.0, 1.0, 1.0)

    glBegin(GL_POINTS)
    for s in stars:
        s[1] -= s[2]
        if s[1] < -300:
            s[0] = random.uniform(-300, 300)
            s[1] = 300
            s[2] = random.uniform(0.1, 0.6)
            s[3] = random.uniform(1.0, 3.0)
        b = 0.6 + 0.4 * math.sin(time.time() * 5 + s[0])
        glColor3f(b, b, b)
        glVertex2f(s[0], s[1])
    glEnd()
    
    now = time.time()
    dt = now - last_time
    last_time = now

    global LAST_SPAWN
    if now - LAST_SPAWN > SPAWN_INTERVAL:
        spawn_enemy()
        LAST_SPAWN = now

    update_enemies(dt)
    update_bullet(dt)

    glPointSize(3)
    
    for e in enemies:
        if not e['alive']:
            continue
        draw_enemy(e)
    
    bob = 4.0 * math.sin(time.time() * 2.0)
    shooter_recoil *= 0.92
    sx = player_x
    sy = player_y + bob + shooter_recoil
    draw_filled_circle(sx, sy, 18, 0.05, 0.55, 0.06)
    
    angle = math.atan2(mouse_y - sy, mouse_x - sx)
    offset = 8
    bx1 = sx + offset * math.cos(angle + math.pi/2)
    by1 = sy + offset * math.sin(angle + math.pi/2)
    bx2 = sx + offset * math.cos(angle - math.pi/2)
    by2 = sy + offset * math.sin(angle - math.pi/2)
    barrel_len = 28
    ex1 = bx1 + barrel_len * math.cos(angle)
    ey1 = by1 + barrel_len * math.sin(angle)
    ex2 = bx2 + barrel_len * math.cos(angle)
    ey2 = by2 + barrel_len * math.sin(angle)
    
    bresenham_line(bx1, by1, ex1, ey1, 0.18, 0.18, 0.18)
    bresenham_line(bx2, by2, ex2, ey2, 0.18, 0.18, 0.18)
    
    bresenham_line(sx, sy, mouse_x, mouse_y, 1.0, 1.0, 0.0)
    draw_crosshair(mouse_x, mouse_y)
    
    draw_bullet()
    draw_score()
        
    glFlush()

    dt = 1.0 / 60.0
    alive = []
    for p in particles:
        p['x'] += p['vx'] * dt * 60.0
        p['y'] += p['vy'] * dt * 60.0
        p['vy'] -= 9.8 * dt
        p['life'] -= dt
        if p['life'] > 0:
            alive.append(p)
            a = p['life'] / p['max_life']
            r, g, b = p['color']
            glColor4f(r, g, b, max(0.05, a))
            glPointSize(4)
            glBegin(GL_POINTS)
            glVertex2f(p['x'], p['y'])
            glEnd()
    particles[:] = alive

def passive_motion(x, y):
    global mouse_x, mouse_y
    mouse_x = x - 300
    mouse_y = 300 - y
    glutPostRedisplay()

def mouse_click(button, state, x, y):
    global bullet_x, bullet_y, bullet_active, shooter_recoil, bullet_vx, bullet_vy
    if button == GLUT_LEFT_BUTTON and state == GLUT_DOWN and not bullet_active:
        mx = x - 300
        my = 300 - y
        angle = math.atan2(my - player_y, mx - player_x)
        bx1 = player_x + BARREL_OFFSET * math.cos(angle + math.pi/2)
        by1 = player_y + BARREL_OFFSET * math.sin(angle + math.pi/2)
        bx2 = player_x + BARREL_OFFSET * math.cos(angle - math.pi/2)
        by2 = player_y + BARREL_OFFSET * math.sin(angle - math.pi/2)
        start_x = (bx1 + bx2) / 2.0 + BARREL_LEN * math.cos(angle)
        start_y = (by1 + by2) / 2.0 + BARREL_LEN * math.sin(angle)
        bullet_x = start_x
        bullet_y = start_y
        bullet_vx = bullet_speed * math.cos(angle)
        bullet_vy = bullet_speed * math.sin(angle)
        bullet_trail.clear()
        bullet_active = True
        shooter_recoil = -6.0

def idle():
    glutPostRedisplay()

def init():
    glClearColor(0.0, 0.0, 0.0, 1.0)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    gluOrtho2D(-300, 300, -300, 300) 
    init_stars()

def main():
    glutInit()
    glutInitDisplayMode(GLUT_SINGLE | GLUT_RGB)
    glutInitWindowSize(WINDOW_WIDTH, WINDOW_HEIGHT)
    glutCreateWindow(b"2D Algorithmic Game - PyOpenGL")
    init()
    
    glutDisplayFunc(display)
    glutPassiveMotionFunc(passive_motion) 
    glutMouseFunc(mouse_click)          
    glutTimerFunc(16, timer, 0)          
    
    glutMainLoop()

if __name__ == "__main__":
    main()