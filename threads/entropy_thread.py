from PyQt6.QtCore import QThread, pyqtSignal
from analysis.entropy import calculate_entropy_map


class EntropyThread(QThread):
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, image_path):
        super().__init__()
        self.image_path = image_path

    def run(self):
     try:
        print("Entropy thread started")
        entropy_image = calculate_entropy_map(self.image_path)
        print("Entropy calculation finished")
        self.finished.emit(entropy_image)
     except Exception as e:
        print("Entropy error:", e)
        self.error.emit(str(e))

