import os
from threads.entropy_thread import EntropyThread
from analysis.entropy import calculate_entropy_map
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QPushButton, QFileDialog,
    QLineEdit, QTabWidget, QLabel, QTextEdit,
    QVBoxLayout, QHBoxLayout, QProgressBar,
    QDialog
)
from PyQt6.QtCore import Qt, QPropertyAnimation
from PyQt6.QtGui import QPixmap

from threads.encode_thread import EncodeThread
from threads.decode_thread import DecodeThread
from threads.entropy_thread import EntropyThread
from core.crypto import encrypt_data
from core.payload import build_payload


# ================= MODERN POPUP =================

class ModernPopup(QDialog):
    def __init__(self, message, success=True):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Dialog)
        self.setModal(True)
        self.setFixedSize(360, 170)

        accent = "#00cc88" if success else "#cc4444"

        self.setStyleSheet(f"""
        QDialog {{
            background:#111;
            border:2px solid {accent};
            border-radius:14px;
        }}
        QLabel {{
            color:white;
            font-size:18px;
        }}
        QPushButton {{
            background:#1e1e1e;
            border:1px solid {accent};
            padding:8px 18px;
            border-radius:8px;
        }}
        QPushButton:hover {{
            background:{accent};
        }}
        """)

        layout = QVBoxLayout()
        label = QLabel(message)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        ok_btn = QPushButton("OK")
        ok_btn.clicked.connect(self.accept)

        layout.addStretch()
        layout.addWidget(label)
        layout.addStretch()
        layout.addWidget(ok_btn, alignment=Qt.AlignmentFlag.AlignCenter)

        self.setLayout(layout)

        self.setWindowOpacity(0)
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(250)
        self.anim.setStartValue(0)
        self.anim.setEndValue(1)
        self.anim.start()


# ================= MAIN WINDOW =================

