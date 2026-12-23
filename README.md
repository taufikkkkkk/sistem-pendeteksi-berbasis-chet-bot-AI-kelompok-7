# TomatoVision AI (v0.2.0)

**Sistem Deteksi Kematangan Buah Tomat Berbasis Computer Vision & Chatbot Agronomi Lokal (Dr. Lycopersicon AI)**

Dikembangkan oleh **Kelompok 7 — Program Studi S1 Ilmu Komputer, Universitas Bina Bangsa Getsempena**.

---

## Ringkasan Proyek

**TomatoVision AI** adalah aplikasi web berbasis *Computer Vision* dan *Semantic Vector Search* yang dirancang untuk mengidentifikasi serta mengklasifikasikan tingkat kematangan buah tomat secara otomatis, baik melalui **Mode Upload Gambar** maupun **Mode Kamera Live Real-Time**.

Aplikasi ini terintegrasi langsung dengan **Dr. Lycopersicon AI**, asisten agronomi lokal yang berjalan 100% *offline* tanpa bergantung pada API berbayar atau model bahasa eksternal. Dengan integrasi ini, pengguna tidak hanya mendapatkan hasil deteksi visual dan statistik kematangan buah, tetapi juga dapat langsung berkonsultasi mengenai rekomendasi panen, penyimpanan pasca-panen, nutrisi, hingga penanganan hama dan penyakit tanaman tomat berdasarkan hasil *scan* secara kontekstual.

---

## Latar Belakang & Tujuan

Penentuan tingkat kematangan tomat secara manual sering kali bersifat subjektif, memakan waktu, dan kurang konsisten saat diterapkan pada jumlah buah yang banyak. Di sisi lain, petani maupun pelaku budidaya juga membutuhkan referensi agronomi yang cepat, akurat, dan bebas dari halusinasi AI terkait dosis pupuk atau pestisida.

**TomatoVision AI** hadir untuk menjawab kebutuhan tersebut melalui tiga tujuan utama:

1. **Otomatisasi Inspeksi Visual:** Mengklasifikasikan tingkat kematangan tomat secara cepat dan terukur menggunakan model deteksi objek YOLOv8 dengan lapisan penyaringan anti salah deteksi.
2. **Analisis Kuantitatif & Real-Time:** Menyajikan metrik jumlah buah, distribusi kelas kematangan, skor keyakinan (*confidence*), dan spektrum warna RGB untuk mendukung keputusan panen serta pasca-panen.
3. **Konsultasi Agronomi Offline yang Terkurasi:** Menyediakan asisten chatbot lokal berbasis basis pengetahuan MySQL yang ringan, responsif, tahan terhadap salah ketik (*typo*), dan terkunci pada data agronomi valid.

---

## Fitur Utama

### 1. Deteksi Kematangan Tomat (*Guarded YOLOv8 Engine*)

- **Klasifikasi 3 Kelas Kematangan:** Mendeteksi dan mengelompokkan buah tomat secara otomatis ke dalam tiga kategori utama — **Matang**, **Setengah Matang**, dan **Muda/Mentah** — lengkap dengan nilai *confidence score* pada setiap objek.
- **Filter Multi-Objek (Anti Salah Deteksi):**
  - Menggunakan *guard model* (`yolov8n.pt`) untuk menyaring objek non-tomat seperti manusia, botol, gelas, dan cangkir agar tidak ikut terklasifikasi.
  - Menerapkan filter rasio aspek bentuk buah dan batas luas area (*bounding box area threshold*) untuk menekan *false positive*.
  - Menggunakan `agnostic_nms=True` guna mencegah satu buah tomat yang sama terhitung ganda oleh kelas yang berbeda.
- **Mode Upload Gambar (`/`):**
  - Mendukung unggah gambar via *drag & drop* maupun pemilihan file berformat `JPG`, `JPEG`, dan `PNG`.
  - Menampilkan ringkasan kartu KPI (*Key Performance Indicators*) untuk total buah dan rincian per kelas kematangan.
  - Menampilkan visualisasi *Bounding Box*, tabel rincian identifikasi per objek, grafik **Spektrum Warna RGB**, serta tombol unduh hasil analisis.
