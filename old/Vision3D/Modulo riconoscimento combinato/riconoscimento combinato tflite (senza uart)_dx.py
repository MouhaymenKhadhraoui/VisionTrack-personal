#!/usr/bin/env python3
import sys
import os

# --- IMPORT LIBRERIE LOCALI SU UNITV2 ---
sys.path.append('/home/notebook')
# ------------------------------------------

import cv2
import time
import requests
import numpy as np
from datetime import datetime

# Import TFLite Runtime
import tflite_runtime.interpreter as tflite

# ======================================================
#                 CONFIGURAZIONE PERCORSI BASE
# ======================================================
SD_PATH = "/media/sdcard/"
LOGFILE = os.path.join(SD_PATH, "log_unitv2_dx.txt")
INPUT_SIZE = 320  # Dimensione input comune per entrambi i modelli

# ======================================================
#           CONFIGURAZIONE TASK 1: COZZE E VONGOLE
# ======================================================
MODEL_PATH_COZZE = os.path.join(SD_PATH, "best_float32.tflite")
LABEL_PATH_COZZE = os.path.join(SD_PATH, "labels.txt")
CONF_THRESHOLD_COZZE = 0.45
NMS_THRESHOLD_COZZE = 0.4
REPORT_FILE_COZZE = "report_cozze_vongole.txt"

# ======================================================
#           CONFIGURAZIONE TASK 2: RIGHELLO
# ======================================================
MODEL_PATH_RIGHELLO = os.path.join(SD_PATH, "model.tflite")
LABEL_PATH_RIGHELLO = os.path.join(SD_PATH, "labels_righello.txt")
CONF_THRESHOLD_RIGHELLO = 0.60
NMS_THRESHOLD_RIGHELLO = 0.3
REPORT_FILE_RIGHELLO = "report_righello.txt"

# ======================================================
#                 CONFIGURAZIONE DROPBOX
# ======================================================
APP_KEY = "y9uejtkncx94wny"
APP_SECRET = "qmshm6n660nwzn2"
# REFRESH_TOKEN DI PROVA (Sostituisci col tuo se scaduto)
REFRESH_TOKEN = "Q4z-ElDG07oAAAAAAAAAATDvVYsbCF8EwM5ghTO5aiKu8dSFmgHGdJvNnvm9lOl_"
# Nuova cartella di destinazione combinata
DROPBOX_DEST_ROOT = "/UnitV2_uploads_dx"

# ------------------------------------------------------
# 1. FUNZIONI DI LOG E UTILITÀ (Comuni)
# ------------------------------------------------------
def log(msg): # Scrive un messaggio con timestamp su console e su file di log.
    timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    full_msg = f"{timestamp} {msg}"
    print(full_msg)
    try:
        with open(LOGFILE, "a") as f:
            f.write(full_msg + "\n")
    except: pass

def led(value): # Accende (0) o spegne (1) il LED della UnitV2.
    try:
        open('/sys/class/gpio/gpio0/direction', 'w').write('out')
        open('/sys/class/gpio/gpio0/value', 'w').write(str(value))
    except: pass

def flash(times=2, delay=0.1): # Fa lampeggiare il LED per indicare attività (es. foto scattata).
    for _ in range(times):
        led(0); time.sleep(delay); led(1); time.sleep(delay)

# ------------------------------------------------------
# 2. FUNZIONI DROPBOX (Comuni)
# ------------------------------------------------------
def get_access_token(): #Usa il refresh token per ottenere un access token temporaneo per Dropbox.
    url = "https://api.dropbox.com/oauth2/token"
    data = {"grant_type": "refresh_token", "refresh_token": REFRESH_TOKEN, "client_id": APP_KEY, "client_secret": APP_SECRET}
    try:
        r = requests.post(url, data=data, timeout=20)
        if r.status_code == 200: return r.json().get("access_token")
        else: log(f"[DROPBOX] Errore token: {r.text}")
    except Exception as e: log(f"[DROPBOX] Eccezione token: {e}")
    return None

