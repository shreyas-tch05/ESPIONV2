import numpy as np
from PIL import Image
from skimage.filters.rank import entropy
from skimage.morphology import disk
from skimage.util import img_as_ubyte
import matplotlib.cm as cm


def calculate_entropy_map(image_path, radius=5):
    img = Image.open(image_path).convert("L")
    img_array = img_as_ubyte(np.array(img))

    entropy_img = entropy(img_array, disk(radius))

    # Normalize
    entropy_img = entropy_img / entropy_img.max()

    # Apply colormap
    colormap = cm.inferno(entropy_img)  # 🔥 try: 'inferno', 'plasma', 'magma', 'viridis'
    colormap = (colormap[:, :, :3] * 255).astype(np.uint8)

    return Image.fromarray(colormap)