- **Mode Kamera Live Real-Time (`/live_view`):**
  - Mendukung tiga sumber kamera: **Webcam Laptop (`0`)**, **Kamera USB HP (`1`)**, dan **IP Webcam URL**.
  - Dilengkapi tombol **Proses Analisis AI** (*Start/Pause*) agar *live stream* kamera tetap ringan saat dalam kondisi *standby*.
  - Dilengkapi tombol **Tangkap Hasil** (*Snapshot*) untuk mengunci analisis *frame* terakhir dan meneruskannya ke sesi konsultasi chatbot.
  - Panel **Penghitung Otomatis Real-Time** yang memuat *progress bar* proporsi kematangan, rekomendasi panen/penyimpanan otomatis, serta tabel objek aktif yang tersinkronisasi penuh dengan chatbot.

### 2. Dr. Lycopersicon AI (Chatbot Agronomi 100% Offline)

- **Tanpa API Eksternal & Tanpa Ollama:** Berjalan sepenuhnya secara lokal di mesin pengguna dengan konsumsi sumber daya ringan dan waktu respons instan, tanpa memerlukan koneksi internet maupun kunci API pihak ketiga.
- **Semantic Vector Search + Character Tri-Gram:** Menggunakan algoritma *Cosine Similarity* yang memadukan pembobotan kata (`w_`) dan fragmen 3 huruf (*character tri-gram* `g_`). Pendekatan ini membuat chatbot tetap mampu memahami bahasa sehari-hari maupun pertanyaan yang mengandung salah ketik (*typo*).
- **125 Modul Pengetahuan Terkurasi:** Seluruh basis pengetahuan tersimpan rapi di database MySQL (`tomatovision_ai`), mencakup topik hama, penyakit tanaman, kebutuhan nutrisi, teknik budidaya, hingga penanganan pasca-panen. Seluruh jawaban serta dosis pupuk dan pestisida dikunci pada data terkurasi untuk mencegah halusinasi AI.
- **Sadar Konteks Hasil Scan:** Terhubung langsung dengan hasil deteksi gambar maupun *snapshot* kamera live melalui tombol **Analisis Scan** dan **Konsultasi Hasil Live**, sehingga jawaban chatbot relevan dengan kondisi buah yang baru saja dipindai.

---

## Alur Kerja Sistem

1. **Input Visual:** Pengguna mengunggah gambar buah tomat di Mode Gambar atau mengaktifkan aliran kamera di Mode Kamera Live.
2. **Inferensi & Penyaringan (*Guarded Pipeline*):** Backend Flask menjalankan model kustom `tomato_detector.pt` bersama *guard model* `yolov8n.pt`, lalu menyaring deteksi menggunakan filter rasio aspek, luas area, dan `agnostic_nms=True`.
3. **Ekstraksi Statistik & Visualisasi:** Sistem menghasilkan citra beranotasi *Bounding Box*, menghitung metrik jumlah per kelas kematangan, serta membuat grafik histogram **Spektrum Warna RGB** (pada Mode Upload Gambar).
4. **Sinkronisasi Konteks ke Chatbot:** Data ringkasan hasil deteksi atau *snapshot* live disimpan sebagai konteks sesi agar bisa langsung dianalisis oleh **Dr. Lycopersicon AI**.
5. **Pencarian Semantik Lokal:** Saat pengguna mengirim pertanyaan ke `/chat_ai`, `chat_service.py` mengubah kueri menjadi vektor kata (`w_`) dan *tri-gram* (`g_`), menghitung kemiripan (*Cosine Similarity*) terhadap tabel `knowledge_vectors` di MySQL, lalu mengembalikan respons agronomi yang paling relevan serta mencatat riwayat ke `chat_logs`.

---

## Teknologi yang Digunakan

| Komponen | Teknologi | Peran dalam Sistem |
| :--- | :--- | :--- |
| **Backend** | Python 3.11, Flask | Server aplikasi web, *routing* API, manajemen *live stream* MJPEG, dan orkestrasi pipeline AI |
| **Computer Vision** | Ultralytics YOLOv8, OpenCV (`cv2`), NumPy, Matplotlib | Deteksi & klasifikasi kematangan tomat, *guard filtering*, pemrosesan frame kamera, dan grafik RGB |
| **Chatbot Engine** | Custom Semantic Vector Search (*Cosine Similarity* & *Tri-Gram*) | Pencocokan kueri lokal tahan *typo* tanpa ketergantungan LLM/API eksternal |
| **Database** | MySQL (Laragon / HeidiSQL) | Penyimpanan 125 modul pengetahuan (`knowledge_vectors`), template respons, dan `chat_logs` |
| **Frontend** | HTML5, CSS3, Bootstrap 5, Bootstrap Icons, Vanilla JavaScript, Custom SVG | Antarmuka responsif untuk Mode Upload Gambar, Mode Kamera Live, dan Widget Chatbot |

