# sistem-pendeteksi-berbasis-chet-bot-AI-kelompok-7
# TomatoVision AI (v0.2.0)

**TomatoVision AI** adalah aplikasi web berbasis *Computer Vision* dan *Semantic Vector Search* untuk mendeteksi tingkat kematangan buah tomat secara otomatis (Mode Gambar & Mode Kamera Live) yang terintegrasi langsung dengan asisten agronomi lokal **Dr. Lycopersicon AI**.

---

## Fitur Utama

### 1. Deteksi Kematangan Tomat (Guarded YOLOv8 Engine)
* **Klasifikasi 3 Kelas Kematangan:** Mendeteksi dan mengelompokkan buah tomat ke dalam kategori **Matang**, **Setengah Matang**, dan **Muda/Mentah** beserta skor keyakinan (*confidence*).
* **Filter Multi-Objek (Anti Salah Deteksi):** Dilengkapi *guard model* (`yolov8n.pt`) untuk menyaring objek non-tomat (manusia, botol, gelas, cangkir), filter rasio aspek bentuk buah, batas luas area, serta `agnostic_nms=True` agar satu buah tidak terhitung ganda.
* **Mode Upload Gambar:** Mendukung *drag & drop* citra (JPG/JPEG/PNG), ringkasan kartu KPI, pemetaan *Bounding Box*, tabel rincian identifikasi, grafik **Spektrum Warna RGB**, dan fitur unduh hasil.
* **Mode Kamera Live Real-Time:**
  * Mendukung **Webcam Laptop (`0`)**, **Kamera USB HP (`1`)**, dan **IP Webcam URL**.
  * Tombol **Proses Analisis AI** (*Start/Pause*) agar kamera tetap ringan saat *standby*.
  * Tombol **Tangkap Hasil** (*Snapshot*) untuk mengunci analisis frame terakhir.
  * Panel **Penghitung Otomatis Real-Time** lengkap dengan bar proporsi kematangan, rekomendasi panen/penyimpanan otomatis, dan tabel objek aktif yang tersinkronisasi penuh dengan chatbot.

### 2. Dr. Lycopersicon AI (Chatbot Agronomi 100% Offline)
* **Tanpa API Eksternal & Tanpa Ollama:** Berjalan penuh secara lokal (*offline*) dengan beban komputasi ringan dan respons instan.
* **Semantic Vector Search + Tri-Gram:** Menggunakan algoritma *Cosine Similarity* dengan pembobotan kata (`w_`) dan fragmen 3 huruf (*character tri-gram* `g_`), sehingga tetap memahami bahasa sehari-hari maupun kesalahan ketik (*typo*).
* **125 Modul Pengetahuan Terkurasi:** Tersimpan di database MySQL (`tomatovision_ai`) mencakup kategori hama, penyakit, nutrisi, budidaya, hingga penanganan pasca-panen. Jawaban dan dosis pupuk/pestisida terkunci pada data valid untuk mencegah halusinasi AI.
* **Sadar Konteks Hasil Scan:** Terhubung langsung dengan hasil deteksi gambar maupun kamera live melalui tombol **Analisis Scan** dan **Konsultasi Hasil Live**.

---

## Teknologi yang Digunakan

| Komponen | Teknologi |
| :--- | :--- |
| **Backend** | Python 3.11, Flask |
| **Computer Vision** | Ultralytics YOLOv8, OpenCV (`cv2`), NumPy, Matplotlib |
| **Chatbot Engine** | Custom Semantic Vector Search (Cosine Similarity & Tri-Gram) |
| **Database** | MySQL (Laragon / HeidiSQL) |
| **Frontend** | HTML5, CSS3, Bootstrap 5, Bootstrap Icons, Vanilla JavaScript, Custom SVG |

---

## Struktur Proyek

```text
tomato_ripeness_detector/
├── app.py                  # Server Flask, pipeline YOLO, live stream, & API routes
├── chat_service.py         # Mesin Semantic Vector Search Dr. Lycopersicon AI
├── tomatovision_ai.sql     # Backup database MySQL (125 modul pengetahuan agronomi)
├── model/
│   └── tomato_detector.pt  # Model YOLO kustom deteksi kematangan tomat
├── templates/
│   └── index.html          # Antarmuka Mode Gambar, Kamera Live, & Widget Chatbot
├── static/
│   ├── uploads/            # Penyimpanan sementara gambar input (diabaikan di Git)
│   └── results/            # Output bounding box & grafik RGB (diabaikan di Git)
├── .gitignore              # Mengecualikan venv, cache, dan file gambar
└── README.md
