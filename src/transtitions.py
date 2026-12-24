import math
import micropython
from time import sleep_ms, ticks_ms, ticks_diff, ticks_add
import urandom as random
from array import array

from hub75.driver import Hub75Driver


def _sleep_until(deadline_ms: int) -> None:
    remaining = ticks_diff(deadline_ms, ticks_ms())
    if remaining > 0:
        sleep_ms(remaining)


def check_pixel_equal(current: memoryview, upcoming: memoryview, row_bytes: int, x: int, y: int) -> bool:
    idx = row_bytes*y + x*3
    return (current[idx] == upcoming[idx] and
            current[idx + 1] == upcoming[idx + 1] and
            current[idx + 2] == upcoming[idx + 2])


@micropython.viper
def viper_slide_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, offset: int):
    row_bytes = width * 3
    for y in range(height):
        row_base = y * row_bytes
        for x in range(width):
            dst = row_base + x * 3
            if x + offset < width:
                src = row_base + (x + offset) * 3
                out_ptr[dst] = cur_ptr[src]
                out_ptr[dst + 1] = cur_ptr[src + 1]
                out_ptr[dst + 2] = cur_ptr[src + 2]
            else:
                src = row_base + (x - (width - offset)) * 3
                out_ptr[dst] = nxt_ptr[src]
                out_ptr[dst + 1] = nxt_ptr[src + 1]
                out_ptr[dst + 2] = nxt_ptr[src + 2]


@micropython.viper
def viper_diagonal_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, off_x: int, off_y: int):
    row_bytes = width * 3
    for y in range(height):
        row_base = y * row_bytes
        for x in range(width):
            dst = row_base + x * 3
            if x + off_x < width and y + off_y < height:
                src = (y + off_y) * row_bytes + (x + off_x) * 3
                out_ptr[dst] = cur_ptr[src]
                out_ptr[dst + 1] = cur_ptr[src + 1]
                out_ptr[dst + 2] = cur_ptr[src + 2]
            else:
                src_x = x - (width - off_x)
                src_y = y - (height - off_y)
                src = src_y * row_bytes + src_x * 3
                out_ptr[dst] = nxt_ptr[src]
                out_ptr[dst + 1] = nxt_ptr[src + 1]
                out_ptr[dst + 2] = nxt_ptr[src + 2]


@micropython.viper
def viper_split_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, offset: int):
    row_bytes = width * 3
    mid = height // 2
    for y in range(height):
        row_base = y * row_bytes
        for x in range(width):
            dst = row_base + x * 3
            if y < mid:
                if x + offset < width:
                    src = row_base + (x + offset) * 3
                    out_ptr[dst] = cur_ptr[src]
                    out_ptr[dst + 1] = cur_ptr[src + 1]
                    out_ptr[dst + 2] = cur_ptr[src + 2]
                else:
                    src = row_base + (x - (width - offset)) * 3
                    out_ptr[dst] = nxt_ptr[src]
                    out_ptr[dst + 1] = nxt_ptr[src + 1]
                    out_ptr[dst + 2] = nxt_ptr[src + 2]
            else:
                if x >= offset:
                    src = row_base + (x - offset) * 3
                    out_ptr[dst] = cur_ptr[src]
                    out_ptr[dst + 1] = cur_ptr[src + 1]
                    out_ptr[dst + 2] = cur_ptr[src + 2]
                else:
                    src = row_base + (x + (width - offset)) * 3
                    out_ptr[dst] = nxt_ptr[src]
                    out_ptr[dst + 1] = nxt_ptr[src + 1]
                    out_ptr[dst + 2] = nxt_ptr[src + 2]


@micropython.viper
def viper_checker_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, offset: int, tile: int):
    row_bytes = width * 3
    for y in range(height):
        row_base = y * row_bytes
        tile_y = y // tile
        for x in range(width):
            tile_x = x // tile
            dst = row_base + x * 3
            if ((tile_x + tile_y) & 1) == 0:
                if x + offset < width:
                    src = row_base + (x + offset) * 3
                    out_ptr[dst] = cur_ptr[src]
                    out_ptr[dst + 1] = cur_ptr[src + 1]
                    out_ptr[dst + 2] = cur_ptr[src + 2]
                else:
                    src = row_base + (x - (width - offset)) * 3
                    out_ptr[dst] = nxt_ptr[src]
                    out_ptr[dst + 1] = nxt_ptr[src + 1]
                    out_ptr[dst + 2] = nxt_ptr[src + 2]
            else:
                if x >= offset:
                    src = row_base + (x - offset) * 3
                    out_ptr[dst] = cur_ptr[src]
                    out_ptr[dst + 1] = cur_ptr[src + 1]
                    out_ptr[dst + 2] = cur_ptr[src + 2]
                else:
                    src = row_base + (x + (width - offset)) * 3
                    out_ptr[dst] = nxt_ptr[src]
                    out_ptr[dst + 1] = nxt_ptr[src + 1]
                    out_ptr[dst + 2] = nxt_ptr[src + 2]


