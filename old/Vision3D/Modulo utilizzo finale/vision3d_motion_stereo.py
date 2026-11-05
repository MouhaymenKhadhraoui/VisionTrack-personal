import cv2
import numpy as np
import os
import glob
import re

# ==========================================
# --- 1. CONFIGURAZIONE FISICA ---
# ==========================================
N_WATER = 1.33
# Fattore Correttivo Z ottenuto da calcoli empirici
SCALE_FACTOR = 1.8 

# Correzione della focale in pixel
fx = 353.82 * N_WATER * SCALE_FACTOR
baseline = 8.0 # cm

MAX_STEP_CM = 50.0 # Soglia massima di step accettabile in cm
BASE_PATH_SX = r"C:\Users\lachiara\Dropbox\Applicazioni\Vision3D_UnitV2\UnitV2_uploads_sx"
BASE_PATH_DX = r"C:\Users\lachiara\Dropbox\Applicazioni\Vision3D_UnitV2\UnitV2_uploads_dx"
DEBUG_ROOT_PATH = ""

# ==========================================
# --- 2. FUNZIONI HYBRID ---
# ==========================================

def align_stereo_images(imgL, imgR): # Correzione allineamento in Y
    """ Allinea verticalmente le immagini (corregge lo svirgolamento) """
    sift = cv2.SIFT_create(nfeatures=2000)
    kp1, des1 = sift.detectAndCompute(imgL, None)
    kp2, des2 = sift.detectAndCompute(imgR, None)

    if des1 is None or des2 is None: return imgR, 0, False

    bf = cv2.BFMatcher(cv2.NORM_L2, crossCheck=True)
    matches = bf.match(des1, des2)
    matches = sorted(matches, key=lambda x:x.distance)[:50]
    
    if len(matches) < 10: return imgR, 0, False

    ptsL = np.float32([kp1[m.queryIdx].pt for m in matches])
    ptsR = np.float32([kp2[m.trainIdx].pt for m in matches])

    diff_y = ptsL[:, 1] - ptsR[:, 1]
    avg_shift_y = np.median(diff_y)

    M = np.float32([[1, 0, 0], [0, 1, avg_shift_y]])
    rows, cols = imgR.shape
    imgR_aligned = cv2.warpAffine(imgR, M, (cols, rows), borderValue=0)

    return imgR_aligned, avg_shift_y, True

def preprocess_simple(img): # Semplice equalizzazione CLAHE in pre-processing
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
    return clahe.apply(img)

def compute_z_level(imgL, imgR_aligned, step_id): # Calcolo Z Stereo tra immagini dx e sx allo stesso istante
    """ 
    Calcola SOLO la Z media della scena usando la Stereo.
    Ritorna: Z_media (cm), e i Keypoint validi per il tracking
    """
    sift = cv2.SIFT_create(nfeatures=5000, contrastThreshold=0.01, edgeThreshold=20)
    kp1, des1 = sift.detectAndCompute(imgL, None)
    kp2, des2 = sift.detectAndCompute(imgR_aligned, None)

    if des1 is None or des2 is None: return 0.0, None, None

    bf = cv2.BFMatcher(cv2.NORM_L2, crossCheck=False)
    matches = bf.knnMatch(des1, des2, k=2)

    good = []
    for m, n in matches:
        if m.distance < 0.85 * n.distance:
            pt1 = kp1[m.queryIdx].pt
            pt2 = kp2[m.trainIdx].pt
            if abs(pt1[1] - pt2[1]) < 3.0: # Tolleranza Y stretta
                good.append(m)

    if len(good) < 5: return 0.0, None, None

    # Debug Immagine Stereo
    if DEBUG_ROOT_PATH:
        img_match = cv2.drawMatches(imgL, kp1, imgR_aligned, kp2, good[:50], None, flags=2, matchColor=(0,255,0))
        cv2.imwrite(os.path.join(DEBUG_ROOT_PATH, f"{step_id}_STEREO.jpg"), img_match)

    ptsL = np.float32([kp1[m.queryIdx].pt for m in good])
    ptsR = np.float32([kp2[m.trainIdx].pt for m in good])

    disparity = ptsL[:, 0] - ptsR[:, 0]
    valid_mask = disparity > 1.0 
    
    if np.sum(valid_mask) < 5: return 0.0, None, None

    # Calcolo Z
    Z_vals = (fx * baseline) / disparity[valid_mask]
    
    # Filtro Z 
    valid_z = Z_vals[(Z_vals > 10) & (Z_vals < 200)]
    if len(valid_z) < 3: return 0.0, None, None
    
    z_median = np.median(valid_z)
    
    # Ritorniamo anche i keypoint e descrittori L per il prossimo step (Motion)
    return z_median, kp1, des1

