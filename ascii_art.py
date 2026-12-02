import argparse
import math
import random
import shutil
import sys
import time
from pathlib import Path


TAU = math.tau
RAMP = " .,:;-~=+*#%@"


def ring():
    points = []
    for i in range(224):
        a = TAU * i / 224
        ca, sa = math.cos(a), math.sin(a)
        for j in range(32):
            b = TAU * j / 32
            cb, sb = math.cos(b), math.sin(b)
            radius = 1.04 + 0.095 * cb
            points.append((radius * ca, radius * sa - .38, .15 * sb,
                           ca * cb, sa * cb, sb, .66, False))

    def facet(p, q, r, kind):
        u = tuple(b - a for a, b in zip(p, q))
        v = tuple(b - a for a, b in zip(p, r))
        nx, ny, nz = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
        length = math.sqrt(nx*nx + ny*ny + nz*nz)
        cx, cy, cz = ((a + b + c) / 3 for a, b, c in zip(p, q, r))
        if nx*cx + ny*(cy - .99) + nz*cz < 0:
            length = -length
        for i in range(20):
            for j in range(20 - i):
                s, t = i / 19, j / 19
                x, y, z = (a + s*b + t*c for a, b, c in zip(p, u, v))
                edge = min(i, j, 19 - i - j) == 0
                points.append((x, y, z, nx/length, ny/length, nz/length,
                               kind + .12 * edge, True))

    def octagon(radius, y, offset=0):
        return [(radius*math.cos(TAU*i/8 + offset), y,
                 radius*math.sin(TAU*i/8 + offset)) for i in range(8)]

    girdle = octagon(.47, 1.04)
    table = octagon(.275, 1.33, TAU / 16)
    for i in range(8):
        j = (i + 1) % 8
        facet(girdle[i], girdle[j], table[i], .72)
        facet(table[i], table[j], girdle[j], .52)
        facet(girdle[i], girdle[j], (0, .62, 0), .56)
        facet(table[i], table[j], (0, 1.33, 0), .68)

    # Four prongs curve from the band toward the diamond's girdle.
    for a in (math.pi/4, 3*math.pi/4, 5*math.pi/4, 7*math.pi/4):
        for i in range(24):
            t = i / 23
            radius = .14 + .34*t
            for j in range(12):
                b = TAU * j / 12
                nx, nz = math.cos(b), math.sin(b)
                points.append((radius*math.cos(a) + .035*nx, .65 + .48*t,
                               radius*math.sin(a) + .035*nz, nx, .15, nz, .77, False))
    return points


def bouquet():
    points = []
    for x0, y0, z0, size in [(-.65, .59, .20, .88), (.61, .70, .22, .90),
                             (-.29, .94, -.44, .96), (.37, 1.04, -.30, .91),
                             (.02, .67, .54, 1.10)]:
        for layer, petals in enumerate((3, 5, 7, 9)):
            for petal in range(petals):
                a = TAU * petal / petals + layer * .82
                for i in range(19):
                    t = i / 18
                    for j in range(27):
                        u = 2 * j / 26 - 1
                        angle = a + u * (.24 + .50 * t)
                        ca, sa = math.cos(angle), math.sin(angle)
                        radius = (.025 + .076*layer + (.072 + .048*layer)*t) * (1 - .28*u*u*t)
                        height = .04 + (.26 - .033*layer)*t + .04*math.sin(math.pi*t) - .07*u*u*t
                        points.append((x0 + size*radius*ca, y0 + size*height,
                                       z0 + size*radius*sa, .64*ca, .76, .64*sa,
                                       .54 + .25*t**5, False))
        for i in range(58):
            t = i / 57
            for j in range(12):
                a = TAU * j / 12
                nx, nz = math.cos(a), math.sin(a)
                points.append((x0*t + .025*nx, -.94 + (y0+.94)*t,
                               z0*t + .025*nz, nx, 0, nz, .58, False))

    # A fluted paper wrapper with an uneven folded rim.
    for i in range(156):
        a = TAU * i / 156
        ca, sa = math.cos(a), math.sin(a)
        fold = math.cos(7*a)
        for j in range(68):
            t = j / 67
            y = -1.29 + 1.70*t + .22*fold*t**5
            radius = .13 + .91*t**1.36 + .075*fold*t*t
            points.append((radius*ca, y, .77*radius*sa, ca, -.41, sa,
                           .41 + .08*fold + .20*t**30, False))

    # Ribbon loops at the bottom of the wrapper.
    for side in (-1, 1):
        for i in range(90):
            a = TAU * i / 90
            for j in range(9):
                t = j / 8 - .5
                x = side*(.065 + (.23+.06*t)*(1-math.cos(a)))
                y = -.97 + (.15+.06*t)*math.sin(a) + .35*abs(x)
                points.append((x, y, .20 - .32*abs(x) + .16*t, 0, .25, 1, .77, False))
        for i in range(36):
            t = i / 35
            for j in range(12):
                u = j / 11 - .5
                points.append((side*(.065+.25*t) + .12*u, -.94-.40*t+.045*u,
                               .22-.20*t+.06*u, 0, -.1, 1, .69, False))
    return points