def upload_file(filepath, dest_path, access_token): # Carica un file locale su Dropbox.
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Dropbox-API-Arg": '{"path": "' + dest_path + '","mode": "add","autorename": true,"mute": false}',
        "Content-Type": "application/octet-stream"
    }
    try:
        # Verifica che il file esista prima di tentare l'upload
        if not os.path.exists(filepath):
             log(f"[UPLOAD] Skip: File non trovato {filepath}")
             return False
             
        with open(filepath, "rb") as f: data = f.read()
        # Timeout aumentato per file più grandi
        r = requests.post("https://content.dropboxapi.com/2/files/upload", headers=headers, data=data, timeout=60)
        if r.status_code == 200:
            log(f"[UPLOAD] OK: {dest_path}")
            return True
        else:
            log(f"[UPLOAD] Err {r.status_code}: {r.text[:100]}")
    except Exception as e: log(f"[UPLOAD] Eccezione: {e}")
    return False

# ------------------------------------------------------
# 3. FUNZIONI FOTO (Comuni)
# ------------------------------------------------------
def take_photo(counter): #Scatta una foto dalla fotocamera e la salva sulla SD.
    try:
        cam = cv2.VideoCapture(0)
        cam.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cam.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

        # Warmup
        for _ in range(10): cam.read()

        ret, frame = cam.read()
        cam.release()

        if ret and frame is not None:
            # Nome generico per la foto originale
            filename = f"foto_originale_{counter:02d}.jpg"
            filepath = os.path.join(SD_PATH, filename)
            cv2.imwrite(filepath, frame)
            log(f"[CAMERA] Foto salvata: {filepath} ({frame.shape[1]}x{frame.shape[0]})")
            flash()
            return filepath
        else:
            log("[CAMERA] Errore: frame vuoto o non acquisito")
            return None
    except Exception as e:
        log(f"[CAMERA] Eccezione: {e}")
        return None

# ------------------------------------------------------
# 4. FUNZIONI AI (Comuni e Adattate)
# ------------------------------------------------------
def load_labels(path): # Carica i nomi delle classi dal file labels.txt.
    try:
        with open(path, 'r') as f:
            return [line.strip() for line in f.readlines() if line.strip()]
    except: return []

def custom_nms_numpy(boxes, confidences, nms_threshold): #Implementazione manuale di NMS usando solo NumPy (No cv2.dnn).
    if len(boxes) == 0: return []
    boxes_np = np.array(boxes)
    scores_np = np.array(confidences)
    x1 = boxes_np[:, 0]
    y1 = boxes_np[:, 1]
    x2 = boxes_np[:, 0] + boxes_np[:, 2]
    y2 = boxes_np[:, 1] + boxes_np[:, 3]
    areas = (x2 - x1 + 1) * (y2 - y1 + 1)
    idxs = np.argsort(scores_np)
    pick = []
    while len(idxs) > 0:
        last = len(idxs) - 1
        i = idxs[last]
        pick.append(i)
        xx1 = np.maximum(x1[i], x1[idxs[:last]])
        yy1 = np.maximum(y1[i], y1[idxs[:last]])
        xx2 = np.minimum(x2[i], x2[idxs[:last]])
        yy2 = np.minimum(y2[i], y2[idxs[:last]])
        w = np.maximum(0, xx2 - xx1 + 1)
        h = np.maximum(0, yy2 - yy1 + 1)
        intersection = w * h
        iou = intersection / (areas[i] + areas[idxs[:last]] - intersection)
        to_delete = np.where(iou > nms_threshold)[0]
        idxs = np.delete(idxs, np.concatenate(([last], to_delete)))
    return pick

