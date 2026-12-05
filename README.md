# Song Typography Generator

**Song Typography Generator (typosong)** mengubah lirik lagu menjadi video vertikal 9:16 dengan animasi teks yang tampil seperti kode. Pilih gaya Go, Rust, atau Python, lalu generator akan menyelaraskan pengetikan lirik dengan audio.

## Fitur

- Gaya tipografi kode: Go, Rust, dan Python.
- Analisis audio otomatis untuk memperkirakan bagian vokal dan batas frasa.
- Timing manual melalui `timing.txt` agar awal dan akhir pengetikan setiap baris dapat disesuaikan.
- Preview satu frame untuk memeriksa tampilan pada timestamp tertentu.
- Render video dengan encoder CPU (`libx264`) atau NVIDIA NVENC jika tersedia.
- Resolusi, FPS, dan jumlah worker dapat disesuaikan.

## Persyaratan

- Python 3.10 atau lebih baru.
- FFmpeg yang menyertakan `ffprobe`, dan keduanya harus tersedia di PATH.
- Dependensi Python di `requirements.txt`.

### Instalasi di Windows PowerShell

```powershell
git clone https://github.com/neuralforgeio/Song_Typography_Generator.git
cd Song_Typography_Generator

py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt

winget install Gyan.FFmpeg
```

Tutup dan buka kembali terminal setelah instalasi FFmpeg, lalu verifikasi:

```powershell
ffmpeg -version
ffprobe -version
python --version
```

Apabila PowerShell menolak aktivasi virtual environment, jalankan Python dari environment secara langsung:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe typosong.py --song "songs/lagu_saya" --lang go
```

### Instalasi di Linux atau macOS

```bash
git clone https://github.com/neuralforgeio/Song_Typography_Generator.git
cd Song_Typography_Generator
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Install FFmpeg melalui package manager sistem operasi Anda.

## Menyiapkan folder lagu

Buat satu folder untuk setiap lagu. Contoh:

```text
songs/
└── lagu_saya/
    ├── lagu_saya.mp3
    ├── lyrics.txt
    └── timing.txt
```

Ketentuan file:

- Letakkan satu file audio di folder lagu. Format yang didukung: MP3, WAV, M4A, FLAC, OGG, dan AAC.
- Tulis lirik di `lyrics.txt`, satu baris untuk satu bagian lirik yang ingin ditampilkan.
- Baris kosong dan baris yang diawali `#` diabaikan.
- Urutan baris di `lyrics.txt` harus sama dengan urutan baris di `timing.txt`.
- `timing.txt` bersifat opsional. Tanpanya, generator akan membuat perkiraan otomatis.

## Mengatur timing lirik

Timing menentukan kapan teks mulai diketik dan kapan seluruh karakter pada baris tersebut selesai muncul. Untuk panduan lengkap, contoh, dan cara memperbaiki timing yang meleset, baca **[TIMING_GUIDE.md](TIMING_GUIDE.md)**.

Contoh isi `timing.txt`:

```text
# mulai selesai, satu baris timing untuk setiap baris lirik
0:12.40 0:15.60
0:15.90 0:18.20
0:20.50 0:23.10
```

Waktu dihitung dari awal file audio. Format yang diterima adalah detik (`12.40`) atau menit:detik (`0:12.40`). Sebaiknya isi waktu mulai dan selesai untuk setiap baris agar hasilnya lebih mudah dikendalikan.

### Membuat timing otomatis terlebih dahulu

Jika `timing.txt` belum ada, jalankan generator seperti biasa. Program akan menganalisis audio, membuat video perkiraan, dan menyimpan hasil perkiraan waktu ke `timing.auto.txt`.

Di PowerShell, salin hasil perkiraan tersebut sebagai titik awal untuk diedit:

```powershell
Copy-Item "songs/lagu_saya/timing.auto.txt" "songs/lagu_saya/timing.txt"
```

Edit `timing.txt`, lalu jalankan generator lagi. Ketika file itu tersedia, generator akan memakai timing manual tersebut.

## Menjalankan generator

### Go (default)

```powershell
python typosong.py --song "songs/lagu_saya"
```

### Rust dengan resolusi 1080 x 1920 dan 60 FPS

```powershell
python typosong.py --song "songs/lagu_saya" --lang rust --w 1080 --h 1920 --fps 60
```

### Python dengan NVIDIA NVENC

```powershell
python typosong.py --song "songs/lagu_saya" --lang python --encoder nvenc
```

Jika NVENC tidak tersedia pada FFmpeg atau driver, program akan kembali menggunakan CPU.

### Membuat preview pada detik ke-18

```powershell
python typosong.py --song "songs/lagu_saya" --lang go --still 18
```

Preview disimpan sebagai gambar PNG di folder lagu. Opsi ini hanya membuat satu frame, bukan video penuh.

### Memilih file timing secara eksplisit

```powershell
python typosong.py --song "songs/lagu_saya" --timing "songs/lagu_saya/timing.txt" --lang go
```

## Struktur proyek

- `typosong.py`: entry point utama.
- `typosong_core.py`: analisis audio, penjadwalan lirik, dan rendering.
- `fonts/`: font untuk video.
- `songs/`: folder audio, lirik, dan timing setiap lagu.
- `requirements.txt`: dependensi Python.
- `TIMING_GUIDE.md`: panduan menyelaraskan lirik dengan audio.

## Catatan Git

Virtual environment, cache Python, file video hasil render, preview, dan timing otomatis diabaikan oleh Git. File sumber seperti `lyrics.txt`, `timing.txt`, font, dan kode tetap dapat disimpan di repository.