def render(points, width, height, angle, pitch, sparkles, diamond_cells=None, materials=None, framing=1):
    image = [[" "] * width for _ in range(height)]
    depth = [[-math.inf] * width for _ in range(height)]
    glints = []
    ca, sa = math.cos(angle), math.sin(angle)
    cp, sp = math.cos(pitch), math.sin(pitch)
    scale = framing * min((height - 2) / 3.15, (width - 2) / 5.6)
    specular = .64 if sparkles else .27
    for x, y, z, nx, ny, nz, tone, crystal in points:
        rx, rz = ca*x + sa*z, ca*z - sa*x
        ry, rz = cp*y - sp*rz, sp*y + cp*rz
        zoom = 4.6 / (4.6 - rz)
        col = round((width - 1)/2 + 2*scale*zoom*rx)
        row = round((height - 1)/2 - scale*zoom*ry)
        if not (0 <= row < height and 0 <= col < width) or rz <= depth[row][col]:
            continue
        lx, lz = ca*nx + sa*nz, ca*nz - sa*nx
        ly, lz = cp*ny - sp*lz, sp*ny + cp*lz
        diffuse = max(0, -.38*lx + .63*ly + .68*lz)
        reflection = max(0, -.23*lx + .35*ly + .91*lz)
        highlight = reflection ** (16 if crystal is True else 25)
        light = .15 + tone*(.19 + .56*diffuse) + specular*highlight
        depth[row][col] = rz
        image[row][col] = RAMP[min(len(RAMP)-1, int(light*(len(RAMP)-1)))]
        if materials is not None:
            materials[row][col] = crystal
        if diamond_cells is not None:
            if crystal:
                diamond_cells.add((row, col))
            else:
                diamond_cells.discard((row, col))
        if sparkles and crystal and highlight > .66 and math.sin(7*angle + col*.31) > .72:
            glints.append((highlight, row, col, rz))

    placed = []
    for _, row, col, rz in sorted(glints, reverse=True):
        if depth[row][col] != rz or any(abs(row - r) + abs(col - c) < 7 for r, c in placed):
            continue
        placed.append((row, col))
        for dy, dx, char in ((0, 0, '@'), (0, -1, '-'), (0, 1, '-'),
                             (0, -2, '.'), (0, 2, '.'), (-1, 0, '|'), (1, 0, '|')):
            yy, xx = row + dy, col + dx
            if 0 <= yy < height and 0 <= xx < width and (char == '@' or image[yy][xx] == ' '):
                image[yy][xx] = char
                if diamond_cells is not None:
                    diamond_cells.add((yy, xx))
        if len(placed) == 2:
            break

    return '\n'.join(''.join(row) for row in image)


LOVE_PHRASES = (
    'I love you', 'Te amo', 'Je t’aime', 'Ti amo', 'Ich liebe dich',
    'Eu te amo', 'Kocham cię', 'Seni seviyorum', 'Ik hou van jou', 'Jag älskar dig',
    'Aku cinta kamu', 'Anh yêu em', 'ฉันรักคุณ', '愛してる', '사랑해',
    '我爱你', 'Я тебя люблю', 'Σε αγαπώ', 'Szeretlek', 'Mahal kita',
)

RING_COLUMNS, RING_ROWS = 88, 40
BUILD_SECONDS = 2.0
HEART_RED = '#ff3f52'
RING_COLORS = ('#eeeeee', '#398eff', '#a5e1ff')


def heart_outline():
    points = []
    for i in range(360):
        angle = TAU * i / 360
        sine, cosine = math.sin(angle), math.cos(angle)
        # Give the lower sides enough width for the text to taper to a point.
        x = 320 * (sine ** 3 + .38 * sine * abs(sine) * max(0, -cosine))
        height = (13 * cosine - 5 * math.cos(2 * angle)
                  - 2 * math.cos(3 * angle) - math.cos(4 * angle))
        points.append((x, 14.6 * (-2.5 - height)))
    return points