def analyze_image_with_ai(interpreter, image_path, labels, conf_threshold, nms_threshold, debug_suffix):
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
        # A. Caricamento e preparazione immagine
        img = cv2.imread(image_path)
        if img is None: return "Errore lettura file immagine", None
        original_h, original_w = img.shape[:2]
        img_debug = img.copy()

        img_resized = cv2.resize(img, (INPUT_SIZE, INPUT_SIZE))
        img_rgb = cv2.cvtColor(img_resized, cv2.COLOR_BGR2RGB)
        input_data = (np.float32(img_rgb) / 255.0)
        input_data = np.expand_dims(input_data, axis=0)

        # B. Inferenza TFLite
        input_details = interpreter.get_input_details()
        output_details = interpreter.get_output_details()
        interpreter.set_tensor(input_details[0]['index'], input_data)
        interpreter.invoke()

        # C. Lettura Output
        output_data = interpreter.get_tensor(output_details[0]['index'])
        predictions = output_data[0].transpose()

        # D. Raccolta Candidati
        boxes = []
        confidences = []
        class_ids = []
        scale_x = original_w / INPUT_SIZE
        scale_y = original_h / INPUT_SIZE
        best_confidence_overall = 0.0

        for pred in predictions:
            class_scores = pred[4:]
            class_id = np.argmax(class_scores)
            confidence = class_scores[class_id]

            if confidence > best_confidence_overall:
                best_confidence_overall = confidence

            if confidence > conf_threshold:
                cx_norm, cy_norm, w_norm, h_norm = pred[0], pred[1], pred[2], pred[3]
                cx_model = cx_norm * INPUT_SIZE
                cy_model = cy_norm * INPUT_SIZE
                w_model = w_norm * INPUT_SIZE
                h_model = h_norm * INPUT_SIZE
                real_cx = int(cx_model * scale_x)
                real_cy = int(cy_model * scale_y)
                real_w = int(w_model * scale_x)
                real_h = int(h_model * scale_y)
                x_tl = int(real_cx - real_w / 2)
                y_tl = int(real_cy - real_h / 2)
                boxes.append([x_tl, y_tl, real_w, real_h])
                confidences.append(float(confidence))
                class_ids.append(class_id)

        # E. Applicazione NMS Custom
        indices = custom_nms_numpy(boxes, confidences, nms_threshold)

        # F. Generazione Report e Debug
        report_parts = []
        counts = {}
        if len(indices) > 0:
            for idx in indices:
                box = boxes[idx]
                confidence = confidences[idx]
                class_id = class_ids[idx]
                label = labels[class_id] if class_id < len(labels) else f"ID_{class_id}"
                counts[label] = counts.get(label, 0) + 1
                center_x = box[0] + box[2] // 2
                center_y = box[1] + box[3] // 2
                report_parts.append(f"- {label.upper()} (Conf: {confidence:.2f}) Pos: X={center_x}, Y={center_y}")
                
                # Disegno diverso in base al task per chiarezza
                color = (0, 255, 0) if "cozze" in debug_suffix else (255, 0, 0) # Verde per cozze, Blu per righello
                cv2.rectangle(img_debug, (box[0], box[1]), (box[0]+box[2], box[1]+box[3]), color, 2)
                text = f"{label} {confidence:.2f}"
                cv2.putText(img_debug, text, (box[0], box[1]-10), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2)

            summary = ", ".join([f"{n} {l}" for l, n in counts.items()])
            final_report = f"TROVATO: Si ({summary}). Dettagli:\n" + "\n".join(report_parts)
        else:
             # Messaggio generico che va bene per entrambi i casi
            final_report = f"TROVATO: No. Nessun oggetto target rilevato (Max Conf={best_confidence_overall:.2f})."

        # G. Salva Immagine di Debug con suffisso specifico
        debug_path = image_path.replace(".jpg", f"_debug_{debug_suffix}.jpg")
        cv2.imwrite(debug_path, img_debug)
        return final_report, debug_path

    except Exception as e:
        import traceback
        traceback.print_exc()
        return f"Errore AI: {str(e)}", None

