# Panduan Timing Lirik

Panduan ini menjelaskan cara menyelaraskan teks yang diketik oleh Song Typography Generator dengan bagian vokal pada audio. Timing manual sangat berguna ketika deteksi otomatis membuat lirik muncul terlalu cepat, terlambat, atau tidak selesai pada frasa yang tepat.

## 1. Pahami arti dua angka timing

Setiap baris di `lyrics.txt` memiliki satu baris pasangan waktu di `timing.txt`.

```text
12.40 15.60
```

- **Mulai (12.40):** detik ketika karakter pertama dari baris tersebut mulai diketik.
- **Selesai (15.60):** detik ketika seluruh karakter baris tersebut sudah selesai ditampilkan.

Generator mengungkap karakter secara bertahap dari waktu mulai sampai waktu selesai. Jadi, waktu selesai bukan sekadar waktu ketika baris mulai dinyanyikan, melainkan target ketika pengetikan baris sudah lengkap.

Waktu selalu dihitung dari awal file audio, bukan dari awal vokal.

## 2. Format yang didukung

Gunakan salah satu format berikut:

```text
12.40 15.60
```

atau:

```text
0:12.40 0:15.60
```

Keduanya berarti mulai pada detik 12.40 dan selesai pada detik 15.60. Format menit:detik juga mendukung menit lebih dari satu, misalnya `1:12.40`.

Aturan penulisan:

- Angka pertama adalah waktu mulai.
- Angka kedua adalah waktu selesai.
- Pisahkan kedua angka dengan spasi. Koma juga dapat digunakan sebagai pemisah.
- Tulis satu pasangan waktu untuk setiap baris lirik.
- Baris kosong dan baris yang diawali `#` diabaikan, sama seperti di `lyrics.txt`.
- Urutkan timing mengikuti urutan lirik.
- Waktu selesai harus lebih besar daripada waktu mulai.

Waktu selesai boleh dikosongkan. Jika dikosongkan, program memperkirakannya dari waktu mulai baris berikutnya. Untuk hasil paling presisi, isi kedua angka secara manual.

## 3. Contoh sederhana

Misalnya `lyrics.txt` berisi:

```text
# Baris pertama
I found a light inside the dark
And now I know where I belong
I will keep moving on
```

Maka `timing.txt` dapat berisi:

```text
# mulai selesai
0:12.40 0:15.60
0:15.90 0:18.20
0:20.50 0:23.10
```

Baris pertama mulai diketik pada 12.40 detik dan selesai pada 15.60 detik. Baris kedua baru dimulai pada 15.90 detik. Jeda kecil di antara baris memberi ruang agar pergantian teks tidak terasa bertumpuk.

Angka di atas hanya contoh. Sesuaikan dengan audio lagu yang sedang diproses.

## 4. Cara menemukan timestamp yang tepat

Cara yang disarankan adalah menggunakan Audacity atau audio editor lain yang menampilkan waveform dan timeline.

1. Buka file audio yang sama dengan file yang akan dipakai untuk render.
2. Pastikan posisi timeline berada di awal file, yaitu 0 detik.
3. Putar lagu dan cari kapan vokalis mulai mengucapkan setiap baris.
4. Catat waktu ketika awal kata atau suku kata pertama terdengar. Gunakan itu sebagai waktu mulai.
5. Catat waktu ketika kata terakhir pada baris tersebut selesai terdengar. Jadikan itu acuan waktu selesai.
6. Dengarkan ulang sambil melihat hasil preview. Geser waktu mulai atau selesai sedikit demi sedikit sampai gerak teks terasa mengikuti vokal.

Jangan mulai menghitung dari awal vokal jika file memiliki intro. Contohnya, jika intro berlangsung 12 detik, baris vokal pertama mungkin baru dimulai sekitar detik ke-12 pada timeline file.

## 5. Memperbaiki timing yang meleset

Gunakan gejala hasil render sebagai petunjuk:

| Gejala | Penyesuaian |
|---|---|
| Baris muncul sebelum vokal | Naikkan nilai timestamp mulai agar teks mulai lebih lambat |
| Baris muncul setelah vokal | Turunkan nilai timestamp mulai agar teks mulai lebih awal |
| Teks selesai diketik sebelum penyanyi selesai | Perbesar waktu selesai |
| Teks belum selesai saat frasa vokal berakhir | Perkecil waktu selesai |
| Pergantian baris terasa terlalu rapat | Beri jeda lebih panjang sebelum waktu mulai baris berikutnya |
| Baris terakhir muncul terlalu dekat dengan akhir video | Periksa timestamp dan sisakan ruang untuk bagian outro |

Contoh: jika baris seharusnya mulai pada 18.20 detik tetapi sekarang mulai pada 17.70 detik, ubah angka pertama dari `17.70` menjadi `18.20`.

Lakukan perubahan kecil, misalnya 0.10 sampai 0.30 detik, lalu render ulang untuk membandingkan. Jangan langsung menggeser semua baris jika hanya satu bagian yang tidak cocok.

## 6. Alur kerja yang direkomendasikan

### Langkah A: siapkan lirik

Buat `songs/nama_lagu/lyrics.txt`. Pisahkan lirik berdasarkan frasa yang ingin ditampilkan. Jangan menggabungkan seluruh lagu menjadi satu baris panjang.

### Langkah B: buat tebakan timing otomatis

Pastikan folder belum memiliki `timing.txt`, lalu jalankan:

```powershell
python typosong.py --song "songs/nama_lagu" --lang go
```

Generator akan mencoba mendeteksi bagian vokal dan membagi baris berdasarkan panjang teks. Hasil perkiraannya ditulis ke:

```text
songs/nama_lagu/timing.auto.txt
```

Timing otomatis adalah titik awal, bukan jaminan sinkronisasi sempurna. Periksa hasilnya dengan audio.

### Langkah C: salin dan edit timing

Di PowerShell:

```powershell
Copy-Item "songs/nama_lagu/timing.auto.txt" "songs/nama_lagu/timing.txt"
```

Buka `timing.txt`, lalu sesuaikan waktu mulai dan selesai tiap baris. Jangan mengubah urutan barisnya.

### Langkah D: render ulang menggunakan timing manual

```powershell
python typosong.py --song "songs/nama_lagu" --lang go
```

Selama `timing.txt` tersedia di folder lagu, file tersebut akan digunakan otomatis.

### Langkah E: periksa satu frame

Untuk memeriksa tampilan pada waktu tertentu:

```powershell
python typosong.py --song "songs/nama_lagu" --lang go --still 18.5
```

Angka `18.5` adalah detik pada audio. Gambar preview tersimpan di folder lagu. Ulangi pada beberapa timestamp penting, lalu render video penuh setelah timing sudah sesuai.

## 7. Checklist sebelum render final

- [ ] Jumlah baris timing sama dengan jumlah baris lirik yang tidak kosong dan tidak diawali `#`.
- [ ] Waktu dihitung dari awal file audio.
- [ ] Setiap waktu mulai sesuai dengan awal frasa vokal.
- [ ] Setiap waktu selesai cukup untuk menampilkan seluruh teks pada baris tersebut.
- [ ] Timestamp berurutan dan tidak tertukar.
- [ ] Tidak ada waktu selesai yang lebih kecil atau sama dengan waktu mulai.
- [ ] Preview pada bagian awal, tengah, dan akhir lagu sudah diperiksa.

**Tips:** gunakan file audio yang sama untuk mencatat timestamp dan melakukan rendering. Memotong intro, mengganti versi lagu, atau mengubah durasi audio akan membuat timestamp lama tidak lagi cocok.
