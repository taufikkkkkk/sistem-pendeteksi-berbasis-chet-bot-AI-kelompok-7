# Panduan Pengguna — TomatoVision AI (v0.2.0)

Dokumen ini merupakan panduan lengkap bagi pengguna untuk mengoperasikan **TomatoVision AI (v0.2.0)** beserta asisten agronomi lokal **Dr. Lycopersicon AI** pada sistem operasi Windows.

---

## 1. Persiapan Sebelum Memulai

Sebelum membuka aplikasi di browser, pastikan seluruh layanan lokal sudah berjalan dengan benar:

1. **Jalankan Server Database (Laragon / MySQL):**
   - Buka aplikasi **Laragon** lalu klik **Start All**.
   - Pastikan layanan **MySQL** berstatus aktif dan database `tomatovision_ai` sudah diimpor dari file `tomatovision_ai.sql`.
2. **Aktifkan Server Aplikasi Flask:**
   - Buka **PowerShell** di dalam folder proyek `sistem-pendeteksi-berbasis-chet-bot-AI-kelompok-7`.
   - Aktifkan *virtual environment* dan jalankan `app.py`:

```powershell
.\venv\Scripts\Activate.ps1
python app.py
```

3. **Akses Aplikasi melalui Browser:**
   - **Mode Upload Gambar:** `http://127.0.0.1:5000`
   - **Mode Kamera Live:** `http://127.0.0.1:5000/live_view`

---

## 2. Panduan Mode Upload Gambar (`/`)

Mode ini cocok digunakan untuk menganalisis foto buah tomat satu per satu maupun beberapa buah sekaligus dengan laporan visual yang detail.

### Tips Pengambilan Foto yang Optimal
- Gunakan pencahayaan alami atau lampu yang merata agar warna kulit tomat terlihat jelas (hindari bayangan gelap yang menutupi permukaan buah).
- Gunakan latar belakang yang kontras dan tidak terlalu ramai agar proses segmentasi dan grafik warna lebih akurat.
- Pastikan format file yang diunggah adalah **`JPG`**, **`JPEG`**, atau **`PNG`**.

### Langkah Penggunaan
1. Buka halaman utama di `http://127.0.0.1:5000`.
2. Seret dan lepas (*drag & drop*) file gambar ke kotak unggah, atau klik area unggah untuk memilih gambar dari komputer Anda.
3. Klik tombol proses deteksi dan tunggu beberapa saat hingga pipeline **Guarded YOLOv8** selesai menganalisis citra.
4. Periksa komponen hasil analisis yang tampil di layar:
   - **Kartu Ringkasan KPI:** Menampilkan total buah tomat yang terdeteksi beserta rincian jumlah untuk kategori **Matang**, **Setengah Matang**, dan **Muda/Mentah**.
   - **Citra Beranotasi (*Bounding Box*):** Menunjukkan posisi masing-masing buah lengkap dengan label kelas dan skor keyakinan (*confidence score*).
   - **Tabel Rincian Identifikasi:** Memuat daftar detail setiap objek yang berhasil terdeteksi.
   - **Grafik Spektrum Warna RGB:** Memvisualisasikan distribusi kanal warna Merah (*Red*), Hijau (*Green*), dan Biru (*Blue*) untuk membantu verifikasi kematangan buah.
5. **Tindak Lanjut Hasil:**
   - Klik tombol **Unduh Hasil** jika Anda ingin menyimpan gambar hasil deteksi ke perangkat lokal.
   - Klik tombol **Analisis Scan** untuk langsung mengirimkan ringkasan hasil deteksi ke **Dr. Lycopersicon AI** guna mendapatkan saran panen dan penanganan pasca-panen.

---

## 3. Panduan Mode Kamera Live Real-Time (`/live_view`)

Mode ini dirancang untuk inspeksi buah tomat secara langsung (*real-time*) menggunakan kamera laptop maupun kamera ponsel.

### Memilih Sumber Kamera

