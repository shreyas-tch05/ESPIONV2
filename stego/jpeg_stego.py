from PIL import Image
import numpy as np

from .dct import dct2, idct2, COEFFS


# ================= JPEG CAPACITY =================

def calculate_jpeg_capacity(image_path: str, use_chroma: bool = True) -> int:
    img = Image.open(image_path).convert("YCbCr")
    y, cb, cr = img.split()

    h, w = np.array(y).shape
    blocks = (h // 8) * (w // 8)

    bits_per_block = len(COEFFS)
    if use_chroma:
        bits_per_block *= 3

    total_bits = blocks * bits_per_block

    # subtract 4 bytes for length prefix
    return total_bits // 8 - 4


# ================= JPEG ENCODE =================

def encode_jpeg(image_path: str, payload: bytes, output_path: str, use_chroma: bool = True):
    img = Image.open(image_path).convert("YCbCr")
    y, cb, cr = img.split()

    y = np.array(y, dtype=np.float32)
    cb = np.array(cb, dtype=np.float32)
    cr = np.array(cr, dtype=np.float32)

    data = len(payload).to_bytes(4, 'big') + payload
    bits = [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]

    idx = 0
    h, w = y.shape

    channels = [y]
    if use_chroma:
        channels = [y, cb, cr]

    for channel in channels:
        for i in range(0, h - 8, 8):
            for j in range(0, w - 8, 8):
                if idx >= len(bits):
                    break

                block = channel[i:i + 8, j:j + 8]
                dct = dct2(block)

                for (x, ypos) in COEFFS:
                    if idx >= len(bits):
                        break

                    coeff = int(dct[x, ypos])
                    coeff = (coeff & ~1) | bits[idx]
                    dct[x, ypos] = coeff
                    idx += 1

                channel[i:i + 8, j:j + 8] = idct2(dct)

            if idx >= len(bits):
                break
        if idx >= len(bits):
            break

    if idx < len(bits):
        raise ValueError("JPEG capacity too small")

    y = np.clip(y, 0, 255).astype(np.uint8)
    cb = np.clip(cb, 0, 255).astype(np.uint8)
    cr = np.clip(cr, 0, 255).astype(np.uint8)

    final = Image.merge(
        "YCbCr",
        (Image.fromarray(y), Image.fromarray(cb), Image.fromarray(cr))
    ).convert("RGB")

    final.save(output_path, "JPEG", quality=100, subsampling=0)


# ================= JPEG DECODE =================

def decode_jpeg(image_path: str, use_chroma: bool = True) -> bytes:
    img = Image.open(image_path).convert("YCbCr")
    y, cb, cr = img.split()

    y = np.array(y, dtype=np.float32)
    cb = np.array(cb, dtype=np.float32)
    cr = np.array(cr, dtype=np.float32)

    bits = []
    h, w = y.shape

    channels = [y]
    if use_chroma:
        channels = [y, cb, cr]

    for channel in channels:
        for i in range(0, h - 8, 8):
            for j in range(0, w - 8, 8):
                block = channel[i:i + 8, j:j + 8]
                dct = dct2(block)

                for (x, ypos) in COEFFS:
                    bits.append(int(dct[x, ypos]) & 1)

    # Extract length (first 32 bits)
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

    return bytes(data)
