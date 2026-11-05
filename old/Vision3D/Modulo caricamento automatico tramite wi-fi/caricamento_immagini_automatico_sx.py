#!/usr/bin/env python3
import cv2
import time
import os
import requests
import subprocess
import serial
from datetime import datetime

# --- CONFIGURAZIONI ---
APP_KEY = "y9uejtkncx94wny"
APP_SECRET = "qmshm6n660nwzn2"
REFRESH_TOKEN = "Q4z-ElDG07oAAAAAAAAAATDvVYsbCF8EwM5ghTO5aiKu8dSFmgHGdJvNnvm9lOl_"

DROPBOX_DEST_FOLDER = "/UnitV2_uploads"
LOGFILE = "/media/sdcard/log_unitv2.txt"
PENDING_FILE = "/media/sdcard/pending_uploads.txt"
RAW_UART_LOG = "/media/sdcard/uart_raw_log.txt"

UART_PORT = "/dev/ttyS1"
UART_BAUD = 57600

MISSION_TIMEOUT = 30
RETRY_DELAY = 10
MAX_RETRIES = 5

counter_photo = 0
counter_video = 0
mission_started = False
last_action_time = 0

def open_uart():
    global uart
    try:
        uart = serial.Serial(UART_PORT, UART_BAUD, timeout=0.5)
        uart.flushInput()
        log("[UART] Porta aperta")
    except Exception as e:
        log(f"[UART] Errore apertura porta: {e}")
        time.sleep(1)

def reopen_uart():
    global uart
    log("[UART] Riavvio UART…")

    try:
        uart.close()
    except:
        pass

    time.sleep(0.25)

    open_uart()

# --- LOG ---
def log(msg):
    timestamp = datetime.now().strftime("[%Y-%m-%d %H:%M:%S]")
    full = f"{timestamp} {msg}"
    try:
        print(full)
    except:
        pass
    try:
        with open(LOGFILE, "a") as f:
            f.write(full + "\n")
    except:
        pass

def raw_log(data):
    """Registra TUTTI i raw bytes UART letti (debug iniziale hardware)."""
    try:
        with open(RAW_UART_LOG, "a") as f:
            f.write(f"{time.time():.6f} {data!r}\n")
            f.flush()
            os.fsync(f.fileno())
    except:
        pass


# --- FLASH LED ---
def led(value):
    try:
        open('/sys/class/gpio/gpio0/direction','w').write('out')
        open('/sys/class/gpio/gpio0/value','w').write(str(value))
    except:
        pass

def flash(times=2, delay=0.1):
    for _ in range(times):
        led(0); time.sleep(delay)
        led(1); time.sleep(delay)

# --- WIFI ---
def is_wifi_connected():
    try:
        return len(subprocess.check_output("iwgetid -r", shell=True).decode().strip()) > 0
    except:
        return False

# --- DROPBOX TOKEN ---
_cached_token = None
_token_expiry = 0

def get_access_token():
    global _cached_token, _token_expiry

    if _cached_token and time.time() < (_token_expiry - 60):
        return _cached_token

    url = "https://api.dropboxapi.com/oauth2/token"
    data = {
        "grant_type": "refresh_token",
        "refresh_token": REFRESH_TOKEN,
        "client_id": APP_KEY,
        "client_secret": APP_SECRET,
    }

    try:
        r = requests.post(url, data=data, timeout=10)
        if r.status_code == 200:
            j = r.json()
            _cached_token = j["access_token"]
            _token_expiry = time.time() + int(j.get("expires_in", 14400))
            log("[DROPBOX] Token aggiornato")
            return _cached_token
        else:
            log(f"[DROPBOX] Errore token: {r.text}")
    except Exception as e:
        log(f"[DROPBOX] Refresh exception: {e}")
    return None

def dropbox_upload(filepath, dest_path, token):
    url = "https://content.dropboxapi.com/2/files/upload"
    headers = {
        "Authorization": f"Bearer {token}",
        "Dropbox-API-Arg": f'{{"path": "{dest_path}", "mode": "add", "autorename": true}}',
        "Content-Type": "application/octet-stream"
    }
    try:
        with open(filepath, "rb") as f:
            return requests.post(url, headers=headers, data=f, timeout=120)
    except:
        return None

def upload_file(filepath):
    filename = os.path.basename(filepath)
    dest = f"{DROPBOX_DEST_FOLDER}/{filename}"
    tries = 0

    while tries < MAX_RETRIES:
        if not is_wifi_connected():
            log("[UPLOAD] WiFi assente, retry…")
            time.sleep(5)
            continue

        token = get_access_token()
        if not token:
            tries += 1
            time.sleep(RETRY_DELAY)
            continue

        try:
            log(f"[UPLOAD] Tentativo {tries+1}: {filename}")
            r = dropbox_upload(filepath, dest, token)
            if r and r.status_code == 200:
                log("[UPLOAD] Successo")
                return True
        except Exception as e:
            log(f"[UPLOAD] Errore: {e}")

        tries += 1
        time.sleep(RETRY_DELAY)

    log(f"[UPLOAD] Fallito: {filename}")
    return False