@micropython.viper
def viper_bands_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, step: int, steps: int, band_height: int, band_stagger: int):
    row_bytes = width * 3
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
                out_ptr[dst] = cur_ptr[src]
                out_ptr[dst + 1] = cur_ptr[src + 1]
                out_ptr[dst + 2] = cur_ptr[src + 2]
            else:
                src = row_base + (x - (width - offset)) * 3
                out_ptr[dst] = nxt_ptr[src]
                out_ptr[dst + 1] = nxt_ptr[src + 1]
                out_ptr[dst + 2] = nxt_ptr[src + 2]


@micropython.viper
def viper_spiral_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, offset: int, ring_cutoff: int):
    row_bytes = width * 3
    for y in range(height):
        row_base = y * row_bytes
        for x in range(width):
            ring = x
            if y < ring:
                ring = y
            if (width - 1 - x) < ring:
                ring = width - 1 - x
            if (height - 1 - y) < ring:
                ring = height - 1 - y

            dst = row_base + x * 3
            if ring < ring_cutoff:
                if x + offset < width:
                    src = row_base + (x + offset) * 3
                    out_ptr[dst] = cur_ptr[src]
                    out_ptr[dst + 1] = cur_ptr[src + 1]
                    out_ptr[dst + 2] = cur_ptr[src + 2]
                else:
                    src = row_base + (x - (width - offset)) * 3
                    out_ptr[dst] = nxt_ptr[src]
                    out_ptr[dst + 1] = nxt_ptr[src + 1]
                    out_ptr[dst + 2] = nxt_ptr[src + 2]
            else:
                out_ptr[dst] = nxt_ptr[dst]
                out_ptr[dst + 1] = nxt_ptr[dst + 1]
                out_ptr[dst + 2] = nxt_ptr[dst + 2]


@micropython.viper
def viper_curtain_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, offset: int):
    row_bytes = width * 3
    mid = width // 2
    for y in range(height):
        row_base = y * row_bytes
        for x in range(width):
            dst = row_base + x * 3
            if x < mid:
                if x + offset < mid:
                    src = row_base + (x + offset) * 3
                    out_ptr[dst] = cur_ptr[src]
                    out_ptr[dst + 1] = cur_ptr[src + 1]
                    out_ptr[dst + 2] = cur_ptr[src + 2]
                else:
                    out_ptr[dst] = nxt_ptr[dst]
                    out_ptr[dst + 1] = nxt_ptr[dst + 1]
                    out_ptr[dst + 2] = nxt_ptr[dst + 2]
            else:
                if x >= mid + offset:
                    src = row_base + (x - offset) * 3
                    out_ptr[dst] = cur_ptr[src]
                    out_ptr[dst + 1] = cur_ptr[src + 1]
                    out_ptr[dst + 2] = cur_ptr[src + 2]
                else:
                    out_ptr[dst] = nxt_ptr[dst]
                    out_ptr[dst + 1] = nxt_ptr[dst + 1]
                    out_ptr[dst + 2] = nxt_ptr[dst + 2]


@micropython.viper
def viper_wave_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, step: int, steps: int, wave_period: int, wave_delay: int):
    row_bytes = width * 3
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
                out_ptr[dst] = cur_ptr[src]
                out_ptr[dst + 1] = cur_ptr[src + 1]
                out_ptr[dst + 2] = cur_ptr[src + 2]
            else:
                src = row_base + (x - (width - offset)) * 3
                out_ptr[dst] = nxt_ptr[src]
                out_ptr[dst + 1] = nxt_ptr[src + 1]
                out_ptr[dst + 2] = nxt_ptr[src + 2]


