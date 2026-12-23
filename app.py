import os

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
os.environ["OMP_NUM_THREADS"] = "1"

import re
import json
import time
import threading
import cv2
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from flask import Flask, request, render_template, redirect, url_for, send_from_directory, Response, jsonify
from werkzeug.utils import secure_filename
from ultralytics import YOLO

try:
    from chat_service import get_ai_response
except Exception:
    def get_ai_response(msg, ctx=None):
        return "Layanan AI Agronomi sedang memuat. Silakan ajukan pertanyaan kembali!"

app = Flask(__name__)
app.secret_key = 'tomatovision_yolo_pure_master_v53'

UPLOAD_FOLDER = os.path.join('static', 'uploads')
RESULT_FOLDER = os.path.join('static', 'results')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(RESULT_FOLDER, exist_ok=True)

CAMERA_SOURCE = 0
CAMERA_ACTIVE = False
CAMERA_SESSION_ID = 0

# ==============================================================================
# STATE LIVE ANALYSIS, MODEL LOCK & PENGHITUNG OTOMATIS (THREAD-SAFE)
# ==============================================================================
live_lock = threading.Lock()
model_lock = threading.Lock()
camera_access_lock = threading.Lock()

LIVE_ANALYSIS_ACTIVE = False
LIVE_EPOCH = 0
LAST_RAW_FRAME = None

LIVE_STATS_DATA = {
    'total': 0,
    'matang': 0,
    'setengah': 0,
    'mentah': 0,
    'detections': []
}

LAST_SCAN_CONTEXT = {
    'has_scan': False,
    'total': 0,
    'matang': 0,
    'setengah': 0,
    'mentah': 0,
    'timestamp': None
}


def build_empty_stats():
    return {
        'total': 0,
        'matang': 0,
        'setengah': 0,
        'mentah': 0,
        'detections': []
    }


def sync_scan_context_locked(stats_dict, has_scan=True):
    """Panggil hanya di dalam blok `with live_lock:`."""
    global LAST_SCAN_CONTEXT
    LAST_SCAN_CONTEXT = {
        'has_scan': bool(has_scan),
        'total': int(stats_dict.get('total', 0)),
        'matang': int(stats_dict.get('matang', 0)),
        'setengah': int(stats_dict.get('setengah', 0)),
        'mentah': int(stats_dict.get('mentah', 0)),
        'timestamp': time.strftime("%H:%M:%S") if has_scan else None
    }


# ==============================================================================
# 1. INISIALISASI MODEL YOLO (TOMATO DETECTOR + GUARD MODEL)
# ==============================================================================
MODEL_PATH = os.path.join('model', 'tomato_detector.pt')
if not os.path.exists(MODEL_PATH):
    fallback_path = os.path.join('model', 'best.pt')
    MODEL_PATH = fallback_path if os.path.exists(fallback_path) else 'best.pt'

tomato_detector = YOLO(MODEL_PATH)
person_guard = YOLO('yolov8n.pt')

print("=" * 60)
print(f"[TomatoVision AI] Model Tomat Aktif : {MODEL_PATH}")
print(f"[TomatoVision AI] Kelas Terdaftar   : {tomato_detector.names}")
print(f"[TomatoVision AI] Guard Filter      : Aktif (Manusia, Gelas, Cangkir, Botol)")
print(f"[TomatoVision AI] Agnostic NMS      : Aktif (Anti Deteksi Ganda)")
print("=" * 60)


# ==============================================================================
# 2. PEMETAAN LABEL KEMATANGAN TOMAT
# ==============================================================================
def map_yolo_label(raw_name):
    name = str(raw_name).lower().replace(' ', '_').replace('-', '_').strip()

    # 1. Setengah Matang ('half_ripe', 'turning')
    if 'half' in name or 'setengah' in name or 'turning' in name or 'orange' in name or 'yellow' in name:
        return 'Setengah Matang', 'setengah', (0, 215, 255)

    # 2. Muda / Mentah ('not_ripe', 'raw', 'unripe')
    elif 'not_ripe' in name or 'raw' in name or 'unripe' in name or 'mentah' in name or 'muda' in name or 'green' in name:
        return 'Muda/Mentah', 'mentah', (39, 110, 243)

    # 3. Matang Penuh ('ripe')
    elif 'ripe' in name or 'matang' in name or 'red' in name:
        return 'Matang', 'matang', (46, 204, 113)

    return 'Matang', 'matang', (46, 204, 113)


