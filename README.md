# Song Typography Generator (typosong)

Proyek ini adalah mesin pembuat video otomatis yang menghasilkan video vertikal (9:16) dengan efek "lirik diketik seperti kode" (Go, Rust, atau Python). Sistem ini secara otomatis menganalisis audio, membagi baris lirik, dan merender video dengan animasi kamera yang dinamis.

## Fitur Utama
- **Multi-Bahasa Kode:** Pilih gaya penulisan kode untuk lirik: Go, Rust, atau Python.
- **Analisis Audio Otomatis:** Menggunakan algoritma *spectral flux* dan *RMS envelope* untuk mendeteksi bagian vokal dan batas frasa tanpa perlu penandaan manual.
- **Penjadwalan Otomatis:** Membagi lirik ke dalam slot waktu berdasarkan bobot panjang karakter dan deteksi vokal.
- **Render Paralel:** Mendukung pemrosesan multiproses untuk mempercepat render video pada CPU/GPU.
- **Animasi Kamera:** Efek *zoom*, *rotate*, *shear*, dan *tilt* yang halus menggunakan interpolasi kamera.
- **Dukungan Encoder:** Mendukung `nvenc` (NVIDIA GPU) untuk kecepatan maksimal atau `libx264` (CPU).

## Algoritma Kerja
1. **Ekstraksi Audio:** Mengambil durasi dan menganalisis profil frekuensi menggunakan `ffmpeg`.
2. **Deteksi Vokal:** Melakukan *filtering* (highpass/lowpass) dan menghitung RMS untuk menentukan kapan vokal aktif.
3. **Onset Detection:** Menggunakan *Spectral Flux* untuk mendeteksi ketukan/transisi tajam.
4. **Scheduling:** Baris lirik dipetakan ke segmen vokal terdeteksi. Jika lirik terlalu panjang, sistem akan membagi baris secara proporsional.
5. **World Building:** Membangun "dunia" lirik dalam koordinat 2D, menghitung posisi kolom dan indentasi berdasarkan gaya bahasa yang dipilih.
6. **Rendering:** Setiap *frame* dihitung dengan mengaplikasikan transformasi kamera dan *smoothstep* untuk efek transisi yang halus.

## Cara Penggunaan

### Persyaratan Sistem
- FFmpeg (dengan dukungan `ffprobe`)
- Python 3.10+
- Library: `opencv-python`, `numpy`, `Pillow`

### Instalasi
1. Clone repositori:
   ```bash
   git clone https://github.com/neuralforgeio/Song_Typography_Generator.git
   cd Song_Typography_Generator
   ```
2. Instal dependensi:
   ```bash
   winget install Gyan.FFmpeg
   pip install -r requirements.txt
   ```

### Contoh Penggunaan
Buat folder lagu (misal: `songs/lagu_saya/`) yang berisi:
- `lagu_saya.mp3`
- `lyrics.txt` (berisi lirik lagu)
- `timing.txt` (berisi timing setiap lirik lagu sesuai dengan waktunya)

Jalankan perintah berikut:

**Opsi 1: Menggunakan gaya kode Go (Default)**
```bash
python typosong.py --song songs/lagu_saya/
```

**Opsi 2: Menggunakan gaya kode Rust dengan resolusi kustom**
```bash
python typosong.py --song songs/lagu_saya/ --lang rust --w 1080 --h 1920 --fps 60
```

**Opsi 3: Menggunakan gaya kode Python dengan GPU (NVENC)**
```bash
python typosong.py --song songs/lagu_saya/ --lang python --encoder nvenc
```

**Opsi 4: Membuat preview satu frame pada detik ke-10**
```bash
python typosong.py --song songs/lagu_saya/ --still 10
```

## Struktur Folder
- `typosong.py`: Entry point utama.
- `typosong_core.py`: Inti algoritma (audio analysis, scheduling, rendering).
- `fonts/`: Koleksi font yang digunakan.
- `songs/`: Folder contoh lagu.