@micropython.viper
def viper_slice_frame(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int, slice_width: int, threshold: int, rank_ptr: ptr16):
    row_bytes = width * 3
    for y in range(height):
        row_base = y * row_bytes
        for x in range(width):
            slice_idx = x // slice_width
            dst = row_base + x * 3
            if int(rank_ptr[slice_idx]) < threshold:
                out_ptr[dst] = nxt_ptr[dst]
                out_ptr[dst + 1] = nxt_ptr[dst + 1]
                out_ptr[dst + 2] = nxt_ptr[dst + 2]
            else:
                out_ptr[dst] = cur_ptr[dst]
                out_ptr[dst + 1] = cur_ptr[dst + 1]
                out_ptr[dst + 2] = cur_ptr[dst + 2]


@micropython.viper
def viper_noise_init(out_ptr: ptr8, cur_ptr: ptr8, nxt_ptr: ptr8, width: int, height: int) -> int:
    row_bytes = width * 3
    unchanged = 0
    for y in range(height):
        row_base = y * row_bytes
        for x in range(width):
            idx = row_base + x * 3
            out_ptr[idx] = cur_ptr[idx]
            out_ptr[idx + 1] = cur_ptr[idx + 1]
            out_ptr[idx + 2] = cur_ptr[idx + 2]
            if (cur_ptr[idx] == nxt_ptr[idx] and
                    cur_ptr[idx + 1] == nxt_ptr[idx + 1] and
                    cur_ptr[idx + 2] == nxt_ptr[idx + 2]):
                unchanged += 1
    return unchanged


@micropython.viper
def viper_noise_set(out_ptr: ptr8, nxt_ptr: ptr8, idx: int):
    out_ptr[idx] = nxt_ptr[idx]
    out_ptr[idx + 1] = nxt_ptr[idx + 1]
    out_ptr[idx + 2] = nxt_ptr[idx + 2]


@micropython.native
def slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    deadline = ticks_ms()
    for step in range(1, steps + 1):
        offset = (width * step) // steps
        viper_slide_frame(out_ptr, cur_ptr, nxt_ptr, width, height, offset)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)


@micropython.native
def diagonal_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    deadline = ticks_ms()
    for step in range(1, steps + 1):
        off_x = (width * step) // steps
        off_y = (height * step) // steps
        viper_diagonal_frame(out_ptr, cur_ptr, nxt_ptr, width, height, off_x, off_y)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)


@micropython.native
def split_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    mid = height // 2
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    deadline = ticks_ms()
    for step in range(1, steps + 1):
        offset = (width * step) // steps
        viper_split_frame(out_ptr, cur_ptr, nxt_ptr, width, height, offset)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)


@micropython.native
def checker_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
    tile: int = 8,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    deadline = ticks_ms()
    for step in range(1, steps + 1):
        offset = (width * step) // steps
        viper_checker_frame(out_ptr, cur_ptr, nxt_ptr, width, height, offset, tile)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)


@micropython.native
def bands_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 25,
    band_height: int = 4,
    band_stagger: int = 2,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    band_count = (height + band_height - 1) // band_height
    total_steps = steps + (band_count - 1) * band_stagger
    if total_steps <= 0:
        total_steps = 1
    scaled_delay = (delay_ms * steps) // total_steps
    if scaled_delay <= 0:
        scaled_delay = 1

    deadline = ticks_ms()
    for step in range(1, total_steps + 1):
        viper_bands_frame(out_ptr, cur_ptr, nxt_ptr, width, height, step, steps, band_height, band_stagger)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, scaled_delay)
        _sleep_until(deadline)


@micropython.native
def spiral_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)

    output[:] = current

    total = width * height
    pixels_per_frame = max(1, total // max(1, steps))
    pixels_changed = 0

    deadline = ticks_ms()
    for idx in iter_spiral_offsets(width, height):
        out[idx] = nxt[idx]
        out[idx + 1] = nxt[idx + 1]
        out[idx + 2] = nxt[idx + 2]
        pixels_changed += 1

        if pixels_changed % pixels_per_frame == 0:
            driver.load_rgb888(output)
            driver.flip()
            deadline = ticks_add(deadline, delay_ms)
            _sleep_until(deadline)

    driver.load_rgb888(output)
    driver.flip()


@micropython.native
def curtain_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    mid = width // 2
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    deadline = ticks_ms()
    for step in range(1, steps + 1):
        offset = (mid * step) // steps
        viper_curtain_frame(out_ptr, cur_ptr, nxt_ptr, width, height, offset)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)


