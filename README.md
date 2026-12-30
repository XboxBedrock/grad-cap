
# grad-cap
<p align="center">
  <img src="assets/cap.jpg" alt="Me with the cap" width="480"><br>
  <em>Me with the cap!</em>
</p>

## Introduction

To those familiar with the oddities of high school in the USA, you may know of the timeless tradition of decorating graduation caps. I, however, am bad at art. In contrast, I happen to be fairly good at electronics, so I decided to make an 'electronic' graduation cap. Using an LED matrix, I devised a graduation cap that can display an arbitrary slideshow of images with cool transitions!

## Hardware

The hardware is fairly simple, and consists of three main parts:

- A [64x64 P2.5 RGB LED matrix](https://www.amazon.com/dp/B0BRBDBC8Q) with a HUB75 connector. P2.5 means the pixels are 2.5mm apart, making the panel 16cm on each side, which fits nicely on top of a graduation cap.
- A Raspberry Pi Pico W, which stores the images and drives the matrix.
- A USB-C breakout board, which supplies 5V to the matrix and the Pico.

<p align="center">
  <img src="assets/wiring.jpg" alt="The back of the LED matrix, with the Pico W and USB-C breakout wired up" width="400"><br>
  <em>The electronics, tucked into the back of the matrix (with my original wiring)</em>
</p>

Conveniently, the plastic frame on the back of the matrix is deep enough to hold all the electronics, so everything sits hidden between the panel and the cap. A ribbon cable connects the matrix's input (`JIN`) to the Pico using jumper wires, rather haphazardly unfortunately.

The matrix is wired to the Pico as follows:

| Matrix | Pico |
|---|---|
| R1, G1, B1 | GP2, GP3, GP4 |
| R2, G2, B2 | GP5, GP6, GP7 |
| A, B, C, D, E | GP16, GP17, GP18, GP19, GP20 |
| CLK | GP11 |
| LAT | GP12 |
| OE | GP13 |
| GND | GND |

I originally had the colour and address wires spread across different pins, as seen in the photo above. However, the driver I ended up using needs each group of pins to be consecutive, so I had to rewire it.

To mount it, I cut open the lining inside the cap, poked holes through the board, and secured the LED matrix with some screws. Two cables run through into the cap: a USB-C cable for power, and a micro USB cable to the Pico for programming.

<p align="center">
  <img src="assets/matrix.jpg" alt="The LED matrix mounted on top of the cap" width="300">
  <img src="assets/inside.jpg" alt="The inside of the cap, showing the two cables" width="300"><br>
  <em>The matrix mounted on the cap, with the cables on the inside</em>
</p>

## Software

The software is written in MicroPython and is, at its core, a slideshow. On boot, the Pico reads `images.json`, which lists every image, GIF, and scrolling banner, along with how long to show each one and which transition to play when it ends.

Since decoding PNGs and GIFs on the Pico would be slow, I convert everything on my computer beforehand using small Python scripts. These turn each image into raw RGB bytes that can be read straight from flash into memory. Only the frame being shown and a preview of the next image are loaded at any given time, as the full set of images would never fit in RAM.

Actually driving the LED matrix is handled by the excellent [pi-pico-hub75-driver](https://github.com/dgrantpete/pi-pico-hub75-driver), which uses the Pico's PIO and DMA to refresh the display in the background. This leaves the CPU free to do the fun part: the transitions!

There are 12 of these, ranging from a simple slide to a rotating 3D cube. Most of them combine the current and next image pixel by pixel into a third buffer, which is then sent to the display. Doing this in normal Python would be far too slow, so the heaviest loops are written in viper, which compiles to native machine code.

## Additional Media

<p align="center">
  <img src="assets/cube.gif" alt="The cap rotating from the CMU logo to a grizzly bear using the cube transition" width="360"><br>
  <em>The 3D cube transition in action</em>
</p>

<p align="center">
  <img src="assets/fireworks.jpg" alt="Me holding the cap at sunset while it shows Class of 2026 with fireworks" width="260">
  <img src="assets/portrait.jpg" alt="The cap showing a photo of my face" width="260">
  <img src="assets/socials.jpg" alt="The cap showing my GitHub and Instagram usernames" width="260"><br>
  <em>The animated fireworks at sunset, a photo of me, and my socials</em>
</p>

## Thoughts

While doing this project, I realised I made a huge mistake by writing it in Python. I hit significant RAM and flash bottlenecks due to micropython overhead and having to store all the Python bytecode in memory and on the disk. This created a fairly restrictive upper limit on how many images I could store.

Additionally, I spent a lot of time hyperoptimising the micropython code using viper and a lot of things that not only increased the final memory usage (as native code is often larger than bytecode), but wasted a lot of time for what would be a simple task in C or Rust.

All of these issues would likely have been avoided had I used a proper systems language like C, C++, or Rust, which I would suggest anyone attempting a similar project do.

## How to run

You need a Raspberry Pi Pico or Pico W running MicroPython 1.23 or newer, plus `make` and Python 3 on your computer.

1. Install the tools:

   ```sh
   pip install mpy-cross mpremote numpy pillow
   ```

2. Plug in the Pico, then compile, upload and start the slideshow:

   ```sh
   make
   ```

The slideshow also starts by itself whenever the Pico powers on.

| Command | What it does |
|---|---|
| `make` | Compile, upload and reset the board |
| `make test` | Compile, upload and run with output in your terminal |
| `make compile` | Compile `src/` into `out/` |
| `make upload` | Compile and upload without restarting |
| `make clean` | Delete `out/` |

### Adding images

1. Put the file in `images/`. The size depends on its `type` in `images.json`:
   - `image` and `gif`: exactly 64x64
   - `scroll`: 64 pixels tall and any width 64+
2. Convert it to a `.bin` file in `binaries/`:

   ```sh
   make image scotty.png
   make gif nyan-cat.gif
   ```

3. Add it to `images.json`. `file` is the name without the extension, and times are in milliseconds:

   ```json
   [
       { "type": "image", "file": "scotty", "frame_time": 30000, "transition": "noise" },
       { "type": "gif", "file": "nyan-cat", "frame_delay": 90, "frame_count": 6, "repeat": 12, "transition": "slide" },
       { "type": "scroll", "file": "work", "scroll_speed": 50, "transition": "slide" }
   ]
   ```

   `frame_count` must match the number of frames in the GIF. It should also be known that the units of `scroll_speed` are in pixels per second.

4. Run `make` again.

`transition` is optional and plays when that image ends. Choose from `fade`, `slide`, `diagonal`, `split`, `checker`, `bands`, `spiral`, `curtain`, `wave`, `slice`, `cube` or `noise`.

### Editor autocomplete (optional)

```sh
pip install -U micropython-rp2-pico_w-stubs --target ./typings --no-user
```

## License

Copyright (C) 2026 Sushrut Pola

The code in this repository is licensed under the GNU General Public License, version 3 or (at your option) any later version. See [LICENSE](LICENSE). It comes with no warranty.

Exceptions:

- `lib/` is [pi-pico-hub75-driver](https://github.com/dgrantpete/pi-pico-hub75-driver) by Grant Peterson, under the MIT License. See [lib/LICENSE](lib/LICENSE).
- `images/` and `binaries/` are not covered by the GPL. They include logos, characters and other artwork that belong to their respective owners.