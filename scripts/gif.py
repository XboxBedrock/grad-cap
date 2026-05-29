import numpy as np
from PIL import Image, ImageSequence
import sys
from pathlib import Path


#cli argument
imageName = sys.argv[1]

filePath = Path(__file__).parent.parent / "images"
filePath.mkdir(exist_ok=True)

img = Image.open(filePath / imageName)

frames = []
for frame in ImageSequence.Iterator(img):
    rgba_frame = frame.convert("RGBA")
    black_bg = Image.new("RGBA", rgba_frame.size, (0, 0, 0, 255))
    black_bg.alpha_composite(rgba_frame)
    frames.append(np.array(black_bg.convert("RGB"), dtype=np.uint8).tobytes())

rgb888_array = bytearray(b"".join(frames))

binariesPath = Path(__file__).parent.parent / "binaries"
binariesPath.mkdir(exist_ok=True)

with open(binariesPath / (imageName.split('.')[0] + '.bin'), "wb") as f:
    f.write(rgb888_array)