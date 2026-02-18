from PyQt6.QtCore import QThread, pyqtSignal
from PIL import Image
import numpy as np

from stego.png_stego import encode_png
from stego.jpeg_stego import encode_jpeg
from stego.dct import COEFFS, dct2, idct2


class EncodeThread(QThread):
    log = pyqtSignal(str)
    progress = pyqtSignal(int)
    success = pyqtSignal()
    error = pyqtSignal(str)

    def __init__(self, image_path: str, payload: bytes, output_path: str):
        super().__init__()
        self.image_path = image_path
        self.payload = payload
        self.output_path = output_path

    # Bit highlight (same visual style as V1)
    def highlight(self, original, modified):
        o = format(original & 0xFF, '08b')
        m = format(modified & 0xFF, '08b')
        result = ""
        for a, b in zip(o, m):
            if a != b:
                result += f"<span style='color:#00ff00;'>{b}</span>"
            else:
                result += b
        return f"{o} → {result}"

    def run(self):
        try:
            buffer = []
            BUFFER_SIZE = 400

            self.log.emit("<b>Encoding started...</b>")

            # ================= PNG =================
            if self.image_path.lower().endswith(".png"):
                self.log.emit("<b>Mode: PNG (RGB LSB)</b>")

                img = Image.open(self.image_path).convert("RGB")
                pixels = img.load()
                import random
                import hashlib

                width, height = img.size

# Build list of all (x, y, channel) positions
                positions = []
                for idx, (x, y, c) in enumerate(positions):
                    if idx >= total_bits:
                        break

                    r, g, b = pixels[x, y]
                    rgb = [r, g, b]

                    original = rgb[c]
                    rgb[c] = (rgb[c] & ~1) | bits[idx]

                    pixels[x, y] = tuple(rgb)

                    if idx % 300 == 0:
                      self.progress.emit(int((idx / total_bits) * 100))


# Seed from password
                seed = int(hashlib.sha256(self.payload).hexdigest(), 16)
                random.seed(seed)
                random.shuffle(positions)

                data = len(self.payload).to_bytes(4, 'big') + self.payload
                bits = [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]

                total_bits = len(bits)
                idx = 0
                width, height = img.size

                for y in range(height):
                    for x in range(width):
                        if idx >= total_bits:
                            break

                        r, g, b = pixels[x, y]
                        rgb = [r, g, b]

                        for i in range(3):
                            if idx >= total_bits:
                                break

                            original = rgb[i]
                            rgb[i] = (rgb[i] & ~1) | bits[idx]

                            buffer.append(
                                f"<b>Pixel ({x},{y}) {['R','G','B'][i]}</b><br>"
                                f"{self.highlight(original, rgb[i])}<br><br>"
                            )

                            idx += 1

                            if len(buffer) >= BUFFER_SIZE:
                                self.log.emit("".join(buffer))
                                buffer.clear()

                            if idx % 300 == 0:
                                self.progress.emit(int((idx / total_bits) * 100))

                        pixels[x, y] = tuple(rgb)

                    if idx >= total_bits:
                        break

                img.save(self.output_path)

            # ================= JPEG =================
            else:
                self.log.emit("<b>Mode: JPEG (DCT Multi-Coeff)</b>")

                img = Image.open(self.image_path).convert("YCbCr")
                y, cb, cr = img.split()

                y = np.array(y, dtype=np.float32)
                cb = np.array(cb, dtype=np.float32)
                cr = np.array(cr, dtype=np.float32)

                data = len(self.payload).to_bytes(4, 'big') + self.payload
                bits = [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]

                total_bits = len(bits)
                idx = 0
                h, w = y.shape
                channels = [("Y", y), ("Cb", cb), ("Cr", cr)]

                for name, channel in channels:
                    for i in range(0, h - 8, 8):
                        for j in range(0, w - 8, 8):
                            if idx >= total_bits:
                                break

                            block = channel[i:i + 8, j:j + 8]
                            dct = dct2(block)

                            for (cx, cy) in COEFFS:
                                if idx >= total_bits:
                                    break

                                original = int(dct[cx, cy])
                                modified = (original & ~1) | bits[idx]
                                dct[cx, cy] = modified

                                buffer.append(
                                    f"<b>Block ({i//8},{j//8}) {name} ({cx},{cy})</b><br>"
                                    f"{self.highlight(original, modified)}<br><br>"
                                )

                                idx += 1

                                if len(buffer) >= BUFFER_SIZE:
                                    self.log.emit("".join(buffer))
                                    buffer.clear()

                                if idx % 200 == 0:
                                    self.progress.emit(int((idx / total_bits) * 100))

                            channel[i:i + 8, j:j + 8] = idct2(dct)

                        if idx >= total_bits:
                            break
                    if idx >= total_bits:
                        break

                y = np.clip(y, 0, 255).astype(np.uint8)
                cb = np.clip(cb, 0, 255).astype(np.uint8)
                cr = np.clip(cr, 0, 255).astype(np.uint8)

                final = Image.merge(
                    "YCbCr",
                    (Image.fromarray(y), Image.fromarray(cb), Image.fromarray(cr))
                ).convert("RGB")

                final.save(self.output_path, "JPEG", quality=95)

            if buffer:
                self.log.emit("".join(buffer))

            self.progress.emit(100)
            self.success.emit()

        except Exception as e:
            self.error.emit(str(e))