# ------------------------------------------------------
# 5. MAIN LOOP COMBINATO
# ------------------------------------------------------
def main():
    log("=== AVVIO SISTEMA COMBINATO (COZZE + RIGHELLO) ===")

    # --- A. Inizializzazione Modelli ---
    log("Caricamento Modello 1: Cozze/Vongole...")
    try:
        interp_cozze = tflite.Interpreter(model_path=MODEL_PATH_COZZE)
        interp_cozze.allocate_tensors()
        labels_cozze = load_labels(LABEL_PATH_COZZE)
        log(f"Modello Cozze OK. Classi: {labels_cozze}")
    except Exception as e: log(f"ERR Modello Cozze: {e}"); return

    log("Caricamento Modello 2: Righello...")
    try:
        interp_righello = tflite.Interpreter(model_path=MODEL_PATH_RIGHELLO)
        interp_righello.allocate_tensors()
        labels_righello = load_labels(LABEL_PATH_RIGHELLO)
        log(f"Modello Righello OK. Classi: {labels_righello}")
    except Exception as e: log(f"ERR Modello Righello: {e}"); return


    # --- B. Ciclo di Scatto Foto (Unico) ---
    log("--- FASE 1: ACQUISIZIONE FOTO ---")
    photos_list = []
    for i in range(1, 21):
        path = take_photo(i)
        if path: photos_list.append(path)
        time.sleep(2)
    
    if not photos_list: log("Nessuna foto scattata. Termino."); return

    # Lista globale dei file da caricare (inizia con le foto originali)
    files_to_upload = list(photos_list) 

    # --- C. Analisi Task 1: Cozze e Vongole ---
    log("--- FASE 2: ANALISI COZZE E VONGOLE ---")
    report_cozze_full = []
    for photo_path in photos_list:
        filename = os.path.basename(photo_path)
        log(f"[Cozze] Analisi: {filename}...")
        # Chiama la funzione AI con i parametri specifici per le COZZE
        report_str, debug_path = analyze_image_with_ai(
            interp_cozze, photo_path, labels_cozze, 
            CONF_THRESHOLD_COZZE, NMS_THRESHOLD_COZZE, "cozze"
        )
        report_cozze_full.append(f"\n--- FOTO: {filename} ---\n{report_str}\n----------------------\n")
        log(f"[Cozze] Risultato: {report_str.splitlines()[0]}")
        if debug_path: files_to_upload.append(debug_path)

    # --- D. Analisi Task 2: Righello ---
    log("--- FASE 3: ANALISI RIGHELLO ---")
    report_righello_full = []
    for photo_path in photos_list:
        filename = os.path.basename(photo_path)
        log(f"[Righello] Analisi: {filename}...")
        # Chiama la funzione AI con i parametri specifici per il RIGHELLO
        report_str, debug_path = analyze_image_with_ai(
            interp_righello, photo_path, labels_righello, 
            CONF_THRESHOLD_RIGHELLO, NMS_THRESHOLD_RIGHELLO, "righello"
        )
        report_righello_full.append(f"\n--- FOTO: {filename} ---\n{report_str}\n----------------------\n")
        log(f"[Righello] Risultato: {report_str.splitlines()[0]}")
        if debug_path: files_to_upload.append(debug_path)


    # --- E. Salvataggio Report su SD ---
    log("--- FASE 4: SALVATAGGIO REPORT ---")
    # Report Cozze
    path_rep_cozze = os.path.join(SD_PATH, REPORT_FILE_COZZE)
    with open(path_rep_cozze, "w") as f: f.write("REPORT ANALISI COZZE/VONGOLE\n" + "".join(report_cozze_full))
    files_to_upload.append(path_rep_cozze)
    
    # Report Righello
    path_rep_righello = os.path.join(SD_PATH, REPORT_FILE_RIGHELLO)
    with open(path_rep_righello, "w") as f: f.write("REPORT ANALISI RIGHELLO\n" + "".join(report_righello_full))
    files_to_upload.append(path_rep_righello)

    # Aggiungiamo anche il log file all'upload
    files_to_upload.append(LOGFILE)


    # --- F. Upload su Dropbox ---
    log("--- FASE 5: UPLOAD CLOUD ---")
    token = get_access_token()
    if token:
        # Crea cartella remota unica con timestamp
        timestamp_folder = datetime.now().strftime("%Y%m%d_%H%M%S_Analisi_Combinata")
        dest_folder_final = f"{DROPBOX_DEST_ROOT}/{timestamp_folder}"
        log(f"Destinazione Dropbox: {dest_folder_final}")

        uploaded_count = 0
        for local_path in files_to_upload:
            # Attesa breve per assicurarsi che il file sia stato scritto completamente su SD
            time.sleep(0.5) 
            filename = os.path.basename(local_path)
            dest_path = f"{dest_folder_final}/{filename}"
            if upload_file(local_path, dest_path, token):
                uploaded_count += 1
        
        log(f"=== MISSIONE COMPLETATA: Caricati {uploaded_count}/{len(files_to_upload)} file. ===")
    else:
        log("UPLOAD FALLITO: Impossibile ottenere token Dropbox.")

if __name__ == "__main__":
    time.sleep(10) # Attesa avvio sistema
    main()