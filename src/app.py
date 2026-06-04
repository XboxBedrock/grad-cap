transition_buffer = bytearray(64*64*3)
buffer_1 = bytearray(64*64*3)
buffer_2 = bytearray(64*64*3)

def bit_length(n: int) -> int:
    length = 0
    while n > 0:
        n >>= 1
        length += 1
    return length

# Global driver
driver = None

# CONFIGURATION

WIDTH = 64
HEIGHT = 64

# GPIO configuration copied from RGBMatrix(...)
# rgb_pins: GP2, GP3, GP4, GP5, GP8, GP9  -> base data pin = 2
# clock_pin: GP11, latch_pin: GP12        -> base clock pin = 11
# output_enable_pin: GP13                 -> OE = 13
# addr_pins: GP10, GP16, GP18, GP20, GP22 -> base address pin = 10
# First GPIO pin index for pixel data (R1)
# Requires 6 contiguous pins for R1, G1, B1, R2, G2, B2
BASE_DATA_PIN = 2

# First GPIO pin index for clock and latch (CLK)
# Requires 2 contiguous pins for CLK and LAT
BASE_CLOCK_PIN = 11

# GPIO pin index for output enable (OE)
OUTPUT_ENABLE_PIN = 13

# First GPIO pin index for address lines (A)
# Requires contiguous pins for each address line
# This setup expects 5 address pins starting at GPIO 10
BASE_ADDRESS_PIN = 16

# Speed of the data sent to the panel
# Different panels have different maximum speeds, this value can be adjusted as needed
# Artifacting will occur if the speed is too high
DATA_FREQUENCY = 20_000_000

# Adjustable parameters to control effects
SPIN_SPEED = 7
WARP_AMOUNT = 12

def _init():
    global driver
    if driver is not None:
        return

    print("Initializing driver...")
    driver = Hub75Driver(
        row_addressing=row_addressing.Binary(
            base_pin=Pin(BASE_ADDRESS_PIN),
            bit_count=bit_length(HEIGHT // 2 - 1)
        ),
        shift_register_depth=WIDTH,
        base_data_pin=Pin(BASE_DATA_PIN),
        base_clock_pin=Pin(BASE_CLOCK_PIN),
        output_enable_pin=Pin(OUTPUT_ENABLE_PIN),
        data_frequency=DATA_FREQUENCY
    )
    print("Ready!")

import networking

from hub75 import Hub75Driver, row_addressing, gamma as gamma_module
from machine import Pin
_init()

from transtitions import TRANSITIONS

import gc
from time import sleep_ms, ticks_ms, ticks_diff, ticks_add

import ujson

from image import Slideshow

net_config = None
try:
    with open("config.json", "r") as f:
        net_config = ujson.load(f)
except OSError as e:
    print("config.json read failed:", e)

networking.start(net_config)





def brightness(value: float | None = None):
    """Get or set display brightness (0.0 - 1.0)."""
    if driver is None:
        print("Driver not initialized. Start an effect first.")
        return
    if value is None:
        print(f"Brightness: {driver.brightness}")
    else:
        actual = driver.set_brightness(value)
        print(f"Brightness set to {actual}")

def blanking_time(nanoseconds: int | None = None):
    """Get or set blanking time in nanoseconds."""
    if driver is None:
        print("Driver not initialized. Start an effect first.")
        return
    if nanoseconds is None:
        print(f"Blanking time: {driver.blanking_time} ns")
    else:
        actual = driver.set_blanking_time(nanoseconds)
        print(f"Blanking time set to {actual} ns")

def gamma(value: gamma_module.SRGB | gamma_module.Power | None = ...): # type: ignore
    """Get or set display gamma correction (default SRGB).

    Usage:
        gamma()                        -- print current setting
        gamma(gamma_module.SRGB())     -- sRGB with linear region (default)
        gamma(gamma_module.Power(2.2)) -- simple power function
        gamma(None)                    -- no gamma correction
    """
    if driver is None:
        print("Driver not initialized. Start an effect first.")
        return
    if value is ...:
        current = driver.gamma
        if current is None:
            print("Gamma: None (no correction)")
        elif isinstance(current, gamma_module.SRGB):
            print("Gamma: SRGB")
        elif isinstance(current, gamma_module.Power):
            print(f"Gamma: Power({current.value})")
    else:
        driver.set_gamma(value)
        if value is None:
            print("Gamma set to None (no correction)")
        elif isinstance(value, gamma_module.SRGB):
            print("Gamma set to SRGB")
        elif isinstance(value, gamma_module.Power):
            print(f"Gamma set to Power({value.value})")

def refresh_rate(target_refresh_rate: float | None = None):
    """Get current refresh rate, or set a target refresh rate in Hz."""
    if driver is None:
        print("Driver not initialized. Start an effect first.")
        return
    if target_refresh_rate is None:
        print(f"Refresh rate: {driver.refresh_rate:.1f} Hz")
    else:
        actual = driver.set_target_refresh_rate(target_refresh_rate)
        print(f"Refresh rate set to {actual:.1f} Hz")

gamma(gamma_module.Power(2.2))
assert driver is not None

print(gc.mem_free(), "bytes free before loading images")

with  open("images.json", "r") as f:
    config = ujson.load(f)

ss = Slideshow(config, buffer_1, buffer_2)

gc.collect()

print(gc.mem_free(), "bytes free before loading images")

last_tick = ticks_ms()
last_image_path = None
next_frame_ms = ticks_ms()

while True:
    now = ticks_ms()
    dt_ms = ticks_diff(now, last_tick)
    last_tick = now

    image = ss.next(dt_ms)
    image_path = getattr(image, "path", None)

    net = False
    if image_path and image_path != last_image_path:
        print("Now showing:", image_path)
        last_image_path = image_path
        next_frame_ms = ticks_ms()
        net = True

    driver.load_rgb888(ss.working_buffer)
    driver.flip()

    if net:
        networking.send_image(image_path)
    
    frame_delay = image.frame_time if image.frame_time > 0 else 10
    next_frame_ms = ticks_add(next_frame_ms, frame_delay)
    remaining = ticks_diff(next_frame_ms, ticks_ms())
    if remaining > 0:
        sleep_ms(remaining)

    transition = getattr(image, "transition", None)
    if transition and ss.upcoming is not None and ss.current is None:
        effect = TRANSITIONS.get(transition)
        if effect is not None:
            effect(
                driver,
                ss.working_buffer,
                ss.upcoming_buffer,
                transition_buffer,
                WIDTH,
                HEIGHT,
            )
            next_frame_ms = ticks_ms()