# --- PENDING ---
def add_pending(fp):
    try:
        with open(PENDING_FILE, "a") as f:
            f.write(fp + "\n")
    except:
        pass

def load_pending():
    if not os.path.exists(PENDING_FILE):
        return []
    with open(PENDING_FILE) as f:
        return [x.strip() for x in f.readlines() if x.strip()]

def save_pending(lst):
    with open(PENDING_FILE, "w") as f:
        for p in lst:
            f.write(p + "\n")

# --- CAMERA ---
def take_photo():
    global counter_photo
    counter_photo += 1

    cam = cv2.VideoCapture(0)
    cam.set(cv2.CAP_PROP_FPS, 30)
    ret, frame = cam.read()
    cam.release()

    if not ret:
        log("[PHOTO] Errore cattura")
        return None
    
    depth_clean = depth.replace("","_").replace("/","_")

    fp = f"/media/sdcard/photo_sx_{counter_photo}_d{depth_clean}.png"
    cv2.imwrite(fp, frame)
    flash()
    log(f"[PHOTO] Salvata {fp} (profondità = {depth})")
    return fp


def take_video(duration=5):
    global counter_video
    counter_video += 1

    flash()

    camera = cv2.VideoCapture(0)
    frame_width = int(camera.get(3))
    frame_height = int(camera.get(4))

    filepath = f"/media/sdcard/video_test_sx_{counter_video}.avi"
    out = cv2.VideoWriter(
        filepath,
        cv2.VideoWriter_fourcc('M','J','P','G'),
        20,
        (frame_width, frame_height)
    )

    start = time.time()
    while time.time() - start < duration:
        ret, frame = camera.read()
        if not ret:
            break
        out.write(frame)

    camera.release()
    out.release()

    log(f"[VIDEO] Salvato {filepath}")
    return filepath

def parse_uart(raw):
    """
    Cerca 0xA5 ovunque nella linea e interpreta:
    A5 'P' + payload → foto + profondità
    A5 'V' + payload → video + profondità
    Payload = stringa UTF-8 dopo il comando
    """
    if not raw:
        return None

    raw_log(raw)

    # Converti in bytes se necessario
    if isinstance(raw, str):
        raw = raw.encode(errors="ignore")

    pos = raw.find(b'\xA5')
    if pos < 0:
        log(f"[UART] Nessuna header 0xA5 trovata: {raw!r}")
        return None

    pkt = raw[pos:]  # da 0xA5 in poi

    # Serve minimo: A5 + comando
    if len(pkt) < 2:
        log(f"[UART] Pacchetto incompleto dopo A5: {pkt!r}")
        return None

    cmd = chr(pkt[1])   # 'P' o 'V'

    # Estraggo payload come bytes
    payload_bytes = pkt[2:]

    # Pulizia payload (rimuove \x00, spazi, \n, ecc)
    try:
        payload = payload_bytes.decode("utf-8", errors="ignore").strip()
    except:
        payload = ""

    log(f"[UART] CMD={cmd} | PAYLOAD='{payload}'")

    # Ritorno comando + profondità
    if cmd == "P":
        return ("photo", payload if payload else None)

    if cmd == "V":
        return ("video", payload if payload else None)

    log(f"[UART] Comando sconosciuto {cmd!r}")
    return None


# --- MAIN LOOP ---
log("=== AUTORUN UNITV2 (senza profondimetro) ===")

open_uart()

while True:
    try:
        raw = uart.readline()
        if raw is None:
            raw = b""

    except Exception as e:
        log(f"[UART] Eccezione lettura: {e}")
        raw = b""
        reopen_uart()
        continue

    parsed = parse_uart(raw)

    if parsed:
        command, depth = parsed

        if command == "photo":
            fp = take_photo()
            if fp:
                add_pending(fp)
            mission_started = True
            last_action_time = time.time()

        if command == "video":
            fp = take_video()
            if fp:
                add_pending(fp)
            mission_started = True
            last_action_time = time.time()

    # Timeout missione
    if mission_started and (time.time() - last_action_time) >= MISSION_TIMEOUT:
        log("[MISSION] Timeout → avvio upload")

        pend = load_pending()
        still = []

        for p in pend:
            if upload_file(p):
                log(f"[MISSION] Caricato: {p}")
            else:
                still.append(p)

        save_pending(still)
        mission_started = False
