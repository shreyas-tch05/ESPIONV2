from PyQt6.QtCore import QThread, pyqtSignal
from PIL import Image
import numpy as np

from stego.dct import COEFFS, dct2
from core.crypto import decrypt_data
from core.payload import parse_payload


class DecodeThread(QThread):
    log = pyqtSignal(str)
    progress = pyqtSignal(int)
    success = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, image_path: str, password: str, output_dir: str):
        super().__init__()
        self.image_path = image_path
        self.password = password
        self.output_dir = output_dir

    def run(self):
        try:
            buffer = []
            BUFFER_SIZE = 400

            self.log.emit("<b>Decoding started...</b>")

            if self.image_path.lower().endswith(".png"):
                self.log.emit("<b>Mode: PNG (RGB LSB Extraction)</b>")

                img = Image.open(self.image_path).convert("RGB")
                pixels = img.load()

                width, height = img.size
                bits = []

                for y in range(height):
                    for x in range(width):
                        r, g, b = pixels[x, y]

                        for channel_name, value in zip(["R", "G", "B"], [r, g, b]):
                            bit = value & 1
                            bits.append(bit)

                            buffer.append(
                                f"<b>Pixel ({x},{y}) {channel_name}</b><br>"
                                f"Extracted bit: <span style='color:#00ff00;'>{bit}</span><br><br>"
                            )

                            if len(buffer) >= BUFFER_SIZE:
                                self.log.emit("".join(buffer))
                                buffer.clear()

                        if len(bits) % 500 == 0:
                            self.progress.emit(min(90, int(len(bits) / (width * height * 3) * 100)))

                length = 0
                for bit in bits[:32]:
                    length = (length << 1) | bit

                payload_bits = bits[32:32 + length * 8]
                data = bytearray()

                for i in range(0, len(payload_bits), 8):
                    byte = 0
                    for bit in payload_bits[i:i + 8]:
                        byte = (byte << 1) | bit
                    data.append(byte)

                encrypted_payload = bytes(data)

            else:
                self.log.emit("<b>Mode: JPEG (DCT Multi-Coeff Extraction)</b>")

                img = Image.open(self.image_path).convert("YCbCr")
                y, cb, cr = img.split()

                y = np.array(y, dtype=np.float32)
                cb = np.array(cb, dtype=np.float32)
                cr = np.array(cr, dtype=np.float32)

                bits = []
                h, w = y.shape
                channels = [("Y", y), ("Cb", cb), ("Cr", cr)]

                for name, channel in channels:
                    for i in range(0, h - 8, 8):
                        for j in range(0, w - 8, 8):
                            block = channel[i:i + 8, j:j + 8]
                            dct = dct2(block)

                            for (cx, cy) in COEFFS:
                                bit = int(dct[cx, cy]) & 1
                                bits.append(bit)

                                buffer.append(
                                    f"<b>Block ({i//8},{j//8}) {name} ({cx},{cy})</b><br>"
                                    f"Extracted bit: <span style='color:#00ff00;'>{bit}</span><br><br>"
                                )

                                if len(buffer) >= BUFFER_SIZE:
                                    self.log.emit("".join(buffer))
                                    buffer.clear()

                            if len(bits) % 400 == 0:
                                self.progress.emit(min(90, int(len(bits) / (h * w) * 100)))

                length = 0
                for bit in bits[:32]:
                    length = (length << 1) | bit

                payload_bits = bits[32:32 + length * 8]
                data = bytearray()

                for i in range(0, len(payload_bits), 8):
                    byte = 0
                    for bit in payload_bits[i:i + 8]:
                        byte = (byte << 1) | bit
                    data.append(byte)

                encrypted_payload = bytes(data)

            if buffer:
                self.log.emit("".join(buffer))

            self.log.emit("<b>Decrypting payload...</b>")
            decrypted = decrypt_data(encrypted_payload, self.password)

            self.log.emit("<b>Parsing payload...</b>")
            filename, file_data, metadata = parse_payload(decrypted)

            self.log.emit(
                f"<b>Encoded Using:</b> {metadata['tool']}<br>"
                f"<b>Version:</b> {metadata['version']}<br>"
                f"<b>Mode:</b> {metadata['mode']}<br>"
                f"<b>Timestamp:</b> {metadata['timestamp']}<br><br>"
            )

            output_path = f"{self.output_dir}/{filename}"

            with open(output_path, "wb") as f:
                f.write(file_data)

            self.progress.emit(100)
            self.success.emit(output_path)

        except Exception as e:
            self.error.emit(str(e))
