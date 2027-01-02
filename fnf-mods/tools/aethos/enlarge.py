#!/usr/bin/env python3
"""Makes a drawing twice as big and sharp, without changing it: lines from two enlarged copies, texture and colour from the drawing itself.

enlarge.py DRAWING.png OUT.png COPY.png [COPY.png]   (COPY: the drawing enlarged by Real-ESRGAN's anime models, any size)
"""
import sys

import cv2
import numpy as np

small = cv2.imread(sys.argv[1])[..., :3].astype(np.float32)
h, w = small.shape[:2]
big = np.mean([cv2.resize(cv2.imread(f).astype(np.float32), (w * 2, h * 2), interpolation=cv2.INTER_AREA) for f in sys.argv[3:]], 0)
lost = small - cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA)            # what the enlarging wiped out: paper grain, brush texture, small colour shifts
keep = .8 if len(sys.argv) > 4 else 0
big += keep * cv2.resize(lost, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
cv2.imwrite(sys.argv[2], big.clip(0, 255).round().astype(np.uint8))
