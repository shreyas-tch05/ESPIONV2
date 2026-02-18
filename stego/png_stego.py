from PIL import Image


# ================= PNG ENCODE =================

def encode_png(image_path: str, payload: bytes, output_path: str):
    img = Image.open(image_path).convert("RGB")
    pixels = img.load()

    data = len(payload).to_bytes(4, 'big') + payload
    bits = [(byte >> (7 - i)) & 1 for byte in data for i in range(8)]

    width, height = img.size
    capacity = width * height * 3

    if len(bits) > capacity:
        raise ValueError("PNG capacity too small")

    idx = 0

    for y in range(height):
        for x in range(width):
            if idx >= len(bits):
                break

            r, g, b = pixels[x, y]
            rgb = [r, g, b]

            for i in range(3):
                if idx >= len(bits):
                    break
                rgb[i] = (rgb[i] & ~1) | bits[idx]
                idx += 1

            pixels[x, y] = tuple(rgb)

        if idx >= len(bits):
            break

    img.save(output_path)


# ================= PNG DECODE =================

def decode_png(image_path: str) -> bytes:
    img = Image.open(image_path).convert("RGB")
    pixels = img.load()

    width, height = img.size
    bits = []

    for y in range(height):
        for x in range(width):
            r, g, b = pixels[x, y]
            bits.extend([r & 1, g & 1, b & 1])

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
