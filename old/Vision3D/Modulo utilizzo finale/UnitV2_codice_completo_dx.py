#!/usr/bin/env python3
import sys
import os
import time
import requests
import subprocess
import serial
import cv2
import numpy as np
from datetime import datetime

# --- IMPORT LIBRERIE LOCALI SU UNITV2 ---
sys.path.append('/home/notebook')
import tflite_runtime.interpreter as tflite

# ======================================================
#                CONFIGURAZIONI GENERALI
# ======================================================
SD_PATH = "/media/sdcard/"
LOGFILE = os.path.join(SD_PATH, "log_unitv2_combined.txt")
RAW_UART_LOG = os.path.join(SD_PATH, "uart_raw_log.txt")

# --- Configurazione UART ---
UART_PORT = "/dev/ttyS1"
UART_BAUD = 57600

# --- Configurazione Missione ---
MISSION_TIMEOUT = 30  # Secondi di inattività (foto o video) prima di avviare analisi e upload
WIFI_CHECK_INTERVAL = 5 # Secondi tra i controlli WiFi

# --- Configurazione Dropbox ---
APP_KEY = "y9uejtkncx94wny"
APP_SECRET = "qmshm6n660nwzn2"
REFRESH_TOKEN = "Q4z-ElDG07oAAAAAAAAAATDvVYsbCF8EwM5ghTO5aiKu8dSFmgHGdJvNnvm9lOl_"
DROPBOX_DEST_ROOT = "/UnitV2_uploads_dx"

# ======================================================
#                CONFIGURAZIONI AI
# ======================================================
INPUT_SIZE = 320

# Modello: Cozze e Vongole
MODEL_PATH_COZZE = os.path.join(SD_PATH, "best_float32.tflite")
LABEL_PATH_COZZE = os.path.join(SD_PATH, "labels.txt")
CONF_THRESHOLD_COZZE = 0.45
NMS_THRESHOLD_COZZE = 0.4
REPORT_FILE_COZZE = "report_cozze_vongole.txt"

# Modello: Righello
MODEL_PATH_RIGHELLO = os.path.join(SD_PATH, "model.tflite")
LABEL_PATH_RIGHELLO = os.path.join(SD_PATH, "labels_righello.txt")
CONF_THRESHOLD_RIGHELLO = 0.60
NMS_THRESHOLD_RIGHELLO = 0.3
REPORT_FILE_RIGHELLO = "report_righello.txt"

# --- Variabili Globali di Stato ---
counter_photo = 0
counter_video = 0
mission_started = False
last_action_time = 0
current_mission_files = [] # Lista dei file originali della missione corrente
uart = None
_cached_token = None
_token_expiry = 0
interp_cozze = None
interp_righello = None
labels_cozze = []
labels_righello = []

# ======================================================
# 1. FUNZIONI DI LOG, LED E UTILITÀ
# ======================================================
def log(msg):
    timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    full = f"{timestamp} {msg}"
    try: print(full)
    except: pass
    try:
        with open(LOGFILE, "a") as f: f.write(full + "\n")
    except: pass

def raw_log(data): # Log grezzo dei dati UART ricevuti
    try:
        with open(RAW_UART_LOG, "a") as f:
            f.write(f"{time.time():.6f} {data!r}\n")
            f.flush()
            os.fsync(f.fileno())
    except: pass

def led(value):
    try:
        open('/sys/class/gpio/gpio0/direction','w').write('out')
        open('/sys/class/gpio/gpio0/value','w').write(str(value))
    except: pass

def flash(times=2, delay=0.1):
    for _ in range(times):
        led(0); time.sleep(delay); led(1); time.sleep(delay)

# ======================================================
# 2. FUNZIONI DI SISTEMA (UART, WIFI)
# ======================================================
def open_uart(): # Apertura porta UART
    global uart
    try:
        uart = serial.Serial(UART_PORT, UART_BAUD, timeout=0.5)
        uart.flushInput()
        log("[UART] Porta aperta")
    except Exception as e:
        log(f"[UART] Errore apertura porta: {e}")
        time.sleep(1)

def reopen_uart(): # Riavvio porta UART
    global uart
    log("[UART] Riavvio UART...")
    try: uart.close()
    except: pass
    time.sleep(0.25)
    open_uart()