# ==============================================================================
# 3. PIPELINE DETEKSI CITRA DENGAN FILTER MULTI-OBJEK & ANTI DOUBLE-COUNT
# ==============================================================================
def process_frame(img, is_live=False):
    orig_h, orig_w = img.shape[:2]
    total_frame_area = float(orig_h * orig_w)

    # Kunci inferensi YOLO agar tidak crash jika dipanggil bersamaan dari 2 thread
    with model_lock:
        # Guard Model: Manusia (0), Botol (39), Gelas Kaki (40), Cangkir/Mug (41)
        guard_results = person_guard.predict(
            source=img,
            classes=[0, 39, 40, 41],
            conf=0.25,
            device='cpu',
            verbose=False
        )

        # Deteksi Tomat dengan agnostic_nms=True agar 1 buah tidak terhitung 2 kelas sekaligus
        conf_thresh = 0.45 if is_live else 0.35
        results = tomato_detector.predict(
            source=img,
            conf=conf_thresh,
            iou=0.45,
            agnostic_nms=True,
            max_det=100,
            device='cpu',
            verbose=False
        )

    guard_boxes = []
    if len(guard_results) > 0 and guard_results[0].boxes is not None:
        guard_boxes = [b.xyxy[0].cpu().numpy().astype(int) for b in guard_results[0].boxes]

    detected_objects = []
    c_matang, c_setengah, c_mentah = 0, 0, 0

    if len(results) > 0 and results[0].boxes is not None:
        for box in results[0].boxes:
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy().astype(int)
            conf_val = float(box.conf[0].cpu().numpy()) * 100.0
            cls_id = int(box.cls[0].cpu().numpy())
            raw_label = tomato_detector.names.get(cls_id, str(cls_id))

            bw = max(0, x2 - x1)
            bh = max(0, y2 - y1)
            box_area = float(bw * bh)

            # Filter 0: Abaikan noise/pantulan sangat kecil
            if bw < 16 or bh < 16 or box_area <= 0:
                continue

            # Filter 1: Objek terlalu besar (latar belakang / wajah dekat)
            max_area_ratio = 0.35 if is_live else 0.45
            if box_area > (total_frame_area * max_area_ratio):
                continue

            # Filter 2: Bentuk tidak proporsional untuk buah bulat/oval
            aspect = float(bw) / float(bh + 1e-5)
            if not (0.55 <= aspect <= 1.75):
                continue

            # Filter 3: Tolak jika berada di area manusia, gelas, atau botol
            is_blocked = False
            for gx1, gy1, gx2, gy2 in guard_boxes:
                ix1, iy1 = max(x1, gx1), max(y1, gy1)
                ix2, iy2 = min(x2, gx2), min(y2, gy2)
                if ix2 > ix1 and iy2 > iy1:
                    inter_area = float((ix2 - ix1) * (iy2 - iy1))
                    if (inter_area / box_area) > 0.15:
                        is_blocked = True
                        break
            if is_blocked:
                continue

            final_label, badge_type, box_color = map_yolo_label(raw_label)

            if final_label == 'Matang':
                c_matang += 1
            elif final_label == 'Setengah Matang':
                c_setengah += 1
            else:
                c_mentah += 1

            # Gambar Bounding Box
            cv2.rectangle(img, (x1, y1), (x2, y2), box_color, 2 if is_live else 3)

            # Gambar Badge Tag
            text = f"{final_label}: {conf_val:.0f}%"
            (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 2)
            tag_y1 = max(0, y1 - 20)
            tag_y2 = max(20, y1)
            cv2.rectangle(img, (x1, tag_y1), (x1 + tw + 6, tag_y2), box_color, -1)
            cv2.putText(img, text, (x1 + 3, max(15, y1 - 4)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2, cv2.LINE_AA)

            detected_objects.append({
                'label': final_label,
                'confidence': f"{conf_val:.1f}%",
                'type': badge_type
            })

    stats_summary = {
        'total': len(detected_objects),
        'matang': c_matang,
        'setengah': c_setengah,
        'mentah': c_mentah,
        'detections': detected_objects
    }

    # Mode Upload langsung perbarui konteks chatbot; Mode Live dikunci lewat LIVE_EPOCH
    if not is_live:
        with live_lock:
            sync_scan_context_locked(stats_summary, has_scan=True)

    # HUD bar di bagian bawah frame agar tidak bertabrakan dengan badge status HTML
    if is_live:
        hud_bg = img.copy()
        cv2.rectangle(hud_bg, (10, orig_h - 42), (orig_w - 10, orig_h - 10), (20, 24, 33), -1)
        cv2.addWeighted(hud_bg, 0.78, img, 0.22, 0, img)
        hud_text = f"LIVE AI | Total: {len(detected_objects)} | Matang: {c_matang} | Setengah: {c_setengah} | Mentah: {c_mentah}"
        cv2.putText(img, hud_text, (18, orig_h - 21), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)

    return img, detected_objects, stats_summary


# ==============================================================================
# 4. ROUTE CHAT AI & LIVE ANALYSIS API (SINKRON 100%)
# ==============================================================================
@app.route('/chat_ai', methods=['POST'])
def chat_ai():
    data = request.get_json(silent=True) or {}
    user_message = str(data.get('message', '')).strip()
    if not user_message:
        return jsonify({'reply': 'Silakan ajukan pertanyaan seputar buah tomat, pemupukan, hama, atau hasil panen!'})

    # Failsafe 1: Jika frontend mengirim live_context, gunakan angka persis dari layar
    live_ctx = data.get('live_context')

    # Failsafe 2: Jika tombol "Konsultasi Hasil Live" mengirim angka di dalam teks pesan,
    # baca angka persis dari pesan tersebut agar tidak pernah beda dengan panel penghitung
    match_live_msg = re.search(
        r'mendeteksi\s+(\d+)\s+tomat\s*\(\s*(\d+)\s+matang,\s*(\d+)\s+setengah\s+matang,\s*(\d+)\s+mentah\s*\)',
        user_message,
        re.IGNORECASE
    )

    with live_lock:
        if isinstance(live_ctx, dict) and live_ctx.get('has_scan'):
            sync_scan_context_locked(live_ctx, has_scan=True)
        elif match_live_msg:
            parsed_ctx = {
                'total': int(match_live_msg.group(1)),
                'matang': int(match_live_msg.group(2)),
                'setengah': int(match_live_msg.group(3)),
                'mentah': int(match_live_msg.group(4))
            }
            sync_scan_context_locked(parsed_ctx, has_scan=True)
        elif CAMERA_ACTIVE and LIVE_STATS_DATA['total'] > 0:
            # Pastikan konteks chatbot selalu mengikuti penghitung live terbaru
            sync_scan_context_locked(LIVE_STATS_DATA, has_scan=True)

        current_ctx = dict(LAST_SCAN_CONTEXT)

    reply = get_ai_response(user_message, current_ctx)
    return jsonify({
        'reply': reply,
        'scan_context': current_ctx
    })


@app.route('/toggle_live_analysis', methods=['POST'])
def toggle_live_analysis():
    global LIVE_ANALYSIS_ACTIVE, LIVE_EPOCH
    data = request.get_json(silent=True) or {}
    with live_lock:
        if 'active' in data:
            LIVE_ANALYSIS_ACTIVE = bool(data['active'])
        else:
            LIVE_ANALYSIS_ACTIVE = not LIVE_ANALYSIS_ACTIVE

        # Naikkan epoch agar frame YOLO yang sedang diproses di latar belakang dibatalkan
        LIVE_EPOCH += 1
        current_state = LIVE_ANALYSIS_ACTIVE

        # Saat dijeda, kunci LAST_SCAN_CONTEXT persis sama dengan LIVE_STATS_DATA
        if not current_state and LIVE_STATS_DATA['total'] > 0:
            sync_scan_context_locked(LIVE_STATS_DATA, has_scan=True)

        locked_stats = {
            'total': LIVE_STATS_DATA['total'],
            'matang': LIVE_STATS_DATA['matang'],
            'setengah': LIVE_STATS_DATA['setengah'],
            'mentah': LIVE_STATS_DATA['mentah'],
            'detections': list(LIVE_STATS_DATA['detections'])
        }
    return jsonify({'active': current_state, 'stats': locked_stats})


@app.route('/live_stats', methods=['GET'])
def get_live_stats():
    with live_lock:
        payload = {
            'active': LIVE_ANALYSIS_ACTIVE,
            'total': LIVE_STATS_DATA['total'],
            'matang': LIVE_STATS_DATA['matang'],
            'setengah': LIVE_STATS_DATA['setengah'],
            'mentah': LIVE_STATS_DATA['mentah'],
            'detections': list(LIVE_STATS_DATA['detections'])
        }
    return jsonify(payload)


@app.route('/reset_live_stats', methods=['POST'])
def reset_live_stats():
    global LIVE_STATS_DATA, LIVE_EPOCH
    with live_lock:
        LIVE_EPOCH += 1
        LIVE_STATS_DATA = build_empty_stats()
        sync_scan_context_locked(LIVE_STATS_DATA, has_scan=False)
    return jsonify({'status': 'reset', 'stats': build_empty_stats()})


@app.route('/capture_live', methods=['POST'])
def capture_live():
    global LIVE_STATS_DATA, LIVE_EPOCH
    with live_lock:
        is_active = LIVE_ANALYSIS_ACTIVE
        raw_frame = LAST_RAW_FRAME.copy() if LAST_RAW_FRAME is not None else None
        current_stats = {
            'total': LIVE_STATS_DATA['total'],
            'matang': LIVE_STATS_DATA['matang'],
            'setengah': LIVE_STATS_DATA['setengah'],
            'mentah': LIVE_STATS_DATA['mentah'],
            'detections': list(LIVE_STATS_DATA['detections'])
        }

    if not is_active and raw_frame is not None:
        _, _, stats_summary = process_frame(raw_frame, is_live=True)
        with live_lock:
            LIVE_EPOCH += 1
            LIVE_STATS_DATA = stats_summary
            sync_scan_context_locked(stats_summary, has_scan=True)
            current_stats = {
                'total': stats_summary['total'],
                'matang': stats_summary['matang'],
                'setengah': stats_summary['setengah'],
                'mentah': stats_summary['mentah'],
                'detections': list(stats_summary['detections'])
            }
    else:
        with live_lock:
            sync_scan_context_locked(LIVE_STATS_DATA, has_scan=True)
            current_stats = {
                'total': LIVE_STATS_DATA['total'],
                'matang': LIVE_STATS_DATA['matang'],
                'setengah': LIVE_STATS_DATA['setengah'],
                'mentah': LIVE_STATS_DATA['mentah'],
                'detections': list(LIVE_STATS_DATA['detections'])
            }

    return jsonify({'status': 'ok', 'stats': current_stats})


# ==============================================================================
# 5. STREAMING KAMERA LIVE (AMAN DARI KONFLIK WEBCAM)
# ==============================================================================
def create_error_frame(message):
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    frame[:] = (30, 35, 45)
    cv2.putText(frame, "KAMERA TIDAK TERHUBUNG", (135, 210),
                cv2.FONT_HERSHEY_SIMPLEX, 0.85, (60, 76, 231), 2, cv2.LINE_AA)
    cv2.putText(frame, message, (75, 255),
                cv2.FONT_HERSHEY_SIMPLEX, 0.50, (200, 205, 215), 1, cv2.LINE_AA)
    ret, buffer = cv2.imencode('.jpg', frame)
    return buffer.tobytes() if ret else b''


def generate_frames():
    global CAMERA_SOURCE, CAMERA_ACTIVE, CAMERA_SESSION_ID, LIVE_STATS_DATA, LAST_RAW_FRAME

    with live_lock:
        CAMERA_SESSION_ID += 1
        my_session_id = CAMERA_SESSION_ID
        CAMERA_ACTIVE = True
        current_source = CAMERA_SOURCE

    with camera_access_lock:
        # Batalkan jika sudah ada permintaan stream yang lebih baru saat menunggu kamera dilepas
        with live_lock:
            if not CAMERA_ACTIVE or CAMERA_SESSION_ID != my_session_id:
                return

        if isinstance(current_source, int):
            camera = cv2.VideoCapture(current_source, cv2.CAP_DSHOW)
            if not camera.isOpened():
                camera = cv2.VideoCapture(current_source)
        else:
            camera = cv2.VideoCapture(current_source)

        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        if not camera.isOpened():
            err_bytes = create_error_frame(f"Gagal membuka sumber kamera: {current_source}.")
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + err_bytes + b'\r\n')
            camera.release()
            return

        try:
            while True:
                with live_lock:
                    if not CAMERA_ACTIVE or CAMERA_SESSION_ID != my_session_id or CAMERA_SOURCE != current_source:
                        break

                success, frame = camera.read()
                if not success or frame is None:
                    err_bytes = create_error_frame("Sinyal video terputus.")
                    yield (b'--frame\r\n'
                           b'Content-Type: image/jpeg\r\n\r\n' + err_bytes + b'\r\n')
                    break

                if current_source == 0:
                    frame = cv2.flip(frame, 1)
                else:
                    frame = cv2.resize(frame, (640, 480))

                with live_lock:
                    LAST_RAW_FRAME = frame.copy()
                    run_ai = LIVE_ANALYSIS_ACTIVE
                    my_epoch = LIVE_EPOCH

                if run_ai:
                    output_frame, _, stats_summary = process_frame(frame, is_live=True)
                    # KUNCI UTAMA: hanya perbarui hitungan & chatbot jika analisis masih aktif di epoch yang sama
                    with live_lock:
                        if LIVE_ANALYSIS_ACTIVE and LIVE_EPOCH == my_epoch:
                            LIVE_STATS_DATA = stats_summary
                            sync_scan_context_locked(stats_summary, has_scan=True)
                else:
                    output_frame = frame

                ret, buffer = cv2.imencode('.jpg', output_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
                if not ret:
                    continue

                frame_bytes = buffer.tobytes()
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
                time.sleep(0.01)
        finally:
            camera.release()


# ==============================================================================
# 6. ROUTE HALAMAN UTAMA & UPLOAD GAMBAR
# ==============================================================================
@app.route('/')
def index():
    global CAMERA_ACTIVE, CAMERA_SESSION_ID, LIVE_ANALYSIS_ACTIVE, LIVE_EPOCH
    with live_lock:
        CAMERA_ACTIVE = False
        CAMERA_SESSION_ID += 1
        LIVE_ANALYSIS_ACTIVE = False
        LIVE_EPOCH += 1
    return render_template('index.html', mode='upload', current_cam=CAMERA_SOURCE, img_path=None, detections=None)


@app.route('/live_view')
def live_view():
    global CAMERA_ACTIVE
    with live_lock:
        CAMERA_ACTIVE = True
    return render_template('index.html', mode='live', current_cam=CAMERA_SOURCE)


@app.route('/set_camera', methods=['POST'])
def set_camera():
    global CAMERA_SOURCE, CAMERA_ACTIVE, CAMERA_SESSION_ID, LIVE_ANALYSIS_ACTIVE, LIVE_EPOCH, LIVE_STATS_DATA
    cam_input = request.form.get('cam_source', '0').strip()

    if cam_input.isdigit():
        new_source = int(cam_input)
    else:
        if cam_input.startswith('http') and not cam_input.endswith('/video'):
            cam_input = cam_input.rstrip('/') + '/video'
        new_source = cam_input

    with live_lock:
        CAMERA_SOURCE = new_source
        CAMERA_ACTIVE = True
        CAMERA_SESSION_ID += 1
        LIVE_ANALYSIS_ACTIVE = False
        LIVE_EPOCH += 1
        LIVE_STATS_DATA = build_empty_stats()

    return redirect(url_for('live_view'))


@app.route('/video_feed')
def video_feed():
    return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')


@app.route('/predict', methods=['POST'])
def predict():
    global CAMERA_ACTIVE, CAMERA_SESSION_ID, LIVE_ANALYSIS_ACTIVE, LIVE_EPOCH
    with live_lock:
        CAMERA_ACTIVE = False
        CAMERA_SESSION_ID += 1
        LIVE_ANALYSIS_ACTIVE = False
        LIVE_EPOCH += 1

    if 'file' not in request.files or request.files['file'].filename == '':
        return redirect(url_for('index'))

    file = request.files['file']
    filename = f"{int(time.time())}_{secure_filename(file.filename) or 'tomato.jpg'}"
    input_path = os.path.join(UPLOAD_FOLDER, filename)
    file.save(input_path)

    img = cv2.imread(input_path)
    if img is None:
        return redirect(url_for('index'))

    h, w = img.shape[:2]
    if max(h, w) > 960:
        scale = 960 / float(max(h, w))
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)

    # Simpan salinan asli untuk grafik RGB agar tidak tercampur warna garis bounding box
    orig_img_for_hist = img.copy()

    output_filename = f"result_{filename}"
    output_path = os.path.join(RESULT_FOLDER, output_filename)
    hist_filename = f"hist_{filename}.png"
    hist_path = os.path.join(RESULT_FOLDER, hist_filename)

    processed_img, results, stats_summary = process_frame(img, is_live=False)
    cv2.imwrite(output_path, processed_img)

    plt.figure(figsize=(6, 3.8), facecolor='#ffffff')
    img_rgb = cv2.cvtColor(orig_img_for_hist, cv2.COLOR_BGR2RGB)
    for col, lab, c_hex in zip([0, 1, 2], ['Red', 'Green', 'Blue'], ['#e53935', '#43a047', '#1e88e5']):
        hist = cv2.calcHist([img_rgb], [col], None, [256], [0, 256])
        plt.plot(hist / hist.max() if hist.max() > 0 else hist, color=c_hex, label=f'{lab} Channel', linewidth=2)
    plt.title('Sebaran Intensitas Warna RGB', fontsize=11, fontweight='bold')
    plt.xlabel('Piksel')
    plt.ylabel('Frekuensi')
    plt.legend(loc='upper right')
    plt.tight_layout()
    plt.savefig(hist_path, dpi=130)
    plt.close('all')

    stats = {
        'total': stats_summary['total'],
        'matang': stats_summary['matang'],
        'setengah': stats_summary['setengah'],
        'mentah': stats_summary['mentah']
    }

    return render_template('index.html',
                           mode='upload',
                           current_cam=CAMERA_SOURCE,
                           img_path=os.path.join('results', output_filename).replace('\\', '/'),
                           hist_path=os.path.join('results', hist_filename).replace('\\', '/'),
                           detections=results,
                           stats=stats,
                           download_filename=output_filename)