TomatoVision AI mendukung tiga jenis sumber kamera yang dapat diganti langsung dari antarmuka:

| Sumber Kamera | Nilai Input | Keterangan |
| :--- | :--- | :--- |
| **Webcam Laptop** | `0` | Kamera bawaan laptop/PC (*default*) |
| **Kamera USB HP** | `1` | Kamera eksternal atau ponsel yang dihubungkan via kabel USB (misalnya lewat DroidCam/Iriun) |
| **IP Webcam URL** | URL Stream | Alamat *stream* kamera ponsel via jaringan Wi-Fi lokal |

#### Cara Menghubungkan IP Webcam HP
1. Pastikan ponsel dan laptop terhubung ke **jaringan Wi-Fi yang sama**.
2. Buka aplikasi IP Webcam di ponsel, lalu jalankan server (*Start Server*).
3. Catat alamat URL yang muncul di layar ponsel (contoh: `http://192.168.1.10:8080/video`).
4. Masukkan URL tersebut pada kolom **Sumber Kamera** di halaman `/live_view`, lalu klik tombol ganti kamera.

### Mengoperasikan Kontrol Analisis Live
1. **Proses Analisis AI (*Start / Pause*):**
   - Saat halaman pertama kali dibuka, kamera dapat berada pada mode *standby* agar beban CPU/RAM tetap ringan.
   - Klik **Start** untuk memulai deteksi YOLOv8 secara *real-time*, dan klik **Pause** kapan saja saat ingin menghentikan inferensi sementara.
2. **Panel Penghitung Otomatis Real-Time:**
   - Memantau jumlah buah per kelas kematangan secara langsung.
   - Menampilkan *progress bar* proporsi kematangan, rekomendasi panen/penyimpanan otomatis, serta tabel objek aktif di depan kamera.
3. **Tangkap Hasil (*Snapshot*):**
   - Arahkan kamera dengan stabil ke buah tomat, lalu klik **Tangkap Hasil** untuk mengunci data analisis dari *frame* terakhir.
4. **Reset Penghitung:**
   - Gunakan tombol **Reset** untuk mengosongkan kembali data statistik penghitung otomatis sebelum memulai sesi pemeriksaan baru.
5. **Konsultasi Hasil Live:**
   - Setelah mengambil *snapshot*, klik **Konsultasi Hasil Live** agar **Dr. Lycopersicon AI** otomatis membaca konteks hasil pemeriksaan kamera Anda.

---

## 4. Memahami Klasifikasi & Filter Anti Salah Deteksi

### Kategori Tingkat Kematangan

| Kelas Kematangan | Karakteristik Umum | Arah Rekomendasi Penanganan |
| :--- | :--- | :--- |
| **Matang** | Dominan merah merata, siap konsumsi | Prioritaskan untuk segera dipanen, dipasarkan jarak dekat, atau dikonsumsi |
| **Setengah Matang** | Transisi warna kekuningan/jingga kemerahan | Cocok untuk distribusi jarak menengah atau penyimpanan beberapa hari hingga matang penuh |
| **Muda/Mentah** | Dominan hijau, tekstur masih keras | Belum siap panen; biarkan di tanaman atau simpan di suhu ruang jika sudah terpetik |

### Mengapa Objek Non-Tomat Tidak Terdeteksi?
TomatoVision AI menggunakan mekanisme **Guarded YOLOv8 Engine** untuk menjaga akurasi:
- **Guard Model (`yolov8n.pt`):** Secara otomatis menyaring objek non-tomat di sekitar area tangkapan seperti manusia, botol, gelas, dan cangkir.
- **Filter Rasio Aspek & Luas Area:** Membuang deteksi yang bentuk atau ukurannya tidak wajar dibandingkan proporsi buah tomat.
- **Agnostic NMS (`agnostic_nms=True`):** Memastikan satu buah tomat tidak terhitung dua kali pada dua kategori kematangan sekaligus.

---

