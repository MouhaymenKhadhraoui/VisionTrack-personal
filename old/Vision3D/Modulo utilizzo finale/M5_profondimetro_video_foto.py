#FOTO:
#Avvicina il magnete.
#Vedi il LED accendersi fisso.
#Togli il magnete subito (entro 2 secondi).
#Il LED farà un doppio lampeggio rapido di conferma. FOTO SCATTATA.

#VIDEO:
#Avvicina il magnete.
#Vedi il LED fisso... Aspetta.
#Il LED inizia a sfarfallare/lampeggiare.
#Togli il magnete.
#Il LED si spegne. VIDEO AVVIATO/FERMATO.


from m5stack import *
from m5ui import *
from uiflow import *
import i2c_bus
import time
import unit


def map_value(x, in_min, in_max, out_min, out_max):
    return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min

# --- SETUP HARDWARE ---
lcd.setRotation(3)
setScreenColor(0x000000)

# --- UI ---
lbl_status = M5TextBox(10, 30, "INIT...", lcd.FONT_DejaVu24, 0xFFFFFF, rotate=0)
lbl_debug = M5TextBox(10, 60, "", lcd.FONT_Default, 0xAAAAAA, rotate=0)

# --- VARIABILI ---
FLUID_DENSITY = 1029.0
GRAVITY = 9.80665
surface_pressure_pa = 101325.0
action_count = 0
THRESHOLD_VIDEO = 2500 
BLINK_SPEED = 100 

# --- UART ---
uart1 = machine.UART(1, tx=32, rx=33)
uart1.init(57600, bits=8, parity=None, stop=1)

# --- SENSORE ---
i2c0 = i2c_bus.easyI2C((0, 26), 0x76, freq=400000)
C = [0] * 7

# =================================================================
# FUNZIONI SENSORE
# =================================================================
def init_sensor():
    global C
    try:
        if i2c0.available(): # Controlla se il sensore risponde 
            i2c0.write_u8(0x1E, 0x1E); wait_ms(50) # reset
            for i in range(1, 7): C[i] = i2c0.read_u16(0xA0+(i*2), byteorder="big") # legge i coefficienti di calibrazione
            return True
    except: pass
    return False

def read_sensor_data():
    try:
        i2c0.write_u8(0x48, 0x48); wait_ms(20) # inizia la conversione di pressione
        raw = i2c0.read_mem_data(0x00, 3, i2c_bus.UINT8BE)
        D1 = raw[0]<<16 | raw[1]<<8 | raw[2]
        i2c0.write_u8(0x58, 0x58); wait_ms(20) # inizia la conversione di temperatura
        raw = i2c0.read_mem_data(0x00, 3, i2c_bus.UINT8BE)
        D2 = raw[0]<<16 | raw[1]<<8 | raw[2]

        dT = D2 - C[5]*256
        TEMP = 2000 + dT*C[6]/8388608
        OFF = C[2]*65536 + (C[4]*dT)/128
        SENS = C[1]*32768 + (C[3]*dT)/256

        Ti, OFFi, SENSi = 0, 0, 0
        if (TEMP/100) < 20:
            Ti = (3*dT*dT)/8589934592
            OFFi = (3*(TEMP-2000)*(TEMP-2000))/2
            SENSi = (5*(TEMP-2000)*(TEMP-2000))/8
            if (TEMP/100) < -15:
                OFFi += 7*(TEMP+1500)*(TEMP+1500)
                SENSi += 4*(TEMP+1500)*(TEMP+1500)
        else:
            Ti = 2*(dT*dT)/137438953472
            OFFi = (1*(TEMP-2000)*(TEMP-2000))/16

        OFF2 = OFF-OFFi
        SENS2 = SENS-SENSi
        P_raw = (D1*SENS2/2097152-OFF2)/8192
        return P_raw * 10.0, TEMP/100.0
    except: return None, None

def send_command(mode_char):
    global action_count
    M5Led.off(); wait_ms(50); M5Led.on(); wait_ms(50); M5Led.off()
    
    current_Pa, _ = read_sensor_data() # Legge pressione attuale
    if current_Pa is not None:
        depth_m = (current_Pa - surface_pressure_pa)/(FLUID_DENSITY*GRAVITY) # Calcola profondità
        if depth_m < 0: depth_m = 0.0 # Evita valori negativi
        depth_str = "%.4f" % depth_m
        
        header = b'\xA5' # Header fisso per invio pacchetto UART alle UnitV2
        cmd = mode_char.encode() # 'P' per foto, 'V' per video
        payload = depth_str.encode() # Profondità in metri come stringa
        uart1.write(header + cmd + payload + b'\n')
        
        action_count += 1
        lbl_status.setText("SENT " + mode_char)
    else:
        lbl_status.setText("Read Error")

# --- INIZIALIZZAZIONE SENSORE ---
if init_sensor():
    lbl_status.setText("Calibrating...")
    psum = 0
    for _ in range(10):
        p, _ = read_sensor_data()
        if p: psum += p
        wait_ms(50)
    if psum > 0:
        surface_pressure_pa = psum / 10
        lbl_status.setText("READY")
    else: lbl_status.setText("Sens Err")
else: 
    lbl_status.setText("No Sensor")

# --- SETUP PIN BOTTONE MAGNETICO ---
pin_btn = machine.Pin(25, machine.Pin.IN, machine.Pin.PULL_UP)

M5Led.off()

# --- LOOP ---
while True:
    is_pressed = (pin_btn.value() == 0) # Logica inversa (GND)

    if is_pressed:
        start_time = time.ticks_ms()
        lbl_status.setText("HOLD...")
        mode_selected = 'P'
        
        while pin_btn.value() == 0: # Finché premuto
            elapsed = time.ticks_diff(time.ticks_ms(), start_time)
            
            if elapsed < THRESHOLD_VIDEO: #il magnete deve rimanere vicino per più di 2,5s per VIDEO, altrimenti FOTO
                M5Led.on()
                mode_selected = 'P'
            else:
                cycle = (elapsed // BLINK_SPEED) % 2
                if cycle == 0: M5Led.on()
                else: M5Led.off()
                mode_selected = 'V'
                lbl_status.setText("VIDEO MODE")
            wait_ms(10)
            
        M5Led.off()
        total_time = time.ticks_diff(time.ticks_ms(), start_time)
        
        if total_time > 100:
            send_command(mode_selected)
            wait_ms(500)
            lbl_status.setText("READY")
        else:
            lbl_status.setText("READY")

    wait_ms(20)