---

## Struktur Proyek

```text
sistem-pendeteksi-berbasis-chet-bot-AI-kelompok-7/
├── app.py                   # Server Flask, pipeline Guarded YOLOv8, live stream, & API routes
├── chat_service.py          # Mesin Semantic Vector Search Dr. Lycopersicon AI
├── pasang_chat.py           # Skrip bantu inisialisasi / integrasi modul chatbot
├── setup_model.py           # Skrip konfigurasi dan persiapan model deteksi
├── get_dataset.py           # Skrip pengambilan dataset pelatihan
├── download_yolo_data.py    # Skrip unduh dataset berformat YOLO
├── download_negatives.py    # Skrip unduh sampel negatif untuk mengurangi false positive
├── train_model.py           # Skrip pelatihan model deteksi
├── train_yolo.py            # Skrip pelatihan khusus arsitektur YOLOv8
├── yolov8n.pt               # Guard model YOLOv8 untuk penyaringan objek non-tomat
├── requirements.txt         # Daftar dependensi Python proyek
├── tomatovision_ai.sql      # Backup database MySQL (125 modul pengetahuan agronomi)
├── model/
│   └── tomato_detector.pt   # Model YOLOv8 kustom untuk deteksi kematangan tomat
├── templates/
│   └── index.html           # Antarmuka Mode Gambar, Mode Kamera Live, & Widget Chatbot
├── static/
│   ├── css/                 # Stylesheet kustom antarmuka aplikasi
│   ├── uploads/             # Penyimpanan sementara gambar input (diabaikan di Git)
│   └── results/             # Output bounding box & grafik spektrum RGB (diabaikan di Git)
├── runs/
│   └── detect/              # Direktori hasil evaluasi / inferensi YOLO
├── yolo_dataset/            # Struktur direktori dataset pelatihan YOLO
├── .gitignore               # Mengecualikan venv, cache Python, dan file hasil sementara
└── README.md                # Dokumentasi utama proyek
```

---

## Panduan Instalasi & Menjalankan Lokal (Windows)

### 1. Prasyarat

Pastikan perangkat Windows Anda telah terpasang:

- **Python 3.11** (disarankan mencentang *Add Python to PATH* saat instalasi)
- **Laragon** (atau server MySQL lokal lainnya) beserta **HeidiSQL**
- **Git** untuk mengkloning repositori
- File model `model/tomato_detector.pt` (atau `best.pt`) dan `yolov8n.pt`

### 2. Clone Repository

Buka **PowerShell** atau **Terminal**, lalu jalankan perintah berikut:

```powershell
git clone [https://github.com/taufikkkkkkk/sistem-pendeteksi-berbasis-chet-bot-AI-kelompok-7.git](https://github.com/taufikkkkkkk/sistem-pendeteksi-berbasis-chet-bot-AI-kelompok-7.git)
cd sistem-pendeteksi-berbasis-chet-bot-AI-kelompok-7
```

### 3. Buat Virtual Environment & Install Dependensi

Buat lingkungan virtual Python agar dependensi tidak bentrok dengan paket sistem, lalu pasang pustaka yang dibutuhkan:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Atau jika ingin menginstal paket inti secara manual:

```powershell
pip install flask ultralytics opencv-python numpy matplotlib mysql-connector-python
```

### 4. Setup Database MySQL (`tomatovision_ai`)

1. Buka aplikasi **Laragon**, lalu klik **Start All** untuk menjalankan layanan MySQL.
2. Klik tombol **Database** pada Laragon untuk membuka **HeidiSQL**.
3. Buat database baru dengan nama `tomatovision_ai`.
4. Klik database `tomatovision_ai`, lalu pilih menu **File → Load SQL file...**.
5. Pilih file `tomatovision_ai.sql` dari direktori proyek, kemudian tekan **F9** (*Run*) untuk mengimpor seluruh tabel (`knowledge_vectors`, `chat_logs`, serta template respons).

### 5. Jalankan Aplikasi

Pastikan *virtual environment* (`venv`) masih aktif, lalu jalankan server Flask:

```powershell
python app.py
```

Setelah server aktif, buka browser dan akses:

- **Mode Upload Gambar:** `http://127.0.0.1:5000`
- **Mode Kamera Live:** `http://127.0.0.1:5000/live_view`

---

## Panduan Penggunaan Singkat

### Mode Upload Gambar

1. Buka `http://127.0.0.1:5000`.
2. Seret dan lepas (*drag & drop*) gambar tomat atau klik area unggah untuk memilih file (`JPG`/`JPEG`/`PNG`).
3. Tunggu proses inferensi selesai untuk melihat *Bounding Box*, kartu KPI jumlah buah per kelas, tabel identifikasi, dan grafik **Spektrum Warna RGB**.
4. Klik **Analisis Scan** untuk mengirim ringkasan hasil deteksi langsung ke chatbot **Dr. Lycopersicon AI**, atau klik tombol unduh untuk menyimpan hasil visual.

### Mode Kamera Live Real-Time

1. Buka `http://127.0.0.1:5000/live_view`.
2. Pilih sumber kamera yang diinginkan: `0` (Webcam Laptop), `1` (Kamera USB HP), atau masukkan **IP Webcam URL**.
3. Klik **Proses Analisis AI** (*Start*) untuk mengaktifkan deteksi *real-time* dan memantau panel **Penghitung Otomatis**.
4. Klik **Tangkap Hasil** (*Snapshot*) untuk mengunci hasil *frame* terakhir, lalu klik **Konsultasi Hasil Live** untuk berdiskusi dengan **Dr. Lycopersicon AI**.

---

## Daftar Endpoint API Utama

| Method | Endpoint | Fungsi |
| :--- | :--- | :--- |
| `GET` | `/` | Menampilkan halaman utama Mode Upload Gambar |
| `POST` | `/predict` | Menjalankan deteksi Guarded YOLOv8 pada gambar unggahan dan membuat grafik histogram RGB |
| `GET` | `/live_view` | Menampilkan halaman Mode Kamera Live & Penghitung Otomatis |
| `GET` | `/video_feed` | Mengalirkan *stream* MJPEG kamera secara *real-time* |
| `POST` | `/set_camera` | Mengganti sumber kamera aktif (`0`, `1`, atau URL IP Webcam) |
| `POST` | `/toggle_live_analysis` | Memulai (*Start*) atau menjeda (*Pause*) proses analisis AI pada aliran kamera live |
| `GET` | `/live_stats` | Mengambil data jumlah dan rincian objek terdeteksi secara *real-time* |
| `POST` | `/capture_live` | Mengunci *snapshot* hasil analisis kamera live ke dalam konteks chatbot |
| `POST` | `/reset_live_stats` | Mereset angka penghitung otomatis pada Mode Kamera Live |
| `POST` | `/chat_ai` | Endpoint konsultasi chatbot agronomi lokal **Dr. Lycopersicon AI** |

---

## Pemecahan Masalah Umum (*Troubleshooting*)

- **Kamera tidak muncul di Mode Live:** Pastikan tidak ada aplikasi lain yang sedang memakai webcam. Jika menggunakan kamera HP via USB, coba ubah sumber kamera dari `0` ke `1`, atau gunakan aplikasi IP Webcam dan masukkan URL *stream* yang sesuai.
- **Chatbot gagal merespons / error koneksi database:** Pastikan layanan MySQL di **Laragon** sudah berstatus berjalan (*Start All*), database bernama persis `tomatovision_ai`, dan file `tomatovision_ai.sql` sudah selesai diimpor tanpa error.
- **Model deteksi tidak ditemukan saat startup:** Periksa kembali apakah file `tomato_detector.pt` (atau `best.pt`) sudah berada di dalam folder `model/` dan `yolov8n.pt` tersedia di direktori root proyek.
- **PowerShell menolak aktivasi `venv`:** Jika muncul *ExecutionPolicy error* saat menjalankan `.\venv\Scripts\Activate.ps1`, jalankan terlebih dahulu:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## Tim Pengembang

**Kelompok 7 — Program Studi S1 Ilmu Komputer**  
**Universitas Bina Bangsa Getsempena**

| No | Nama Anggota |
| :--- | :--- |
| 1 | Hasdan Fauji |
| 2 | Muhammad Subhan |
| 3 | Taufik Rahman |
| 4 | Vira Adelia |
| 5 | Iman Zandra |
