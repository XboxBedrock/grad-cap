import math
from time import sleep_ms
from urandom import random

from hub75.driver import Hub75Driver


def copy_pixel(
    output: memoryview,
    upcoming: memoryview,
    row_bytes: int,
    x: int,
    y: int
):
    src = row_bytes*y + x*3
    output[src] = upcoming[src]
    output[src + 1] = upcoming[src + 1]
    output[src + 2] = upcoming[src + 2]

def check_pixel_equal(current: memoryview, upcoming: memoryview, row_bytes: int, x: int, y: int) -> bool:
    idx = row_bytes*y + x*3
    return (current[idx] == upcoming[idx] and
            current[idx + 1] == upcoming[idx + 1] and
            current[idx + 2] == upcoming[idx + 2])


def slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3

    for step in range(1, steps + 1):
        offset = (width * step) // steps
        for y in range(height):
            row_base = y * row_bytes
            for x in range(width):
                dst = row_base + x * 3
                if x + offset < width:
                    src = row_base + (x + offset) * 3
                    out[dst] = cur[src]
                    out[dst + 1] = cur[src + 1]
                    out[dst + 2] = cur[src + 2]
                else:
                    next_x = x - (width - offset)
                    src = row_base + next_x * 3
                    out[dst] = nxt[src]
                    out[dst + 1] = nxt[src + 1]
                    out[dst + 2] = nxt[src + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def diagonal_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3

    for step in range(1, steps + 1):
        off_x = (width * step) // steps
        off_y = (height * step) // steps
        for y in range(height):
            row_base = y * row_bytes
            for x in range(width):
                dst = row_base + x * 3
                if x + off_x < width and y + off_y < height:
                    src = (y + off_y) * row_bytes + (x + off_x) * 3
                    out[dst] = cur[src]
                    out[dst + 1] = cur[src + 1]
                    out[dst + 2] = cur[src + 2]
                else:
                    src_x = x - (width - off_x)
                    src_y = y - (height - off_y)
                    src = src_y * row_bytes + src_x * 3
                    out[dst] = nxt[src]
                    out[dst + 1] = nxt[src + 1]
                    out[dst + 2] = nxt[src + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def split_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    mid = height // 2

    for step in range(1, steps + 1):
        offset = (width * step) // steps
        for y in range(height):
            row_base = y * row_bytes
            for x in range(width):
                dst = row_base + x * 3
                if y < mid:
                    if x + offset < width:
                        src = row_base + (x + offset) * 3
                        out[dst] = cur[src]
                        out[dst + 1] = cur[src + 1]
                        out[dst + 2] = cur[src + 2]
                    else:
                        src = row_base + (x - (width - offset)) * 3
                        out[dst] = nxt[src]
                        out[dst + 1] = nxt[src + 1]
                        out[dst + 2] = nxt[src + 2]
                else:
                    if x >= offset:
                        src = row_base + (x - offset) * 3
                        out[dst] = cur[src]
                        out[dst + 1] = cur[src + 1]
                        out[dst + 2] = cur[src + 2]
                    else:
                        src = row_base + (x + (width - offset)) * 3
                        out[dst] = nxt[src]
                        out[dst + 1] = nxt[src + 1]
                        out[dst + 2] = nxt[src + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def checker_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
    tile: int = 8,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3

    for step in range(1, steps + 1):
        offset = (width * step) // steps
        for y in range(height):
            row_base = y * row_bytes
            tile_y = y // tile
            for x in range(width):
                tile_x = x // tile
                dst = row_base + x * 3
                if (tile_x + tile_y) % 2 == 0:
                    if x + offset < width:
                        src = row_base + (x + offset) * 3
                        out[dst] = cur[src]
                        out[dst + 1] = cur[src + 1]
                        out[dst + 2] = cur[src + 2]
                    else:
                        src = row_base + (x - (width - offset)) * 3
                        out[dst] = nxt[src]
                        out[dst + 1] = nxt[src + 1]
                        out[dst + 2] = nxt[src + 2]
                else:
                    if x >= offset:
                        src = row_base + (x - offset) * 3
                        out[dst] = cur[src]
                        out[dst + 1] = cur[src + 1]
                        out[dst + 2] = cur[src + 2]
                    else:
                        src = row_base + (x + (width - offset)) * 3
                        out[dst] = nxt[src]
                        out[dst + 1] = nxt[src + 1]
                        out[dst + 2] = nxt[src + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def bands_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
    band_height: int = 4,
    band_stagger: int = 2,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3

    for step in range(1, steps + 1):
        for y in range(height):
            band_index = y // band_height
            local_step = step - band_index * band_stagger
            if local_step <= 0:
                offset = 0
            else:
                if local_step > steps:
                    local_step = steps
                offset = (width * local_step) // steps

            row_base = y * row_bytes
            for x in range(width):
                dst = row_base + x * 3
                if x + offset < width:
                    src = row_base + (x + offset) * 3
                    out[dst] = cur[src]
                    out[dst + 1] = cur[src + 1]
                    out[dst + 2] = cur[src + 2]
                else:
                    src = row_base + (x - (width - offset)) * 3
                    out[dst] = nxt[src]
                    out[dst + 1] = nxt[src + 1]
                    out[dst + 2] = nxt[src + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def spiral_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    max_ring = min(width, height) // 2

    for step in range(1, steps + 1):
        ring_cutoff = (max_ring * step) // steps
        offset = (width * step) // steps
        for y in range(height):
            row_base = y * row_bytes
            for x in range(width):
                ring = x
                if y < ring:
                    ring = y
                if width - 1 - x < ring:
                    ring = width - 1 - x
                if height - 1 - y < ring:
                    ring = height - 1 - y

                dst = row_base + x * 3
                if ring < ring_cutoff:
                    if x + offset < width:
                        src = row_base + (x + offset) * 3
                        out[dst] = cur[src]
                        out[dst + 1] = cur[src + 1]
                        out[dst + 2] = cur[src + 2]
                    else:
                        src = row_base + (x - (width - offset)) * 3
                        out[dst] = nxt[src]
                        out[dst + 1] = nxt[src + 1]
                        out[dst + 2] = nxt[src + 2]
                else:
                    out[dst] = nxt[dst]
                    out[dst + 1] = nxt[dst + 1]
                    out[dst + 2] = nxt[dst + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def curtain_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    mid = width // 2

    for step in range(1, steps + 1):
        offset = (mid * step) // steps
        for y in range(height):
            row_base = y * row_bytes
            for x in range(width):
                dst = row_base + x * 3
                if x < mid:
                    if x + offset < mid:
                        src = row_base + (x + offset) * 3
                        out[dst] = cur[src]
                        out[dst + 1] = cur[src + 1]
                        out[dst + 2] = cur[src + 2]
                    else:
                        out[dst] = nxt[dst]
                        out[dst + 1] = nxt[dst + 1]
                        out[dst + 2] = nxt[dst + 2]
                else:
                    if x >= mid + offset:
                        src = row_base + (x - offset) * 3
                        out[dst] = cur[src]
                        out[dst + 1] = cur[src + 1]
                        out[dst + 2] = cur[src + 2]
                    else:
                        out[dst] = nxt[dst]
                        out[dst + 1] = nxt[dst + 1]
                        out[dst + 2] = nxt[dst + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def wave_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
    wave_period: int = 8,
    wave_delay: int = 2,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3

    for step in range(1, steps + 1):
        for y in range(height):
            local_step = step - (y % wave_period) * wave_delay
            if local_step <= 0:
                offset = 0
            else:
                if local_step > steps:
                    local_step = steps
                offset = (width * local_step) // steps

            row_base = y * row_bytes
            for x in range(width):
                dst = row_base + x * 3
                if x + offset < width:
                    src = row_base + (x + offset) * 3
                    out[dst] = cur[src]
                    out[dst + 1] = cur[src + 1]
                    out[dst + 2] = cur[src + 2]
                else:
                    src = row_base + (x - (width - offset)) * 3
                    out[dst] = nxt[src]
                    out[dst + 1] = nxt[src + 1]
                    out[dst + 2] = nxt[src + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def slice_shuffle_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
    slice_width: int = 4,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    slice_count = max(1, width // slice_width)
    order = [0] * slice_count
    rank = [0] * slice_count
    seed = random.getrandbits(16)
    step = ((seed << 1) | 1) % slice_count
    idx = seed % slice_count
    for i in range(slice_count):
        order[i] = idx
        idx = (idx + step) % slice_count
    for i in range(slice_count):
        rank[order[i]] = i

    for step_index in range(1, steps + 1):
        threshold = (slice_count * step_index) // steps
        for y in range(height):
            row_base = y * row_bytes
            for x in range(width):
                slice_idx = x // slice_width
                dst = row_base + x * 3
                if rank[slice_idx] < threshold:
                    out[dst] = nxt[dst]
                    out[dst + 1] = nxt[dst + 1]
                    out[dst + 2] = nxt[dst + 2]
                else:
                    out[dst] = cur[dst]
                    out[dst + 1] = cur[dst + 1]
                    out[dst + 2] = cur[dst + 2]

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)

def project_vertex(
    x: float,
    y: float,
    z: float,
    focal_length: float,
    width: int,
    height: int,
) -> tuple[int, int] | None:
    if z <= 0.0:
        return None

    px = (x / z) * focal_length
    py = (y / z) * focal_length
    sx = int((px + 1.0) * (width - 1) * 0.5)
    sy = int((py + 1.0) * (height - 1) * 0.5)
    return sx, sy


def cube_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 40,
    delay_ms: int = 10,
):
    out = memoryview(output)
    row_bytes = width * 3

    z_offset = 3.0
    focal_length = max(0.5, z_offset - 1.0)
    min_scale = 0.7

    cube_vertices = [
        [-1, -1, -1],  # 0
        [ 1, -1, -1],  # 1
        [ 1,  1, -1],  # 2
        [-1,  1, -1],  # 3
        [-1, -1,  1],  # 4
        [ 1, -1,  1],  # 5
        [ 1,  1,  1],  # 6
        [-1,  1,  1]   # 7
    ]

    for step in range(steps + 1):

        angle = (math.pi / 2) * (step / steps)
        cos_a = math.cos(angle)
        sin_a = math.sin(angle)
        zoom = 1.0 - (1.0 - min_scale) * math.sin(2.0 * angle)
        zoom_focal = focal_length * zoom

        # Rotate cube vertices around Y axis

        projected = []
        for x, y, z in cube_vertices:
            rx = x * cos_a + z * sin_a
            ry = y
            rz = -x * sin_a + z * cos_a + z_offset

            projected.append(project_vertex(rx, ry, rz, zoom_focal, width, height))

        for i in range(len(out)):
            out[i] = 0

        # Draw projected vertices as white dots
        for point in projected:
            if point is None:
                continue
            px, py = point
            if 0 <= px < width and 0 <= py < height:
                idx = py * row_bytes + px * 3
                out[idx] = 0xFF
                out[idx + 1] = 0xFF
                out[idx + 2] = 0xFF

        driver.load_rgb888(output)
        driver.flip()
        sleep_ms(delay_ms)






# TODO: this is interesting 
def iter_pixels(width: int, height: int, seed: int):
    total = width * height
    step = ((seed << 1) | 1) % total
    idx = seed % total
    for _ in range(total):
        x = idx % width
        y = idx // width
        yield x, y
        idx = (idx + step) % total

def noise_transtition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 15,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3

    unchanged_pixels = 0
    for y in range(height):
        for x in range(width):
            copy_pixel(out, cur, row_bytes, x, y)
            if check_pixel_equal(cur, nxt, row_bytes, x, y):
                unchanged_pixels += 1
    
    total = width * height
    pixels_per_frame = max(1, (total - unchanged_pixels) // max(1, steps))
    pixels_changed = 0
    seed = random.getrandbits(16)

    for x, y in iter_pixels(width, height, seed):
        if check_pixel_equal(out, nxt, row_bytes, x, y):
            continue
        copy_pixel(out, nxt, row_bytes, x, y)
        pixels_changed += 1

        if pixels_changed % pixels_per_frame == 0:
            driver.load_rgb888(output)
            driver.flip()
            sleep_ms(delay_ms)

        if pixels_changed + unchanged_pixels >= total:
            break

    driver.load_rgb888(output)
    driver.flip()



TRANSITIONS = {
    "slide": slide_transition,
    "diagonal": diagonal_slide_transition,
    "split": split_slide_transition,
    "checker": checker_slide_transition,
    "bands": bands_slide_transition,
    "spiral": spiral_slide_transition,
    "curtain": curtain_slide_transition,
    "wave": wave_slide_transition,
    "slice": slice_shuffle_transition,
    "cube": cube_transition,
    "noise": noise_transtition
}