@micropython.native
def wave_slide_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 50,
    delay_ms: int = 20,
    wave_period: int = 8,
    wave_delay: int = 2,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    max_delay = max(0, (wave_period - 1) * wave_delay)
    total_steps = steps + max_delay

    deadline = ticks_ms()
    for step in range(1, total_steps + 1):
        viper_wave_frame(out_ptr, cur_ptr, nxt_ptr, width, height, step, steps, wave_period, wave_delay)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)


@micropython.native
def slice_shuffle_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 16,
    delay_ms: int = 80,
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

    rank_buf = array('h', rank)
    out_ptr = out
    cur_ptr = cur
    nxt_ptr = nxt

    deadline = ticks_ms()
    for step_index in range(1, steps + 1):
        threshold = (slice_count * step_index) // steps
        viper_slice_frame(out_ptr, cur_ptr, nxt_ptr, width, height, slice_width, threshold, rank_buf)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)

@micropython.viper
def viper_pixel_span_correct(out_ptr: ptr8, width: int, height: int, row_bytes: int,
                             source_ptr: ptr8, left_x: ptr16, right_x: ptr16,
                             left_u: ptr32, right_u: ptr32,
                             left_v: ptr32, right_v: ptr32,
                             left_z: ptr32, right_z: ptr32):

    max_x_bound = width - 1
    max_y_bound = height - 1

    for y in range(height):
        lx = int(left_x[y])
        rx = int(right_x[y])

        if lx > rx or rx < 0 or lx >= width:
            continue

        if lx < 0:
            lx = 0
        if rx >= width:
            rx = max_x_bound

        span_width = rx - lx
        if span_width <= 0:
            span_width = 1

        lu = int(left_u[y])
        ru = int(right_u[y])
        lv = int(left_v[y])
        rv = int(right_v[y])
        lz = int(left_z[y])
        rz = int(right_z[y])

        for x in range(lx, rx + 1):
            t = ((x - lx) << 8) // span_width

            u = lu + (((ru - lu) * t) >> 8)
            v = lv + (((rv - lv) * t) >> 8)
            z = lz + (((rz - lz) * t) >> 8)

            if z <= 0:
                z = 1

            # z>> 1 rounding bias
            tx = ((u << 8) + (z >> 1)) // z
            ty = ((v << 8) + (z >> 1)) // z

            # don't go out of bounds
            if tx < 0:
                tx = 0
            if tx >= width:
                tx = max_x_bound
            if ty < 0:
                ty = 0
            if ty >= height:
                ty = max_y_bound

            src_idx = (ty * width * 3) + (tx * 3)
            dst_idx = (y * row_bytes) + (x * 3)

            out_ptr[dst_idx] = source_ptr[src_idx]
            out_ptr[dst_idx + 1] = source_ptr[src_idx + 1]
            out_ptr[dst_idx + 2] = source_ptr[src_idx + 2]


@micropython.native
def draw_perspective_quad(out, width: int, height: int, row_bytes: int,
                          x0: int, y0: int, x1: int, y1: int, x2: int, y2: int, x3: int, y3: int,
                          z0: int, z1: int, z2: int, z3: int, source_buf,
                          left_x, right_x, left_u, right_u, left_v, right_v, left_z, right_z):

    for i in range(height):
        left_x[i] = width
        right_x[i] = -1

    w_scale = width << 16
    h_scale = height << 16

    u0 = 0
    v0 = 0
    u1 = w_scale // z1
    v1 = 0
    u2 = w_scale // z2
    v2 = h_scale // z2
    u3 = 0
    v3 = h_scale // z3

    iz0 = (1 << 24) // z0
    iz1 = (1 << 24) // z1
    iz2 = (1 << 24) // z2
    iz3 = (1 << 24) // z3

    def trace_perspective_edge(xa, ya, xb, yb, ua, va, za, ub, vb, zb):
        if ya == yb:
            return
        if ya > yb:
            xa, ya, xb, yb = xb, yb, xa, ya
            ua, va, za, ub, vb, zb = ub, vb, zb, ua, va, za

        dy = yb - ya
        dx = xb - xa
        du = ub - ua
        dv = vb - va
        dz = zb - za

        for y in range(ya, yb + 1):
            if 0 <= y < height:
                step = ((y - ya) << 8) // dy
                cur_x = xa + ((y - ya) * dx) // dy
                cur_u = ua + ((du * step) >> 8)
                cur_v = va + ((dv * step) >> 8)
                cur_z = za + ((dz * step) >> 8)

                if cur_x < left_x[y]:
                    left_x[y] = cur_x
                    left_u[y] = cur_u
                    left_v[y] = cur_v
                    left_z[y] = cur_z
                if cur_x > right_x[y]:
                    right_x[y] = cur_x
                    right_u[y] = cur_u
                    right_v[y] = cur_v
                    right_z[y] = cur_z

    trace_perspective_edge(x0, y0, x1, y1, u0, v0, iz0, u1, v1, iz1)
    trace_perspective_edge(x1, y1, x2, y2, u1, v1, iz1, u2, v2, iz2)
    trace_perspective_edge(x2, y2, x3, y3, u2, v2, iz2, u3, v3, iz3)
    trace_perspective_edge(x3, y3, x0, y0, u3, v3, iz3, u0, v0, iz0)

    viper_pixel_span_correct(out, width, height, row_bytes, source_buf,
                             left_x, right_x, left_u, right_u, left_v, right_v, left_z, right_z)