@app.route('/download/<filename>')
def download_file(filename):
    return send_from_directory(RESULT_FOLDER, filename, as_attachment=True)


@app.route('/reset')
def reset():
    global CAMERA_ACTIVE, CAMERA_SESSION_ID, LIVE_ANALYSIS_ACTIVE, LIVE_EPOCH, LIVE_STATS_DATA
    with live_lock:
        CAMERA_ACTIVE = False
        CAMERA_SESSION_ID += 1
        LIVE_ANALYSIS_ACTIVE = False
        LIVE_EPOCH += 1
        LIVE_STATS_DATA = build_empty_stats()
        sync_scan_context_locked(LIVE_STATS_DATA, has_scan=False)

    for folder in [UPLOAD_FOLDER, RESULT_FOLDER]:
        for f in os.listdir(folder):
            file_path = os.path.join(folder, f)
            if os.path.isfile(file_path):
                try:
                    os.unlink(file_path)
                except Exception:
                    pass
    return redirect(url_for('index'))


if __name__ == '__main__':
    print("==================================================")
    print(" TomatoVision AI Server Aktif (Guarded YOLO Engine)!")
    print(" Buka browser di: http://127.0.0.1:5000")
    print("==================================================")
    app.run(debug=True, threaded=True, use_reloader=False)