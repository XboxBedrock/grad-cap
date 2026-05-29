import numpy as np
from PIL import Image
import sys
from pathlib import Path

#cli argument
imageName = sys.argv[1]

filePath = Path(__file__).parent.parent / "images"
filePath.mkdir(exist_ok=True)

img = Image.open(filePath / imageName)

rgb_img = img.convert("RGB")

rgb888_array = bytearray(np.array(rgb_img).tobytes())

binariesPath = Path(__file__).parent.parent / "binaries"
binariesPath.mkdir(exist_ok=True)

with open(binariesPath / (imageName.split('.')[0] + '.bin'), "wb") as f:
    f.write(rgb888_array)