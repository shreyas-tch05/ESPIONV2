\# ESPION V2



ESPION V2 is a modular, multi-threaded steganography application built in Python using PyQt6.



It securely embeds encrypted files inside PNG (spatial domain) and JPEG (frequency domain) images using:



\- AES authenticated encryption

\- PBKDF2 key derivation (200,000 iterations)

\- SHA-256 integrity verification

\- Compression optimization

\- Versioned payload architecture

\- Entropy-based forensic visualization



---



\## Project Structure



ESPIONV2/

\- main.py (application entry point)

\- ui/main\_window.py (GUI logic)

\- core/crypto.py (encryption \& decryption)

\- core/payload.py (payload builder v2)

\- stego/dct.py (DCT \& coefficient logic)

\- threads/encode\_thread.py

\- threads/decode\_thread.py

\- threads/entropy\_thread.py

\- analysis/entropy.py



---



\## Features



\- PNG LSB steganography (stable)

\- JPEG multi-coefficient DCT embedding (experimental)

\- AES authenticated encryption (cryptography / Fernet)

\- PBKDF2-HMAC-SHA256 key derivation

\- SHA-256 integrity verification

\- Automatic compression (zlib)

\- Metadata embedding (tool, version, mode, timestamp)

\- Automatic filename restoration

\- Multi-threaded processing

\- Entropy visualization module

\- Modern dark forensic UI (PyQt6)



---



\## Installation



Requirements:

\- Python 3.10+

\- pip



Clone the repository:



git clone https://github.com/YOUR\_USERNAME/ESPIONV2.git



Enter the directory:



cd ESPIONV2



Create virtual environment:



python -m venv venv



Activate (Windows):



venv\\Scripts\\activate



Install dependencies:



pip install -r requirements.txt



Run:



python main.py



---



\## Status



PNG mode is production stable.  

JPEG mode is experimental due to recompression artifacts.



--



Developed by Shreyas Satpute,Yash Singh, Yatharv Sharma and Aditya Sen.