def is_wifi_connected():
    try:
        # Controlla se c'è un ESSID associato
        ssid = subprocess.check_output("iwgetid -r", shell=True).decode().strip()
        if not ssid: return False
        # Controlla se si riesce a pingare un DNS esterno 
        subprocess.check_call(["ping", "-c", "1", "-W", "2", "8.8.8.8"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except:
        return False

def wait_for_wifi():
    """Blocca l'esecuzione finché non c'è connessione WiFi."""
    if is_wifi_connected(): return
    log("[WIFI] Connessione persa. In attesa di riconnessione...")
    led(1) # LED fisso acceso per indicare attesa WiFi
    while not is_wifi_connected():
        time.sleep(WIFI_CHECK_INTERVAL)
    log("[WIFI] Connesso.")
    led(0) # Spegni LED

# ======================================================
# 3. FUNZIONI FOTO/VIDEO
# ======================================================
def take_photo(depth_str=""):
    global counter_photo
    counter_photo += 1
    try:
        cam = cv2.VideoCapture(0)
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        for _ in range(5): cam.read() # Warmup breve
        ret, frame = cam.read()
        cam.release()
        if not ret:
            log("[PHOTO] Errore cattura")
            return None
        
        depth_clean = depth_str.replace("","_").replace("/","_").strip()
        depth_suffix = f"_d{depth_clean}" if depth_clean else ""
        fp = os.path.join(SD_PATH, f"photo_dx_{counter_photo:03d}{depth_suffix}.jpg")
        cv2.imwrite(fp, frame)
        flash()
        log(f"[PHOTO] Salvata {fp} (Prof: '{depth_str}')")
        return fp
    except Exception as e:
        log(f"[PHOTO] Eccezione: {e}")
        return None

def take_video(duration=5, depth_str=""):
    global counter_video
    counter_video += 1
    flash()
    try:
        camera = cv2.VideoCapture(0)
        frame_width = int(camera.get(3))
        frame_height = int(camera.get(4))
        
        depth_clean = depth_str.replace("","_").replace("/","_").strip()
        depth_suffix = f"_d{depth_clean}" if depth_clean else ""
        filepath = os.path.join(SD_PATH, f"video_dx_{counter_video:03d}{depth_suffix}.avi")
        
        out = cv2.VideoWriter(filepath, cv2.VideoWriter_fourcc('M','J','P','G'), 20, (frame_width, frame_height))
        start = time.time()
        while time.time() - start < duration:
            ret, frame = camera.read()
            if not ret: break
            out.write(frame)
        camera.release()
        out.release()
        log(f"[VIDEO] Salvato {filepath} (Prof: '{depth_str}')")
        return filepath
    except Exception as e:
        log(f"[VIDEO] Eccezione: {e}")
        return None

def parse_uart(raw): # Parsing comando UART e spacchettamento in header + comando + payload
    if not raw: return None
    raw_log(raw)
    if isinstance(raw, str): raw = raw.encode(errors="ignore")
    pos = raw.find(b'\xA5')
    if pos < 0: return None
    pkt = raw[pos:]
    if len(pkt) < 2: return None
    cmd = chr(pkt[1])
    payload_bytes = pkt[2:]
    try: payload = payload_bytes.decode("utf-8", errors="ignore").strip()
    except: payload = ""
    log(f"[UART] CMD={cmd} | PAYLOAD='{payload}'")
    if cmd == "P": return ("photo", payload)
    if cmd == "V": return ("video", payload)
    return None

# ======================================================
# 4. FUNZIONI AI (Caricamento e Analisi)
# ======================================================
def load_labels(path): # Carica etichette da file
    try:
        with open(path, 'r') as f: return [line.strip() for line in f.readlines() if line.strip()]
    except: return []

def load_ai_models(): # Caricamento modelli AI
    """Carica i modelli AI una volta sola all'inizio della fase di analisi."""
    global interp_cozze, interp_righello, labels_cozze, labels_righello
    if interp_cozze is not None and interp_righello is not None: return True # Già caricati

    log("[AI] Caricamento modelli...")
    try:
        interp_cozze = tflite.Interpreter(model_path=MODEL_PATH_COZZE)
        interp_cozze.allocate_tensors()
        labels_cozze = load_labels(LABEL_PATH_COZZE)
        log(f"[AI] Modello Cozze OK. Classi: {len(labels_cozze)}")

        interp_righello = tflite.Interpreter(model_path=MODEL_PATH_RIGHELLO)
        interp_righello.allocate_tensors()
        labels_righello = load_labels(LABEL_PATH_RIGHELLO)
        log(f"[AI] Modello Righello OK. Classi: {len(labels_righello)}")
        return True
    except Exception as e:
        log(f"[AI] ERRORE CRITICO CARICAMENTO MODELLI: {e}")
        return False

def custom_nms_numpy(boxes, confidences, nms_threshold): # NMS personalizzata in NumPy
    if len(boxes) == 0: return []
    boxes_np = np.array(boxes); scores_np = np.array(confidences)
    x1 = boxes_np[:, 0]; y1 = boxes_np[:, 1]
    x2 = boxes_np[:, 0] + boxes_np[:, 2]; y2 = boxes_np[:, 1] + boxes_np[:, 3]
    areas = (x2 - x1 + 1) * (y2 - y1 + 1)
    idxs = np.argsort(scores_np)
    pick = []
    while len(idxs) > 0:
        last = len(idxs) - 1; i = idxs[last]
        pick.append(i)
        xx1 = np.maximum(x1[i], x1[idxs[:last]]); yy1 = np.maximum(y1[i], y1[idxs[:last]])
        xx2 = np.minimum(x2[i], x2[idxs[:last]]); yy2 = np.minimum(y2[i], y2[idxs[:last]])
        w = np.maximum(0, xx2 - xx1 + 1); h = np.maximum(0, yy2 - yy1 + 1)
        intersection = w * h
        iou = intersection / (areas[i] + areas[idxs[:last]] - intersection)
        to_delete = np.where(iou > nms_threshold)[0]
        idxs = np.delete(idxs, np.concatenate(([last], to_delete)))
    return pick

def analyze_image(interpreter, image_path, labels, conf_threshold, nms_threshold, debug_suffix): # Analisi immagine con modello AI
    """
    Analizza un'immagine con parametri variabili.
    Args:
        interpreter: Il modello TFLite caricato.
        image_path: Percorso foto.
        labels: Lista etichette.
        conf_threshold: Soglia confidenza specifica per questo task.
        nms_threshold: Soglia NMS specifica per questo task.
        debug_suffix: Stringa da aggiungere al nome del file di debug (es. "_cozze").
    Restituisce: (report_stringa, percorso_immagine_debug)
    """
    try:
        img = cv2.imread(image_path)
        if img is None: return "Errore lettura immagine", None
        orig_h, orig_w = img.shape[:2]
        img_debug = img.copy()
        
        img_resized = cv2.resize(img, (INPUT_SIZE, INPUT_SIZE))
        input_data = np.expand_dims((np.float32(cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)) / 255.0), axis=0)
        
        input_details = interpreter.get_input_details(); output_details = interpreter.get_output_details()
        interpreter.set_tensor(input_details[0]['index'], input_data); interpreter.invoke()
        predictions = interpreter.get_tensor(output_details[0]['index'])[0].transpose()
        
        boxes = []; confidences = []; class_ids = []; max_conf = 0.0
        scale_x = orig_w / INPUT_SIZE; scale_y = orig_h / INPUT_SIZE
        
        for pred in predictions:
            scores = pred[4:]; cid = np.argmax(scores); conf = scores[cid]
            if conf > max_conf: max_conf = conf
            if conf > conf_threshold:
                cx, cy, w, h = pred[0]*INPUT_SIZE, pred[1]*INPUT_SIZE, pred[2]*INPUT_SIZE, pred[3]*INPUT_SIZE
                boxes.append([int((cx-w/2)*scale_x), int((cy-h/2)*scale_y), int(w*scale_x), int(h*scale_y)])
                confidences.append(float(conf)); class_ids.append(cid)
                
        indices = custom_nms_numpy(boxes, confidences, nms_threshold)
        report_parts = []; counts = {}
        
        if len(indices) > 0:
            for idx in indices:
                box = boxes[idx]; conf = confidences[idx]; cid = class_ids[idx]
                lbl = labels[cid] if cid < len(labels) else f"ID_{cid}"
                counts[lbl] = counts.get(lbl, 0) + 1
                #cx, cy = box[0]+box[2]//2, box[1]+box[3]//2
                #report_parts.append(f"- {lbl.upper()} (Conf: {conf:.2f}) Pos: X={cx}, Y={cy}")

                # box = [x, y, w, h]
                x_tl, y_tl, w_box, h_box = box
                cx, cy = x_tl + w_box//2, y_tl + h_box//2
                # Formattazione aggiornata con W e H
                report_parts.append(f"- {lbl.upper()} (Conf: {conf:.2f}) Pos: X={cx}, Y={cy}, W={w_box}, H={h_box}")

                color = (0, 255, 0) if "cozze" in debug_suffix else (255, 0, 0)
                cv2.rectangle(img_debug, (box[0], box[1]), (box[0]+box[2], box[1]+box[3]), color, 2)
                cv2.putText(img_debug, f"{lbl} {conf:.2f}", (box[0], box[1]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)
            summary = ", ".join([f"{n} {l}" for l, n in counts.items()])
            report = f"TROVATO: Si ({summary}).\n" + "\n".join(report_parts)
        else:
            report = f"TROVATO: No. (Max Conf={max_conf:.2f})."
            
        debug_path = image_path.replace(".jpg", f"_debug_{debug_suffix}.jpg")
        cv2.imwrite(debug_path, img_debug)
        return report, debug_path
    except Exception as e: return f"Errore AI: {e}", None

# ======================================================
# 5. FUNZIONI DROPBOX (Upload Robusto)
# ======================================================
def get_access_token():
    global _cached_token, _token_expiry
    if _cached_token and time.time() < (_token_expiry - 60): return _cached_token
    wait_for_wifi() # Assicura WiFi prima di chiedere il token
    try:
        r = requests.post("https://api.dropboxapi.com/oauth2/token", data={
            "grant_type": "refresh_token", "refresh_token": REFRESH_TOKEN,
            "client_id": APP_KEY, "client_secret": APP_SECRET}, timeout=20)
        if r.status_code == 200:
            j = r.json()
            _cached_token = j["access_token"]
            _token_expiry = time.time() + int(j.get("expires_in", 14400))
            log("[DROPBOX] Token aggiornato")
            return _cached_token
        else: log(f"[DROPBOX] Errore token: {r.text}")
    except Exception as e: log(f"[DROPBOX] Eccezione token: {e}")
    return None

def upload_single_file(filepath, dest_path):
    """Tenta l'upload di un singolo file, gestendo la mancanza di WiFi."""
    if not os.path.exists(filepath): return True # Se il file non esiste, si considera il caricamento già avvenuto

    wait_for_wifi() # Blocca finché non c'è WiFi

    token = get_access_token()
    if not token: return False

    log(f"[UPLOAD] Caricamento: {os.path.basename(filepath)} -> {dest_path}")
    headers = {
        "Authorization": f"Bearer {token}",
        "Dropbox-API-Arg": f'{{"path": "{dest_path}", "mode": "add", "autorename": true}}',
        "Content-Type": "application/octet-stream"
    }
    try:
        with open(filepath, "rb") as f:
            r = requests.post("https://content.dropboxapi.com/2/files/upload", headers=headers, data=f, timeout=120)
            if r.status_code == 200:
                log("[UPLOAD] Successo.")
                return True
            else:
                log(f"[UPLOAD] Errore API: {r.status_code} - {r.text[:100]}")
    except Exception as e:
        log(f"[UPLOAD] Eccezione connessione: {e}")
    
    return False

def perform_mission_upload(files_to_upload, dest_folder):
    """Ciclo principale di upload robusto. Riprova finché tutti i file non sono caricati."""
    log(f"[UPLOAD] Avvio caricamento di {len(files_to_upload)} file nella cartella: {dest_folder}")
    
    pending_files = list(files_to_upload) # Copia della lista
    
    while len(pending_files) > 0:
        current_file = pending_files[0]
        filename = os.path.basename(current_file)
        dest_path = f"{dest_folder}/{filename}"
        
        if upload_single_file(current_file, dest_path):
            # Se successo, rimuovi dalla lista dei pendenti
            pending_files.pop(0)
        else:
            # Se fallisce, aspetta un po' e riprova (il loop ricomincerà con lo stesso file)
            log("[UPLOAD] Fallito. Riprovo tra 5 secondi...")
            time.sleep(5)
            
    log("[UPLOAD] Missione completata. Tutti i file caricati.")

# ======================================================
# 6. MAIN LOOP
# ======================================================
def main():
    global mission_started, last_action_time, current_mission_files
    log("=== UNITV2 AVVIATA (Modalità UART + AI + Upload Robusto) ===")
    flash(3, 0.05) # Feedback visivo di avvio
    open_uart()

    while True:
        # --- A. Lettura UART ---
        try:
            raw = uart.readline()
            if raw is None: raw = b""
        except Exception as e:
            log(f"[UART] Eccezione lettura: {e}")
            raw = b""
            reopen_uart()
            
        # --- B. Parsing Comandi ---
        parsed = parse_uart(raw)
        if parsed:
            command, depth_payload = parsed
            new_file = None

            if command == "photo":
                new_file = take_photo(depth_payload)
            elif command == "video":
                new_file = take_video(duration=10, depth_str=depth_payload) # Video di 10s

            if new_file:
                current_mission_files.append(new_file)
                mission_started = True
                last_action_time = time.time()
                log(f"[MISSION] File aggiunto. Totale: {len(current_mission_files)}. Timeout reset.")

        # --- C. Controllo Timeout Missione ---
        if mission_started and (time.time() - last_action_time) >= MISSION_TIMEOUT:
            log(f"[MISSION] Timeout ({MISSION_TIMEOUT}s) scaduto. Inizio fase di elaborazione.")
            mission_started = False # Resetta stato missione
            
            if not current_mission_files:
                 log("[MISSION] Nessun file da elaborare. Torno in attesa.")
                 continue

            # --- D. Fase Analisi AI ---
            if load_ai_models():
                files_to_upload = list(current_mission_files) # Inizia con foto/video originali
                report_cozze_data = []
                report_righello_data = []

                log("[AI] Inizio analisi immagini...")
                for fpath in current_mission_files:
                    if fpath.endswith(".jpg"): # Analizza solo le foto
                        fname = os.path.basename(fpath)
                        
                        # 1. Analisi Cozze
                        rep_c, debug_c = analyze_image(interp_cozze, fpath, labels_cozze, CONF_THRESHOLD_COZZE, NMS_THRESHOLD_COZZE, "cozze")
                        report_cozze_data.append(f"\n--- FILE: {fname} ---\n{rep_c}\n------------------\n")
                        if debug_c: files_to_upload.append(debug_c)
                        
                        # 2. Analisi Righello
                        rep_r, debug_r = analyze_image(interp_righello, fpath, labels_righello, CONF_THRESHOLD_RIGHELLO, NMS_THRESHOLD_RIGHELLO, "righello")
                        report_righello_data.append(f"\n--- FILE: {fname} ---\n{rep_r}\n------------------\n")
                        if debug_r: files_to_upload.append(debug_r)

                # --- E. Salvataggio Report e Preparazione Upload ---
                timestamp_mission = datetime.now().strftime("%Y%m%d_%H%M%S_Missione")
                dropbox_mission_folder = f"{DROPBOX_DEST_ROOT}/{timestamp_mission}"
                
                # Salva Report Cozze
                path_rc = os.path.join(SD_PATH, REPORT_FILE_COZZE)
                with open(path_rc, "w") as f: f.write("REPORT COZZE\n" + "".join(report_cozze_data))
                files_to_upload.append(path_rc)
                
                # Salva Report Righello
                path_rr = os.path.join(SD_PATH, REPORT_FILE_RIGHELLO)
                with open(path_rr, "w") as f: f.write("REPORT RIGHELLO\n" + "".join(report_righello_data))
                files_to_upload.append(path_rr)
                
                # Aggiungi il log file corrente
                files_to_upload.append(LOGFILE)

                # --- F. Esecuzione Upload Robusto ---
                perform_mission_upload(files_to_upload, dropbox_mission_folder)
                
                # Pulizia post-missione
                current_mission_files = []
                log("[MISSION] Ciclo completato. Torno in ascolto UART.")
                flash(5, 0.05) # Feedback visivo di fine operazione
            else:
                log("[AI] Impossibile procedere con l'analisi. Upload saltato.")
                current_mission_files = []

        time.sleep(0.01)

if __name__ == "__main__":
    # Attesa iniziale per assicurarsi che il sistema sia pronto
    time.sleep(10)
    try:
        main()
    except KeyboardInterrupt:
        log("Interruzione manuale.")
    except Exception as e:
        log(f"ERRORE CRITICO NON GESTITO: {e}")
    finally:
        if uart: uart.close()
        led(0)