## 5. Panduan Konsultasi dengan Dr. Lycopersicon AI

**Dr. Lycopersicon AI** adalah chatbot agronomi lokal yang berjalan **100% offline** tanpa API eksternal maupun Ollama. Mesin pencariannya menggunakan *Semantic Vector Search* (*Cosine Similarity*) dengan pembobotan kata (`w_`) dan *character tri-gram* (`g_`), sehingga tetap memahami bahasa sehari-hari maupun kesalahan ketik (*typo*).

### Topik Pengetahuan yang Tersedia (125 Modul Terkurasi)
Seluruh jawaban bersumber dari database MySQL `tomatovision_ai` dan terkunci pada referensi terkurasi untuk mencegah halusinasi dosis:
- **Hama Tanaman Tomat:** Identifikasi gejala serangan dan langkah pengendalian.
- **Penyakit Tanaman:** Penanganan penyakit jamur, bakteri, dan virus pada daun maupun buah.
- **Nutrisi & Pemupukan:** Rekomendasi unsur hara dan jadwal pemupukan sesuai fase pertumbuhan.
- **Teknik Budidaya:** Persiapan media tanam, penyiraman, pemangkasan, dan perawatan rutin.
- **Pasca-Panen:** Cara penyimpanan, sortasi kematangan, dan pencegahan pembusukan buah.

### Contoh Pertanyaan yang Bisa Diajukan
- *"Cara menyimpan tomat setengah matang biar tidak cepat busuk?"*
- *"Daun tomat menggulung dan menguning, itu penyakit apa dan obatnya apa?"*
- *"Dosis pupuk untuk fase pembuahan tomat?"*
- *"Hama ulat buah pada tomat cara atasinya gimana?"*
- *"Buah hasil scan tadi sebaiknya langsung dipanen atau ditunggu dulu?"* *(setelah klik **Analisis Scan** atau **Konsultasi Hasil Live**)*

---

## 6. Pertanyaan Umum & Pemecahan Masalah (FAQ)

| Masalah | Penyebab Umum | Solusi |
| :--- | :--- | :--- |
| **Halaman tidak bisa dibuka di browser** | Server Flask (`app.py`) belum dijalankan atau sudah berhenti | Jalankan ulang `python app.py` di PowerShell dengan `venv` aktif |
| **Chatbot tidak membalas / muncul error database** | Layanan MySQL di Laragon belum aktif atau database `tomatovision_ai` belum diimpor | Buka Laragon → klik **Start All** → pastikan `tomatovision_ai.sql` sudah diimpor di HeidiSQL |
| **Kamera live tidak tampil (layar hitam)** | Kamera sedang dipakai aplikasi lain atau indeks kamera salah | Tutup aplikasi lain (Zoom/Meet/Camera), lalu coba ganti sumber antara `0` dan `1` |
| **IP Webcam tidak tersambung** | HP dan laptop berada di jaringan Wi-Fi berbeda atau URL kurang `/video` | Sambungkan ke Wi-Fi yang sama dan pastikan alamat URL stream benar |
| **Tomat tidak terdeteksi pada foto/live** | Cahaya terlalu gelap, gambar buram, atau objek terlalu kecil/terpotong | Perbaiki pencahayaan, dekatkan kamera secukupnya, dan pastikan buah terlihat utuh |
| **File gambar ditolak saat upload** | Format gambar bukan JPG/JPEG/PNG (misalnya WEBP atau HEIC) | Konversi gambar terlebih dahulu ke format `.jpg` atau `.png` |

---

## 7. Informasi Pengembang

Panduan ini disusun untuk mendukung penggunaan **TomatoVision AI (v0.2.0)** yang dikembangkan oleh **Kelompok 7 — Program Studi S1 Ilmu Komputer, Universitas Bina Bangsa Getsempena**:

1. Hasdan Fauji
2. Muhammad Subhan
3. Taufik Rahman
4. Vira Adelia
5. Iman Zandra