def row_spans(outline, y):
    crossings = sorted(ax + (bx - ax) * (y - ay) / (by - ay)
                       for (ax, ay), (bx, by) in zip(outline, outline[1:] + outline[:1])
                       if (ay > y) != (by > y))
    return zip(crossings[::2], crossings[1::2])


def ring_reveal_frame(frame, elapsed, diamond_cells):
    rows = frame.splitlines()
    active_rows = [i for i, row in enumerate(rows) if row.strip()]
    top, bottom = active_rows[0], active_rows[-1]
    if elapsed < BUILD_SECONDS:
        # Draw the band first, with a broken edge where the next row is forming.
        progress = elapsed / BUILD_SECONDS
        frontier = bottom + 2 - (bottom - top + 3) * progress
        visible = []
        for i, row in enumerate(rows):
            if i < frontier - 1:
                row = ' ' * len(row)
            elif i < frontier + 1:
                row = ''.join(char if (i + j * 3) % 5 < 2 else ' ' for j, char in enumerate(row))
            visible.append(row)
        return '\n'.join(visible)

    burst_time = elapsed - BUILD_SECONDS
    if burst_time >= 1.25:
        return frame

    # Scatter ASCII sparks out from the diamond as the rotation starts.
    grid = [list(row) for row in rows]
    columns = [j for row in rows[top:top + 6] for j, char in enumerate(row) if char != ' ']
    center = sum(columns) / len(columns)
    for i in range(24):
        if burst_time > .60 + .027 * i:
            continue
        angle = i * TAU / 24
        radius = 2 + burst_time * (8 + i % 5)
        x = round(center + 2 * radius * math.cos(angle))
        y = round(top + 3 + .65 * radius * math.sin(angle))
        if 0 <= y < len(grid) and 0 <= x < len(grid[y]) and grid[y][x] == ' ':
            grid[y][x] = '+' if i % 4 == 0 and burst_time < .65 else '.'
            diamond_cells.add((y, x))
    return '\n'.join(''.join(row) for row in grid)


def ring_color_layers(frame, diamond_cells):
    layers = [[], [], []]
    for i, row in enumerate(frame.splitlines()):
        metal, blue, light_blue = ([' '] * len(row) for _ in layers)
        for j, char in enumerate(row):
            if char == ' ':
                continue
            if (i, j) not in diamond_cells:
                metal[j] = char
            elif char in '.+*#%@':
                light_blue[j] = char
            else:
                blue[j] = char
        for lines, chars in zip(layers, (metal, blue, light_blue)):
            lines.append(''.join(chars))
    return ['\n'.join(lines) for lines in layers]


BOUQUET_COLUMNS, BOUQUET_ROWS = 100, 48
BOUQUET_READY_SECONDS = 10
STAR, PAPER, GREEN, RED, PINK, GOLD = range(6)
BOUQUET_COLORS = (
    ('#505b6f', '#b7c3d8'), ('#525563', '#a6a8b9'),
    ('#168248', '#62e48b'), ('#bb2a46', '#ff657b'),
    ('#bb4f7e', '#ffa3bd'), ('#ac7d35', '#ffe69a'),
)


def bouquet_rose(phase, material):
    """Sample three overlapping whorls of petals, from the core outwards."""
    petals = []
    for layer, count in enumerate((4, 6, 8)):
        for petal in range(count):
            heading = TAU * petal / count + 1.17 * layer + phase
            for i in range(12):
                t = i / 11
                lip = math.sin(math.pi * t / 2) ** .76
                for j in range(12):
                    u = 2 * j / 11 - 1
                    angle = heading + .31 * t + u * (math.pi / count) * (1.12 + .35 * t)
                    ca, sa = math.cos(angle), math.sin(angle)
                    radius = (.025 + .19 * layer + (.31 + .12 * layer) * lip) * (1 - .32 * u*u * t)
                    z = .12 + (.49 - .15 * layer) * t + .22 * u*u * t
                    z += .13 * math.sin(math.pi * t) - .16 * t**8
                    n = .57 + .25 * u
                    tone = .74 + .15 * t**5 - .17 * u*u
                    petals.append((radius * ca, radius * sa, z, n * ca, n * sa, .76, tone, material))
    return petals


