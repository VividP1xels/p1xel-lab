#!/usr/bin/env python3
"""The puppet sheets four times as big, for sharp sprites. Same drawings: the lines come from Real-ESRGAN copies, the colours from the sheet.

puppets_big.py split SHEET.webp COLOUR.png OUTLINE.png         two plain pictures to enlarge four times
puppets_big.py join COLOUR.png COLOUR-BIG.png OUTLINE-BIG.png OUT.png
"""
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

if sys.argv[1] == "split":
    a = np.array(Image.open(sys.argv[2]).convert("RGBA"))
    near = ndimage.distance_transform_edt(a[..., 3] <= 235, return_distances=False, return_indices=True)
    Image.fromarray(a[..., :3][near[0], near[1]]).save(sys.argv[3])                # colours carried on past the outline, so no rim
    al = np.clip((a[..., 3].astype(float) - 90) / 150, 0, 1) * 255
    Image.fromarray(np.dstack([al.astype(np.uint8)] * 3)).save(sys.argv[4])
else:
    small, big, line = (np.array(Image.open(f).convert("RGB")).astype(np.float32) for f in sys.argv[2:5])
    h, w = small.shape[:2]
    off = cv2.GaussianBlur(small - cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 1.5)
    big += cv2.resize(off, (w * 4, h * 4), interpolation=cv2.INTER_CUBIC)          # put the sheet's own colours back
    Image.fromarray(np.dstack([big, line.mean(-1)]).clip(0, 255).round().astype(np.uint8), "RGBA").save(sys.argv[5])
