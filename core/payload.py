import zlib
import hashlib
import time

MAGIC = b"ESPN"
VERSION = 2
TOOL_NAME = b"ESPION"


# ================= BUILD PAYLOAD =================

def build_payload(file_path: str, mode: str) -> bytes:
    with open(file_path, "rb") as f:
        data = f.read()

    compressed = zlib.compress(data)
    use_data = compressed if len(compressed) < len(data) else data
    compression_flag = b'\x01' if len(compressed) < len(data) else b'\x00'

    filename = file_path.split("/")[-1].encode()
    mode_bytes = mode.encode()

    timestamp = int(time.time())

    payload = (
        MAGIC +
        VERSION.to_bytes(1, 'big') +
        len(TOOL_NAME).to_bytes(1, 'big') +
        TOOL_NAME +
        len(mode_bytes).to_bytes(1, 'big') +
        mode_bytes +
        timestamp.to_bytes(4, 'big') +
        len(filename).to_bytes(4, 'big') +
        filename +
        len(data).to_bytes(8, 'big') +
        hashlib.sha256(data).digest() +
        compression_flag +
        use_data
    )

    return payload


# ================= PARSE PAYLOAD =================

def parse_payload(payload: bytes):
    if not payload.startswith(MAGIC):
        raise ValueError("Invalid payload signature.")

    idx = len(MAGIC)

    # VERSION
    version = payload[idx]
    idx += 1

    if version != 2:
        raise ValueError("Unsupported ESPION payload version.")

    # TOOL NAME
    tool_len = payload[idx]
    idx += 1

    tool_name = payload[idx:idx + tool_len].decode()
    idx += tool_len

    # MODE
    mode_len = payload[idx]
    idx += 1

    mode = payload[idx:idx + mode_len].decode()
    idx += mode_len

    # TIMESTAMP
    timestamp = int.from_bytes(payload[idx:idx + 4], 'big')
    idx += 4

    # FILENAME
    name_len = int.from_bytes(payload[idx:idx + 4], 'big')
    idx += 4

    filename = payload[idx:idx + name_len].decode()
    idx += name_len

    # ORIGINAL SIZE
    original_size = int.from_bytes(payload[idx:idx + 8], 'big')
    idx += 8

    # HASH
    original_hash = payload[idx:idx + 32]
    idx += 32

    # COMPRESSION FLAG
    compression_flag = payload[idx]
    idx += 1

    data = payload[idx:]

    if compression_flag == 1:
        data = zlib.decompress(data)

    # Integrity check
    if hashlib.sha256(data).digest() != original_hash:
        raise ValueError("Integrity check failed. Data may be corrupted.")

    if len(data) != original_size:
        raise ValueError("File size mismatch after restoration.")

    metadata = {
        "tool": tool_name,
        "version": version,
        "mode": mode,
        "timestamp": timestamp
    }

    return filename, data, metadata