def calculate_motion_2d_hybrid(img_L_t1, kp1, des1, img_L_t2, z_cm, step_id): # Calcolo Motion 2D con Z nota
    """
    Calcola lo spostamento in pixel (Optical Flow) e lo converte in cm usando la Z.
    """
    img_L_t2 = preprocess_simple(img_L_t2)
    sift = cv2.SIFT_create(nfeatures=5000)
    kp2, des2 = sift.detectAndCompute(img_L_t2, None)

    if des1 is None or des2 is None: return 0.0

    # Cross Check Match
    bf = cv2.BFMatcher(cv2.NORM_L2, crossCheck=True)
    
    matches = bf.match(des1, des2) 
    matches = sorted(matches, key=lambda x:x.distance)

    # Prendiamo i top 50% per evitare outlier
    matches = matches[:int(len(matches)*0.5)]
    if len(matches) < 5: return 0.0

    pts_t1 = np.float32([kp1[m.queryIdx].pt for m in matches])
    pts_t2 = np.float32([kp2[m.trainIdx].pt for m in matches])

    # Calcoliamo lo spostamento medio in pixel sull'asse X
    shifts_x = pts_t2[:, 0] - pts_t1[:, 0]
    
    # Usiamo la mediana per ignorare outlier
    avg_pixel_shift_x = np.median(shifts_x)

    # Debug Immagine Motion
    if DEBUG_ROOT_PATH:
        vis = cv2.drawMatches(img_L_t1, kp1, img_L_t2, kp2, matches[:50], None, flags=2, matchColor=(0,255,255))
        cv2.imwrite(os.path.join(DEBUG_ROOT_PATH, f"{step_id}_MOTION_FLOW.jpg"), vis)

    # --- FORMULA IBRIDA ---
    step_cm = -avg_pixel_shift_x * (z_cm / fx)
    
    return step_cm

def get_files(path):
    files = sorted(glob.glob(os.path.join(path, "*.jpg")))
    clean = []
    for f in files:
        if "_debug_" not in f:
            match = re.search(r'_(\d{3})_', os.path.basename(f))
            if match: clean.append((int(match.group(1)), f))
    return sorted(clean, key=lambda x:x[0])

def main():
    global DEBUG_ROOT_PATH
    print("--- VISION3D HYBRID ---\n")
    folder_sx = input("Cartella SX: ").strip()
    folder_dx = input("Cartella DX: ").strip()
    
    p_sx = os.path.join(BASE_PATH_SX, folder_sx)
    p_dx = os.path.join(BASE_PATH_DX, folder_dx)
    
    if not os.path.exists(p_sx):
        print("❌ Errore percorso.")
        return

    DEBUG_ROOT_PATH = os.path.join(p_sx, "DEBUG_HYBRID")
    if not os.path.exists(DEBUG_ROOT_PATH): os.makedirs(DEBUG_ROOT_PATH)

    files_sx = get_files(p_sx)
    dict_dx = {i: f for i, f in get_files(p_dx)}
    
    pairs = []
    for i, f in files_sx:
        if i in dict_dx: pairs.append({'id': i, 'L': f, 'R': dict_dx[i]})

    cum_x = 0
    print("\n🚀 Inizio Elaborazione Ibrida...")

    for i in range(len(pairs)-1):
        curr, next_p = pairs[i], pairs[i+1]
        step_id = f"{curr['id']}_to_{next_p['id']}"

        rawL = cv2.imread(curr['L'], 0)
        rawR = cv2.imread(curr['R'], 0)
        nextL = cv2.imread(next_p['L'], 0)
        
        if rawL is None or rawR is None: continue

        # 1. AUTO-ALIGN VERTICALE
        alignedR, shift_y, ok = align_stereo_images(rawL, rawR)
        
        status = "FAIL"
        step = 0.0
        z_val = 0.0

        if ok:
            # 2. Calcolo Z (Stereo)
            z_val, kp1, des1 = compute_z_level(rawL, alignedR, step_id)
            
            if z_val > 0:
                # 3. Calcolo Motion (2D Hybrid)
                # Passiamo rawL (T1) per permettere il disegno corretto del debug
                step = calculate_motion_2d_hybrid(rawL, kp1, des1, nextL, z_val, step_id)
                
                if abs(step) < MAX_STEP_CM:
                    status = "OK"
                else:
                    status = f"JUMP {step:.1f}"
                    step = 0.0 
            else:
                status = "NO Z"
        else:
            status = "NO ALIGN"

        cum_x += step
        print(f" {step_id}: AlignY: {shift_y:+.1f}px | Z: {z_val:.1f} cm | Step: {step:+.2f} cm | Tot: {cum_x:.2f}")

if __name__ == "__main__":
    main()