class BloomingBouquet:
    def __init__(self):
        self.stems = []
        self.leaves = []
        self.roses = []
        self.wrapper = []
        self.bow = []
        self.full_bouquet = None
        self.projected_frames = {}
        rng = random.Random(84021)
        self.stars = [(rng.randrange(BOUQUET_COLUMNS), rng.randrange(BOUQUET_ROWS),
                       rng.random() * TAU, rng.uniform(.5, 2.0)) for _ in range(240)]
        self.falling_petals = [(rng.uniform(.7, 8), rng.uniform(.20, .80), rng.uniform(.10, .39),
                                rng.uniform(.9, 1.15), rng.random() * TAU) for _ in range(18)]

        heads = (
            (-.94, .64, .07, .34, RED), (-.57, 1.00, -.10, .37, PINK),
            (-.08, 1.12, -.12, .43, RED), (.52, 1.03, -.08, .41, RED),
            (.94, .65, .02, .35, PINK), (1.08, .27, .09, .29, RED),
            (-1.10, .22, .14, .31, RED), (-.51, .48, .34, .43, RED),
            (.48, .45, .28, .44, PINK), (.02, .20, .54, .42, PINK),
        )
        for index, (x, y, z, size, color) in enumerate(heads):
            delay = 2.7 + .48 * ((index * 7) % len(heads))
            self.roses.append((delay, x, y, z, size, bouquet_rose(rng.random() * TAU, color)))
            stem = []
            for i in range(80):
                t = i / 79
                center_x = x * t**1.65 + .085 * (1-t) * math.cos(index * 2.4)
                center_y = -1.44 + (y + 1.44) * t
                center_z = z * t - .18 * math.sin(math.pi * t)
                for j in range(9):
                    a = TAU * j / 9
                    nx, nz = math.cos(a), math.sin(a)
                    stem.append((center_x + .019*nx, center_y, center_z + .019*nz,
                                 nx, 0, nz, .79, GREEN))
            self.stems.append(stem)

            for j in range(2):
                side = 1 if (index + j) % 2 else -1
                t = .54 + .23*j
                base = x * t**1.65, -1.44 + (y + 1.44)*t, z*t
                self.make_leaf(base, side, .27 + .18 * rng.random(), .11,
                               1.50 + .27 * index + .4*j)
        self.make_leaf((-.65, -.17, .15), -1, .77, .17, 3.1, slope=-.45)
        self.make_leaf((.65, -.17, .15), 1, .71, .16, 3.5, slope=-.28)

        # Thin, translucent wrapping around the stems, open behind the roses.
        for i in range(147):
            a = TAU*i/147
            ca, sa = math.cos(a), math.sin(a)
            if sa > .25:
                continue
            for j in range(54):
                t = j / 53
                edge = j >= 50 or i % 13 in (0, 1)
                if not edge and rng.random() > .09:
                    continue
                radius = .11 + 1.31 * t**1.10
                y = -.94 + t * (1.58 - .73*sa) + .06*math.cos(10*a)*t*t
                self.wrapper.append((radius*ca, y, .68*radius*sa - .18,
                                     ca, .12, -sa, .52 if edge else .22, PAPER))

        for i in range(180):
            a = math.pi * i / 179
            ca, sa = math.cos(a), math.sin(a)
            for offset in (0, .027, .067):
                if offset and rng.random() < .30:
                    continue
                self.wrapper.append(((1.49 + offset)*ca, .64 + (1.10 + offset)*sa,
                                     -.36, .25*ca, .27, .74, .32 - 2*offset, PAPER))

        for side in (-1, 1):
            for i in range(58):
                a = TAU * i / 58
                for j in range(11):
                    u = j / 10 - .5
                    x = side * (.035 + (.13 + .052*u)*(1 - math.cos(a)))
                    y = -.96 + (.095 + .04*u)*math.sin(a) + .28*abs(x)
                    self.bow.append((x, y, .25 + .10*u, side * .35, .25, .90, .85, GOLD))
            for i in range(26):
                t = i / 25
                for j in range(11):
                    u = j / 10 - .5
                    if t > .83 and abs(u) < (t - .83):
                        continue
                    self.bow.append((side*(.041 + .14*t) + .09*u, -.96 - .28*t,
                                     .26 + .035*math.sin(t*math.pi) + .08*u,
                                     side * .25, -.13, .94, .82, GOLD))

    def make_leaf(self, base, side, length, width, delay, slope=.48):
        x, y, z = base
        points = []
        for i in range(28):
            t = i / 27
            profile = math.sin(math.pi*t) ** .85
            for j in range(13):
                u = j / 6 - 1
                vein = abs(u) < .2 or (i + 8*abs(u)) % 8 < 1
                points.append((x + side*(length*t - .37*width*profile*u),
                               y + length*slope*t + width*profile*u,
                               z + .12*t + .14*profile*(1 - abs(u)),
                               .26*side, -.65*u, .78, .70 if vein else .46, GREEN))
        self.leaves.append((delay, points))

    def growing_mesh(self, elapsed):
        points = []
        for index, stem in enumerate(self.stems):
            t = min(1, max(0, (elapsed - .08*index) / 2.9))
            points.extend(stem[:int(t * len(stem))])
        for delay, leaf in self.leaves:
            t = min(1, max(0, (elapsed - delay) / 1.20))
            points.extend(leaf[:int(t * len(leaf))])
        if elapsed > 1.25:
            t = min(1, (elapsed - 1.25) / 2.6)
            points.extend(point for point in self.wrapper if point[1] <= -.94 + 2.40*t)
            points.extend(self.bow[:int(min(1, (elapsed - 1.25) / 1.4) * len(self.bow))])
        for delay, x, y, z, size, petals in self.roses:
            t = min(1, max(0, (elapsed - delay) / 2.6))
            if not t:
                continue
            opened = t*t*(3 - 2*t)
            radius = size * (.18 + .82*opened)
            rise = size * (.30 + .70*opened)
            points.extend((x+px*radius, y+py*radius, z+pz*rise, nx, ny, nz, tone, color)
                          for px, py, pz, nx, ny, nz, tone, color in petals)
        return points

    def frame(self, elapsed):
        angle = .11 * math.sin(elapsed * .65) - .08
        if elapsed >= BOUQUET_READY_SECONDS:
            # Once every rose is open, reuse the projections as the bouquet sways.
            if self.full_bouquet is None:
                self.full_bouquet = self.growing_mesh(BOUQUET_READY_SECONDS)
            angle = round(angle * 55) / 55
            if angle not in self.projected_frames:
                self.projected_frames[angle] = self.project(self.full_bouquet, angle)
            frame, surface = self.projected_frames[angle]
            materials = [row[:] for row in surface]
        else:
            frame, materials = self.project(self.growing_mesh(elapsed), angle)

        image = [list(row) for row in frame.splitlines()]
        self.add_particles(image, materials, elapsed)
        return self.color_layers(image, materials)

    def project(self, points, angle):
        materials = [[STAR] * BOUQUET_COLUMNS for _ in range(BOUQUET_ROWS)]
        frame = render(points, BOUQUET_COLUMNS, BOUQUET_ROWS, angle, .10, False,
                       materials=materials, framing=.82)
        return frame, materials

    def add_particles(self, image, materials, elapsed):
        def place(x, y, char, color):
            if 0 <= x < BOUQUET_COLUMNS and 0 <= y < BOUQUET_ROWS and image[y][x] == ' ':
                image[y][x], materials[y][x] = char, color

        for index, (x, y, phase, speed) in enumerate(self.stars):
            light = math.sin(phase + elapsed * speed)
            if light > .96 and index % 19 == 0:
                place(x, y, '+', STAR)
                for dx, dy, char in ((-1, 0, '-'), (1, 0, '-'), (0, -1, '|'), (0, 1, '|')):
                    place(x + dx, y + dy, char, STAR)
            elif light > -.60:
                place(x, y, '*' if light > .98 and index % 4 == 0 else '.', STAR)
        for index, (delay, x, y, speed, phase) in enumerate(self.falling_petals):
            if elapsed < 5 + delay:
                continue
            age = (elapsed - 5 - delay) % (5.8 + delay * .28)
            column = round(BOUQUET_COLUMNS * x + 7 * math.sin(age * 1.65 + phase))
            row = round(BOUQUET_ROWS * y + age * (3.0 + .43*age) * speed)
            place(column, row, ("'", ',', '~', '-')[(int(age*4 + phase)) % 4], PINK if index % 2 else RED)

    def color_layers(self, image, materials):
        layers = [[] for _ in range(2 * len(BOUQUET_COLORS))]
        for row, colors in zip(image, materials):
            slices = [[' '] * BOUQUET_COLUMNS for _ in layers]
            for x, (char, color) in enumerate(zip(row, colors)):
                if char != ' ':
                    bright = char in ('+*-=|' if color == STAR else '=+*#%@')
                    slices[2 * color + bright][x] = char
            for layer, chars in zip(layers, slices):
                layer.append(''.join(chars))
        return ['\n'.join(layer) for layer in layers]