@micropython.viper
def zero_canvas_viper(out_ptr: ptr8, size: int):
    for i in range(size):
        out_ptr[i] = 0


@micropython.native
def cube_transition(
    driver, current: bytearray, upcoming: bytearray, output: bytearray,
    width: int, height: int, steps: int = 30, delay_ms: int = 40,
):
    out = memoryview(output)
    row_bytes = width * 3

    z_offset = 3.0
    focal_length = z_offset - 1.0
    min_scale = 0.7

    cube_vertices = [
        [-1, -1, -1], [1, -1, -1], [1,  1, -1], [-1,  1, -1],
        [-1, -1,  1], [1, -1,  1], [1,  1,  1], [-1,  1,  1]
    ]

    proj_coords = array('h', [0] * 16)
    proj_depths = array('i', [0] * 8)

    left_x_buf = array('h', [0] * height)
    right_x_buf = array('h', [0] * height)

    left_u = array('i', [0] * height)
    right_u = array('i', [0] * height)
    left_v = array('i', [0] * height)
    right_v = array('i', [0] * height)
    left_z = array('i', [0] * height)
    right_z = array('i', [0] * height)

    cos_fn = math.cos
    sin_fn = math.sin
    pi_half = math.pi / 2
    half_w = width / 2
    half_h = height / 2

    import gc
    gc.collect()

    deadline = ticks_ms()
    for step in range(steps + 1):
        if step == 0:
            output[:] = current
            driver.load_rgb888(output)
            driver.flip()
            deadline = ticks_add(deadline, delay_ms)
            _sleep_until(deadline)
            continue
        elif step == steps:
            output[:] = upcoming
            driver.load_rgb888(output)
            driver.flip()
            deadline = ticks_add(deadline, delay_ms)
            _sleep_until(deadline)
            continue

        angle = pi_half * (step / steps)

        cos_a = cos_fn(angle)
        sin_a = sin_fn(angle)
        zoom = 1.0 - (1.0 - min_scale) * sin_fn(2.0 * angle)
        zoom_focal = focal_length * zoom

        v_idx = 0
        for i in range(8):
            vertex = cube_vertices[i]
            x = vertex[0]
            y = vertex[1]
            z = vertex[2]

            rx = x * cos_a + z * sin_a
            ry = y
            rz = -x * sin_a + z * cos_a + z_offset

            sz = zoom_focal / rz

            proj_coords[v_idx] = int(round(half_w + (rx * sz * half_w)))
            proj_coords[v_idx + 1] = int(round(half_h + (ry * sz * half_h)))
            proj_depths[i] = int(rz * 256.0)
            v_idx += 2

        zero_canvas_viper(out, len(out))

        if step < (steps // 2):
            draw_perspective_quad(out, width, height, row_bytes,
                                  proj_coords[2],  proj_coords[3],
                                  proj_coords[10], proj_coords[11],
                                  proj_coords[12], proj_coords[13],
                                  proj_coords[4],  proj_coords[5],
                                  proj_depths[1],  proj_depths[5], proj_depths[6], proj_depths[2],
                                  upcoming, left_x_buf, right_x_buf,
                                  left_u, right_u, left_v, right_v, left_z, right_z)

            draw_perspective_quad(out, width, height, row_bytes,
                                  proj_coords[0], proj_coords[1],
                                  proj_coords[2], proj_coords[3],
                                  proj_coords[4], proj_coords[5],
                                  proj_coords[6], proj_coords[7],
                                  proj_depths[0], proj_depths[1], proj_depths[2], proj_depths[3],
                                  current, left_x_buf, right_x_buf,
                                  left_u, right_u, left_v, right_v, left_z, right_z)
        else:
            draw_perspective_quad(out, width, height, row_bytes,
                                  proj_coords[0], proj_coords[1],
                                  proj_coords[2], proj_coords[3],
                                  proj_coords[4], proj_coords[5],
                                  proj_coords[6], proj_coords[7],
                                  proj_depths[0], proj_depths[1], proj_depths[2], proj_depths[3],
                                  current, left_x_buf, right_x_buf,
                                  left_u, right_u, left_v, right_v, left_z, right_z)

            draw_perspective_quad(out, width, height, row_bytes,
                                  proj_coords[2],  proj_coords[3],
                                  proj_coords[10], proj_coords[11],
                                  proj_coords[12], proj_coords[13],
                                  proj_coords[4],  proj_coords[5],
                                  proj_depths[1],  proj_depths[5], proj_depths[6], proj_depths[2],
                                  upcoming, left_x_buf, right_x_buf,
                                  left_u, right_u, left_v, right_v, left_z, right_z)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)