class Espion(QMainWindow):
    def show_entropy(self):
        if not self.image_path:
            ModernPopup("Select an image first.", False).exec()
            return

        self.entropy_thread = EntropyThread(self.image_path)

        self.entropy_thread.finished.connect(self.display_entropy)
        self.entropy_thread.error.connect(
            lambda e: ModernPopup(f"Entropy Error:\n{e}", False).exec()
        )

        self.entropy_thread.start()

    def display_entropy(self, entropy_image):
        entropy_image.save("_entropy_temp.png")

        pixmap = QPixmap("_entropy_temp.png").scaled(
            self.image_label.width(),
            self.image_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio
        )

        self.image_label.setPixmap(pixmap)



    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setFixedSize(1400, 800)

        self.drag_pos = None
        self.image_path = None
        self.file_path = None

        self.setStyleSheet(self.styles())
        self.init_ui()

    # Drag window
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_pos = event.globalPosition().toPoint()

    def mouseMoveEvent(self, event):
        if self.drag_pos:
            delta = event.globalPosition().toPoint() - self.drag_pos
            self.move(self.pos() + delta)
            self.drag_pos = event.globalPosition().toPoint()

    def mouseReleaseEvent(self, event):
        self.drag_pos = None

    def init_ui(self):
        main_layout = QHBoxLayout()

        self.image_label = QLabel("Image Preview")
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.image_label.setFixedWidth(450)

        right_layout = QVBoxLayout()

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(10, 8, 10, 0)
        top_bar.addStretch()

        minimize_btn = QPushButton()
        minimize_btn.setFixedSize(16, 16)
        minimize_btn.setStyleSheet("background:#ffbd2e;border-radius:8px;")
        minimize_btn.clicked.connect(self.showMinimized)

        close_btn = QPushButton()
        close_btn.setFixedSize(16, 16)
        close_btn.setStyleSheet("background:#ff5f57;border-radius:8px;")
        close_btn.clicked.connect(self.close)

        top_bar.addWidget(minimize_btn)
        top_bar.addSpacing(8)
        top_bar.addWidget(close_btn)

        self.tabs = QTabWidget()
        self.progress_bar = QProgressBar()
        self.log_window = QTextEdit()
        self.log_window.setReadOnly(True)

        right_layout.addLayout(top_bar)
        right_layout.addWidget(self.tabs)
        right_layout.addWidget(self.progress_bar)
        right_layout.addWidget(self.log_window)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

        main_layout.addWidget(self.image_label)
        main_layout.addLayout(right_layout)

        self.build_encode_tab()
        self.build_decode_tab()
        self.build_steganalysis_tab()



    # ================= ENCODE TAB =================

    def build_encode_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        self.select_img_btn = QPushButton("Select Image")
        self.image_info = QLabel("No image selected")

        self.select_file_btn = QPushButton("Select File")
        self.file_info = QLabel("No file selected")

        self.password_input = QLineEdit()
        self.password_input.setPlaceholderText("Password")
        self.password_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.encode_btn = QPushButton("Start Encoding")
        self.entropy_btn = QPushButton("Analyze Entropy")
        layout.addWidget(self.select_img_btn)
        layout.addWidget(self.image_info)
        layout.addSpacing(10)
        layout.addWidget(self.select_file_btn)
        layout.addWidget(self.file_info)
        layout.addSpacing(10)
        layout.addWidget(self.password_input)
        layout.addWidget(self.encode_btn)
        layout.addWidget(self.entropy_btn)

        tab.setLayout(layout)
        self.tabs.addTab(tab, "Encode")

        self.select_img_btn.clicked.connect(self.load_image)
        self.select_file_btn.clicked.connect(self.load_file)
        self.encode_btn.clicked.connect(self.start_encode)
        self.entropy_btn.clicked.connect(self.show_entropy)

    # ================= DECODE TAB =================

    def build_decode_tab(self):
        tab = QWidget()
        layout = QVBoxLayout()

        self.decode_img_btn = QPushButton("Select Encoded Image")
        self.decode_info = QLabel("No image selected")

        self.decode_password_input = QLineEdit()
        self.decode_password_input.setPlaceholderText("Password")
        self.decode_password_input.setEchoMode(QLineEdit.EchoMode.Password)

        self.decode_btn = QPushButton("Start Decoding")

        layout.addWidget(self.decode_img_btn)
        layout.addWidget(self.decode_info)
        layout.addSpacing(10)
        layout.addWidget(self.decode_password_input)
        layout.addWidget(self.decode_btn)

        tab.setLayout(layout)
        self.tabs.addTab(tab, "Decode")

        self.decode_img_btn.clicked.connect(self.load_decode_image)
        self.decode_btn.clicked.connect(self.start_decode)
    def build_steganalysis_tab(self):
     tab = QWidget()
     layout = QVBoxLayout()

     self.analysis_img_btn = QPushButton("Select Image")
     self.analysis_info = QLabel("No image selected")

     self.run_analysis_btn = QPushButton("Run Steganalysis")

     self.analysis_results = QTextEdit()
     self.analysis_results.setReadOnly(True)

     layout.addWidget(self.analysis_img_btn)
     layout.addWidget(self.analysis_info)
     layout.addSpacing(10)
     layout.addWidget(self.run_analysis_btn)
     layout.addWidget(self.analysis_results)

     tab.setLayout(layout)
     self.tabs.addTab(tab, "Steganalysis")

     self.analysis_img_btn.clicked.connect(self.load_analysis_image)
     self.run_analysis_btn.clicked.connect(self.start_steganalysis)

    # ================= LOADERS =================

    def load_analysis_image(self):
     path, _ = QFileDialog.getOpenFileName(
        self, "Select Image", "", "Images (*.png *.jpg *.jpeg)"
    )
     if path:
        self.analysis_image_path = path

        size_kb = os.path.getsize(path) / 1024
        self.analysis_info.setText(
            f"Image: {os.path.basename(path)}\nSize: {size_kb:.2f} KB"
        )

        # 🔥 Add this part
        pixmap = QPixmap(path).scaled(
            self.image_label.width(),
            self.image_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio
        )
        self.image_label.setPixmap(pixmap)


    def load_file(self):
        path, _ = QFileDialog.getOpenFileName(self)
        if path:
            self.file_path = path
            size_kb = os.path.getsize(path) / 1024
            self.file_info.setText(
                f"File: {os.path.basename(path)}\nSize: {size_kb:.2f} KB"
            )

    def load_decode_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select Image", "", "Images (*.png *.jpg *.jpeg)")
        if path:
            self.image_path = path
            pixmap = QPixmap(path).scaled(
                self.image_label.width(),
                self.image_label.height(),
                Qt.AspectRatioMode.KeepAspectRatio
            )
            self.image_label.setPixmap(pixmap)

            size_kb = os.path.getsize(path) / 1024
            self.decode_info.setText(
                f"Image: {os.path.basename(path)}\nSize: {size_kb:.2f} KB"
            )
    def load_image(self):
     path, _ = QFileDialog.getOpenFileName(
        self, "Select Image", "", "Images (*.png *.jpg *.jpeg)"
    )
     if path:
        self.image_path = path

        pixmap = QPixmap(path).scaled(
            self.image_label.width(),
            self.image_label.height(),
            Qt.AspectRatioMode.KeepAspectRatio
        )
        self.image_label.setPixmap(pixmap)

        size_kb = os.path.getsize(path) / 1024
        self.image_info.setText(
            f"Image: {os.path.basename(path)}\nSize: {size_kb:.2f} KB"
        )
        
            
    def load_analysis_image(self):
     path, _ = QFileDialog.getOpenFileName(
        self, "Select Image", "", "Images (*.png *.jpg *.jpeg)"
    )
     if path:
        self.analysis_image_path = path
        size_kb = os.path.getsize(path) / 1024
        self.analysis_info.setText(
            f"Image: {os.path.basename(path)}\nSize: {size_kb:.2f} KB"
        )

    # ================= ACTIONS =================

    def start_encode(self):
        if not self.image_path or not self.file_path:
            ModernPopup("Select image and file first.", False).exec()
            return

        mode = "PNG" if self.image_path.lower().endswith(".png") else "JPEG"

        if mode == "JPEG":
            ModernPopup(
                "JPEG mode is experimental.\n"
                "Decoding may fail due to compression artifacts.\n"
                "Use PNG for guaranteed reliability.",
                False
            ).exec()

        payload = build_payload(self.file_path, mode)
        encrypted = encrypt_data(payload, self.password_input.text())

        output, _ = QFileDialog.getSaveFileName(self, "Save Image", "", "Images (*.png *.jpg)")
        if not output:
            return

        self.progress_bar.setValue(0)
        self.log_window.clear()

        self.thread = EncodeThread(self.image_path, encrypted, output)
        self.thread.log.connect(self.log_window.append)
        self.thread.progress.connect(self.progress_bar.setValue)
        self.thread.success.connect(lambda: ModernPopup("Encoding completed ✔", True).exec())
        self.thread.error.connect(lambda e: ModernPopup(f"Error:\n{e}", False).exec())
        self.thread.start()

    def start_decode(self):
        if not self.image_path:
            ModernPopup("Select image first.", False).exec()
            return

        output_dir = QFileDialog.getExistingDirectory(self, "Select Output Folder")
        if not output_dir:
            return

        self.progress_bar.setValue(0)
        self.log_window.clear()

        self.thread = DecodeThread(
            self.image_path,
            self.decode_password_input.text(),
            output_dir
        )

        self.thread.log.connect(self.log_window.append)
        self.thread.progress.connect(self.progress_bar.setValue)
        self.thread.success.connect(lambda path: ModernPopup(f"File restored:\n{path}", True).exec())
        self.thread.error.connect(lambda e: ModernPopup(f"Error:\n{e}", False).exec())
        self.thread.start()
        
    def start_steganalysis(self):
     if not hasattr(self, "analysis_image_path"):
        ModernPopup("Select image first.", False).exec()
        return
 
     from PIL import Image
     import numpy as np
     from scipy.stats import chisquare

     self.analysis_results.clear()
     self.analysis_results.append("Running steganalysis...\n")

     img = Image.open(self.analysis_image_path).convert("RGB")
     pixels = np.array(img)

    # Extract LSB plane
     lsb_plane = pixels & 1
     total_bits = lsb_plane.size
     ones = np.sum(lsb_plane)
     zeros = total_bits - ones

     ratio = ones / total_bits

     self.analysis_results.append(f"Total Bits: {total_bits}")
     self.analysis_results.append(f"Zero Bits: {zeros}")
     self.analysis_results.append(f"One Bits: {ones}")
     self.analysis_results.append(f"1 Ratio: {ratio:.4f}\n")

    # Chi-square test (expected equal distribution)
     observed = [zeros, ones]
     expected = [total_bits / 2, total_bits / 2]

     chi_stat, p_value = chisquare(observed, expected)

     self.analysis_results.append(f"Chi-Square Statistic: {chi_stat:.4f}")
     self.analysis_results.append(f"P-Value: {p_value:.6f}\n")

    # Suspicion scoring
     suspicion = "LOW"
 
     if abs(ratio - 0.5) < 0.02:
        suspicion = "HIGH"
     elif abs(ratio - 0.5) < 0.05:
        suspicion = "MEDIUM"

     self.analysis_results.append(f"Suspicion Level: {suspicion}")

   

    # ================= STYLES =================

    def styles(self):
        return """
        QMainWindow { background:#0e0e0e; }
        QLabel { color:#e0e0e0; font-size:18px; }
        QPushButton {
            background:#1c1c1c;
            border:1px solid #2e2e2e;
            padding:16px;
            border-radius:12px;
            font-size:18px;
        }
        QPushButton:hover {
            background:#2a2a2a;
            border:1px solid #00aa88;
        }
        QLineEdit {
            background:#1a1a1a;
            border:1px solid #2e2e2e;
            padding:14px;
            border-radius:10px;
            font-size:18px;
        }
        QTextEdit {
            background:#111;
            border:1px solid #2e2e2e;
            font-family:Consolas;
            font-size:17px;
        }
        QProgressBar {
            border:1px solid #2e2e2e;
            border-radius:10px;
            text-align:center;
            height:28px;
            font-size:18px;
        }
        QProgressBar::chunk {
            background-color:#00aa88;
            border-radius:10px;
        }
        """