class RingReveal:
    def __init__(self, root, tk, font):
        self.root = root
        self.canvas = tk.Canvas(root, background='black', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.heart_fonts = [font.Font(root=root, family='Segoe UI', weight='bold') for _ in range(3)]
        self.ring_font = font.Font(root=root, family='TkFixedFont', size=-15)
        self.ring_font.configure(family=font.nametofont('TkFixedFont', root=root).actual('family'))
        self.hint_font = font.Font(root=root, family='Segoe UI', size=-14)
        self.hint = self.canvas.create_text(0, 0, text='Click the heart', fill='white',
                                            font=self.hint_font, state='hidden')
        self.ring_text = [self.canvas.create_text(0, 0, fill=color, font=self.ring_font, anchor='n')
                          for color in RING_COLORS]
        self.bouquet_text = [self.canvas.create_text(0, 0, fill=color, font=self.ring_font, anchor='nw')
                             for shades in BOUQUET_COLORS for color in shades]
        self.points = ring()
        self.outline = heart_outline()
        self.heart_rows = []
        self.rows_shown = 0
        self.stage = 'building_heart'
        self.polygon = []
        self.audio_on = False
        self.canvas.bind('<Configure>', self.layout)
        self.canvas.bind('<Motion>', self.hover)
        self.canvas.bind('<Leave>', lambda event: self.canvas.configure(cursor=''))
        self.canvas.bind('<Button-1>', self.click_scene)
        self.root.bind('<Return>', self.advance)
        self.root.bind('<Escape>', lambda event: self.root.destroy())
        self.root.bind('<Key-m>', self.toggle_music)
        self.root.bind('<Destroy>', self.stop_music)
        self.root.after(200, self.add_row)

    def layout(self, event):
        width, height = event.width, event.height
        if self.stage in ('building_heart', 'waiting'):
            self.layout_heart(width, height)
        elif self.stage in ('ring', 'ring_ready'):
            self.canvas.coords(self.hint, width / 2, height - 19)
        elif self.stage == 'bouquet':
            self.canvas.coords(self.hint, width / 2, height - 19)
        elif self.stage == 'letter':
            return
        self.layout_ascii(width, height)

    def layout_ascii(self, width, height):
        if self.stage == 'bouquet':
            columns, rows, margin, layers = BOUQUET_COLUMNS, BOUQUET_ROWS, 50, self.bouquet_text
        else:
            columns, rows, margin, layers = RING_COLUMNS, RING_ROWS, 52, self.ring_text
        # Fit the grid using the font's actual cell dimensions.
        size = max(5, min(width // (columns // 2), height // rows))
        while size > 5:
            self.ring_font.configure(size=-size)
            if self.ring_font.measure('M' * columns) <= width - 28 and self.ring_font.metrics('linespace') * rows <= height - margin:
                break
            size -= 1
        self.ring_font.configure(size=-size)
        grid_height = self.ring_font.metrics('linespace') * rows
        top = (height - grid_height) / 2 - (10 if self.stage in ('ring', 'ring_ready') else 0)
        x = width / 2
        if self.stage == 'bouquet':
            x -= self.ring_font.measure('M' * columns) / 2
        for layer in layers:
            self.canvas.coords(layer, x, top)

    def layout_heart(self, width, height):
        scale = min(width / 760, height / 560)
        center_x, center_y = width / 2, height / 2 - 12 * scale
        self.polygon = [(center_x + x * scale, center_y + y * scale) for x, y in self.outline]
        self.hint_font.configure(size=-max(9, round(14 * scale)))
        self.canvas.coords(self.hint, center_x, center_y + 247 * scale)
        self.canvas.delete('heart_word')
        self.heart_rows = []

        for face, size in zip(self.heart_fonts, (13, 9, 6)):
            face.configure(size=-max(5, round(size * scale)))
        phrase_widths = [{phrase: face.measure(phrase) for phrase in LOVE_PHRASES}
                         for face in self.heart_fonts]
        gap = 6 * scale
        phrase_index = 0
        for row_number, y in enumerate(range(-204, 205, 17)):
            row = []
            self.heart_rows.append(row)
            state = 'normal' if row_number < self.rows_shown else 'hidden'
            for left, right in row_spans(self.outline, y):
                x = center_x + (left + 2) * scale
                span_width = (right - left - 4) * scale
                words = []
                used = 0
                for face, widths in zip(self.heart_fonts, phrase_widths):
                    while True:
                        pad = gap if words else 0
                        match = next((index for index in range(len(LOVE_PHRASES))
                                      if widths[LOVE_PHRASES[(phrase_index + index) % len(LOVE_PHRASES)]]
                                      <= span_width - used - pad), None)
                        if match is None:
                            break
                        phrase_index = (phrase_index + match) % len(LOVE_PHRASES)
                        phrase = LOVE_PHRASES[phrase_index]
                        phrase_index = (phrase_index + 1) % len(LOVE_PHRASES)
                        words.append((phrase, widths[phrase]))
                        used += widths[phrase] + pad
                    if words:
                        break
                if not words:
                    continue
                word_gap = gap
                if len(words) == 1:
                    x += (span_width - used) / 2
                else:
                    word_gap += (span_width - used) / (len(words) - 1)
                for phrase, word_width in words:
                    item = self.canvas.create_text(x, center_y + y * scale, text=phrase, font=face,
                                                   fill=HEART_RED, anchor='w', state=state, tags='heart_word')
                    row.append(item)
                    x += word_width + word_gap

    def add_row(self):
        if not self.heart_rows:
            self.root.after(33, self.add_row)
            return
        if self.rows_shown == len(self.heart_rows):
            self.stage = 'waiting'
            self.canvas.itemconfigure(self.hint, state='normal')
            return
        for word in self.heart_rows[self.rows_shown]:
            self.canvas.itemconfigure(word, state='normal')
        self.rows_shown += 1
        self.root.after(75, self.add_row)

    def over_heart(self, x, y):
        return any(left <= x <= right for left, right in row_spans(self.polygon, y))

    def hover(self, event):
        active = self.can_click(event.x, event.y)
        self.canvas.configure(cursor='hand2' if active else '')

    def can_click(self, x, y):
        if self.stage == 'waiting':
            return self.over_heart(x, y)
        if self.stage == 'ring_ready':
            left, top, right, bottom = self.ring_bounds
            return (left <= x <= right and top <= y <= bottom
                    or self.hint in self.canvas.find_overlapping(x, y, x + 1, y + 1))
        if self.stage == 'bouquet' and self.bouquet_ready:
            width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
            return (.18*width <= x <= .82*width and .12*height <= y <= .88*height
                    or self.hint in self.canvas.find_overlapping(x, y, x + 1, y + 1))
        return False

    def click_scene(self, event):
        if self.can_click(event.x, event.y):
            self.advance()

    def advance(self, event=None):
        if self.stage == 'waiting':
            if not self.audio_on:
                self.toggle_music()
            self.start_ring()
        elif self.stage == 'ring_ready':
            self.start_bouquet()
        elif self.stage == 'bouquet' and self.bouquet_ready:
            self.show_letter()

    def toggle_music(self, event=None):
        if sys.platform != 'win32':
            return
        import winsound

        if self.audio_on:
            winsound.PlaySound(None, 0)
            self.audio_on = False
            return
        track = Path(__file__).with_name('music.wav')
        if track.is_file():
            try:
                winsound.PlaySound(str(track), winsound.SND_FILENAME | winsound.SND_LOOP
                                   | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
                self.audio_on = True
            except RuntimeError:
                pass

    def stop_music(self, event):
        if event.widget is self.root and self.audio_on:
            self.toggle_music()

    def start_ring(self):
        self.stage = 'ring'
        self.canvas.configure(cursor='')
        self.canvas.delete('heart_word')
        self.canvas.itemconfigure(self.hint, text='Click the ring', state='hidden')
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.canvas.coords(self.hint, width / 2, height - 19)
        self.layout_ascii(width, height)
        self.ring_started = time.perf_counter()
        self.draw_ring()

    def draw_ring(self):
        if self.stage not in ('ring', 'ring_ready'):
            return
        started = time.perf_counter()
        elapsed = started - self.ring_started
        after_reveal = elapsed - BUILD_SECONDS
        angle = -.17 + max(0, after_reveal) * .72
        diamond_cells = set()
        frame = render(self.points, RING_COLUMNS, RING_ROWS, angle, .24, after_reveal >= 0, diamond_cells)
        frame = ring_reveal_frame(frame, elapsed, diamond_cells)
        for layer, text in zip(self.ring_text, ring_color_layers(frame, diamond_cells)):
            self.canvas.itemconfigure(layer, text=text)
        if after_reveal >= 1.25:
            occupied = [(i, j) for i, row in enumerate(frame.splitlines())
                        for j, char in enumerate(row) if char != ' ']
            visible_rows, visible_columns = zip(*occupied)
            center, top = self.canvas.coords(self.ring_text[0])
            cell = self.ring_font.measure('M')
            line = self.ring_font.metrics('linespace')
            left = center - RING_COLUMNS * cell / 2
            self.ring_bounds = (left + cell * (min(visible_columns) - 1), top + line * (min(visible_rows) - 1),
                                left + cell * (max(visible_columns) + 2), top + line * (max(visible_rows) + 2))
            if self.stage == 'ring':
                self.stage = 'ring_ready'
                self.canvas.itemconfigure(self.hint, state='normal')
        remaining = 1 / 24 - (time.perf_counter() - started)
        self.root.after(max(1, round(remaining * 1000)), self.draw_ring)

    def start_bouquet(self):
        self.stage = 'bouquet'
        self.bouquet_ready = False
        self.canvas.configure(cursor='')
        for item in [*self.ring_text, self.hint]:
            self.canvas.itemconfigure(item, state='hidden')
        self.bloom = BloomingBouquet()
        width, height = self.canvas.winfo_width(), self.canvas.winfo_height()
        self.canvas.coords(self.hint, width / 2, height - 19)
        self.layout_ascii(width, height)
        self.bloom_started = time.perf_counter()
        self.draw_bouquet()

    def draw_bouquet(self):
        if self.stage != 'bouquet':
            return
        started = time.perf_counter()
        elapsed = started - self.bloom_started
        for layer, frame in zip(self.bouquet_text, self.bloom.frame(elapsed)):
            text = '\n'.join(row.rstrip() for row in frame.splitlines()).rstrip('\n')
            self.canvas.itemconfigure(layer, text=text)
        if not self.bouquet_ready and elapsed >= BOUQUET_READY_SECONDS:
            self.bouquet_ready = True
            self.canvas.itemconfigure(self.hint, text='Click the bouquet', state='normal')
        remaining = 1 / 24 - (time.perf_counter() - started)
        self.root.after(max(24, round(remaining * 1000)), self.draw_bouquet)

    def show_letter(self):
        import tkinter as tk

        self.stage = 'letter'
        self.canvas.pack_forget()
        self.root.configure(background='black')
        self.letter_view = tk.Text(self.root, background='black', foreground='#fff5f5',
                                   font=('Segoe UI', 15), wrap='word', padx=32, pady=35,
                                   spacing2=5, highlightthickness=0, borderwidth=0, state='disabled')
        self.letter_view.pack(fill='both', expand=True, padx=24, pady=24)
        path = Path(__file__).with_name('letter.txt')
        self.letter = path.read_text(encoding='utf-8-sig').strip() if path.is_file() else ''
        self.letter = self.letter or 'Add your message to letter.txt beside ascii_art.py.'
        self.letter_position = 0
        self.type_letter()

    def type_letter(self):
        character = self.letter[self.letter_position:self.letter_position+1]
        if not character:
            return
        self.letter_view.configure(state='normal')
        self.letter_view.insert('end', character)
        self.letter_view.see('end')
        self.letter_view.configure(state='disabled')
        self.letter_position += 1
        delay = 180 if character in '.!?\n' else 29
        self.root.after(delay, self.type_letter)


def show_ring_reveal():
    import tkinter as tk
    from tkinter import font

    root = tk.Tk()
    root.title('ASCII Heart, Ring and Roses')
    root.geometry('840x650')
    root.minsize(500, 400)
    RingReveal(root, tk, font)
    root.mainloop()


def main():
    parser = argparse.ArgumentParser(description="Rotating 3D ASCII art for your terminal.")
    parser.add_argument('subject', choices=('bouquet', 'ring'), nargs='?', default='bouquet')
    parser.add_argument('--still', action='store_true', help='Print a single frame.')
    parser.add_argument('--terminal', action='store_true', help='Play the ring directly in the terminal.')
    args = parser.parse_args()
    is_ring = args.subject == 'ring'
    if is_ring and not (args.still or args.terminal):
        show_ring_reveal()
        return
    points = ring() if is_ring else bouquet()
    pitch = .24 if is_ring else .48
    still = args.still or not sys.stdout.isatty()
    started = time.perf_counter()
    try:
        if not still:
            sys.stdout.write('\x1b[?1049h\x1b[?25l\x1b[2J')
        while True:
            frame_started = time.perf_counter()
            angle = -.33 + (frame_started - started) * .66 if not still else -.33
            columns, rows = shutil.get_terminal_size((100, 44))
            width, height = min(132, columns - 1), min(56, rows - 1)
            if width < 30 or height < 15:
                frame = 'Make the terminal bigger.'
            else:
                frame = render(points, width, height, angle, pitch, is_ring)
            if still:
                print(frame)
                return
            sys.stdout.write('\x1b[H' + frame + '\x1b[J')
            sys.stdout.flush()
            time.sleep(max(0, .041 - (time.perf_counter() - frame_started)))
    except KeyboardInterrupt:
        pass
    finally:
        if not still:
            sys.stdout.write('\x1b[?25h\x1b[?1049l')
            sys.stdout.flush()


if __name__ == '__main__':
    main()