def iter_pixels(width: int, height: int, seed: int):
    total = width * height
    step = ((seed << 1) | 1) % total
    idx = seed % total
    for _ in range(total):
        x = idx % width
        y = idx // width
        yield x, y
        idx = (idx + step) % total


def iter_spiral_offsets(width: int, height: int):
    left = 0
    right = width - 1
    top = 0
    bottom = height - 1

    while left <= right and top <= bottom:
        for x in range(left, right + 1):
            yield (top * width + x) * 3
        top += 1

        for y in range(top, bottom + 1):
            yield (y * width + right) * 3
        right -= 1

        if top <= bottom:
            for x in range(right, left - 1, -1):
                yield (bottom * width + x) * 3
            bottom -= 1

        if left <= right:
            for y in range(bottom, top - 1, -1):
                yield (y * width + left) * 3
            left += 1


@micropython.native
def noise_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
):
    cur = memoryview(current)
    nxt = memoryview(upcoming)
    out = memoryview(output)
    row_bytes = width * 3

    unchanged_pixels = viper_noise_init(out, cur, nxt, width, height)

    total = width * height
    pixels_per_frame = max(1, (total - unchanged_pixels) // max(1, steps))
    pixels_changed = 0
    seed = random.getrandbits(16)

    deadline = ticks_ms()
    for x, y in iter_pixels(width, height, seed):
        if check_pixel_equal(out, nxt, row_bytes, x, y):
            continue
        idx = row_bytes * y + x * 3
        viper_noise_set(out, nxt, idx)
        pixels_changed += 1

        if pixels_changed % pixels_per_frame == 0:
            driver.load_rgb888(output)
            driver.flip()
            deadline = ticks_add(deadline, delay_ms)
            _sleep_until(deadline)

        if pixels_changed + unchanged_pixels >= total:
            break

    driver.load_rgb888(output)
    driver.flip()


@micropython.viper
def viper_fade_frame(out_ptr: ptr8, cur_ptr: ptr8, size: int, scale: int):
    for i in range(size):
        out_ptr[i] = (int(cur_ptr[i]) * scale) >> 8


@micropython.native
def fade_transition(
    driver: Hub75Driver,
    current: bytearray,
    upcoming: bytearray,
    output: bytearray,
    width: int,
    height: int,
    steps: int = 64,
    delay_ms: int = 20,
    pause_ms: int = 1500,
):
    cur = memoryview(current)
    out = memoryview(output)
    size = width * height * 3

    deadline = ticks_ms()
    for step in range(1, steps + 1):
        scale = 256 - (256 * step) // steps
        if scale < 0:
            scale = 0
        viper_fade_frame(out, cur, size, scale)

        driver.load_rgb888(output)
        driver.flip()
        deadline = ticks_add(deadline, delay_ms)
        _sleep_until(deadline)

    if pause_ms > 0:
        sleep_ms(pause_ms)


TRANSITIONS = {
    "fade": fade_transition,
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
    "noise": noise_transition
}