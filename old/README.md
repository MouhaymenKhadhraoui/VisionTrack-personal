# Vision 3D

<div style="display: flex; flex-wrap: wrap; gap: 10px;">

![version](https://img.shields.io/badge/version-1.0-blue.svg)

![IDE](https://img.shields.io/badge/-IDE-blue?style=flat)
![language](https://img.shields.io/badge/-language-blue?style=flat)

<p align="center">
    <a href="https://www.labmacs.university/">
<img src="media/LabMACS.png" width=20% height=20%> </a>
</p>

---

| Version | Date       | Description              |
| ------- | ---------- | ------------------------ |
| v1.0    | 2025-10-27 | First guidelines version |

---

## 📑 Indice

1. [Descrizione del Progetto](#project-overview)
2. [Struttura delle cartelle](#folder-structure)
3. [Requisiti](#requirements)
   1. [Hardware](#hardware)
   2. [Software](#software)
4. [Configurazioni Pre-Run](#pre-run-configuration)
   1. [Environment Setup](#setup)
5. [Esempi di esecuzione](#usage)
   1. [Run the software](#run)
   2. [Execution Examples](#execution-examples)
6. [Legal](#legal)
   1. [Credits](#credits)
   2. [License](#license)

---

## 🧩 Descrizione del Progetto <a name="project-overview"></a>

Vision3D è un sistema di analisi subacquea progettato per acquisire, riconoscere e misurare elementi presenti nell’ambiente marino tramite immagini e video. Il progetto integra l’acquisizione di foto e video tramite pulsante magnetico e il caricamento wireless su un server remoto una volta terminata la missione subacquea. Vision3D include algoritmi dedicati al riconoscimento di cozze e vongole, alla rilevazione di un riferimento metrico visivo e al calcolo dello spostamento del sistema rispetto a tale riferimento. L’obiettivo è fornire una piattaforma compatta, autonoma e affidabile per attività di monitoraggio e ricerca in contesti subacquei.

---

## 📁 Struttura delle cartelle <a name="folder-structure"></a>

Il progetto è organizzato secondo le seguenti cartelle:

```text
├── src/                                                    # Contiene il codice relativo al progetto
  ├── Modulo caricamento automatico tramite wi-fi/          # Contiene gli script riguardanti il WP3
    ├── caricamento_immagini_automatico_dx.py               # Script upload automatico su dropbox(camera destra)
    └── caricamento_immagini_automatico_sx.py               # Script upload automatico su dropbox(camera sinistra)
  ├── Modulo utilizzo finale/                               # Contiene gli script pensati per l'utilizzo completo della stereo camera
    ├── M5_profondimetro_video_foto.py                      # Script finale del M5
    ├── UnitV2_codice_completo_sx.py                        # Script finale della UnitV2 di sinistra
    ├── UnitV2_codice_completo_dx.py                        # Script finale della UnitV2 di destra
    └── vision3d_motion_stereo.py                           # Script in post-processing per visione stereo
  └── Modulo riconoscimento combinato/                      # Contiene gli script e i modelli riguardanti il WP4 e il WP5
    ├── best_float32.tflite                                 # Modello riconoscimento cozze e vongole
    ├── labels.txt                                          # Etichette per cozze e vongole
    ├── labels_righello.txt                                 # Etichetta per righello
    ├── model.tflite                                        # Modello riconoscimento righello
    ├── riconoscimento combinato tflite (senza uart)_dx.py  # Script riconoscimento combinato sia di cozze e vongole che di righelli(camera destra)
    ├── riconoscimento combinato tflite (senza uart)_sx.py  # Script riconoscimento combinato sia di cozze e vongole che di righelli(camera sinistra)
├── documents/:                                             # Contiene la documentazione relativa al progetto come i manuali e lo stato dell'arte.
├── media/:                                                 # Contiene immagini, schemi grafici e file relativi al progetto.
└── old/:                                                   # Contiene la versione precedente del software.
```

---

## 🖥️ Requisiti <a name="requirements"></a>

### Hardware <a name="hardware"></a>

- Microcontrollore:
  - M5StickC Plus
- Camere:
  - 2x UnitV2
- Custodia subacquea
- Interfacce di input:
  - Pulsante magnetico
- Sensori:
  - Profondimetro MS5837-30BA

### Software <a name="software"></a>

- Sistema operativo:

  - Linux embedded (UnitV2 firmware)

- Linguaggi di programmazione:

  - Python 3

  - MicroPython (UIFlow): utilizzato per il controllo hardware e sensori sul modulo di comando.

- Librerie e dipendenze principali:

  - tflite-runtime: utilizzato per l’esecuzione dei modelli di intelligenza artificiale (riconoscimento cozze/vongole e riferimento metrico).

  - OpenCV (cv2): utilizzato per elaborazione immagini, gestione coordinate e calcolo delle distanze in pixel.

  - Dropbox API (REST): utilizzata per il caricamento automatico dei dati tramite richieste HTTPS dirette, l’autenticazione è basata su OAuth2 con Refresh Token.
  - requests: utilizzata per la comunicazione HTTP con i server Dropbox.

  - NumPy: utilizzato per operazioni numeriche e gestione dei dati di output dei modelli.

  - pySerial: utilizzato per la comunicazione UART tra il microcontrollore e la UnitV2.

- Toolchain/IDE:

  - Visual Studio Code (sviluppo e debugging)

  - Terminale Linux / SSH per gestione remota della UnitV2

Per una descrizione dettagliata delle modalità operative del sistema,
dell’installazione e dell’utilizzo in missione subacquea,
fare riferimento al manuale utente:

## 📄 [Manuale Utente Vision3D](documents/Manuale_Utente.pdf)

---

## ⚙️ Configurazioni Pre-Run <a name="pre-run-configuration"></a>

Questa sezione descrive le operazioni necessarie per preparare il sistema Vision3D prima dell’esecuzione di una missione. Il firmware installato sulle UnitV2 risulta già completo e pronto al funzionamento; pertanto, le configurazioni richieste riguardano principalmente la verifica dell’ambiente di esecuzione, la configurazione della rete Wi-Fi e del servizio di upload su cloud.

Diversamente, se il firmware è stato aggiornato e quindi è privo delle modifiche effettuate per utilizzarlo all'interno del progetto Vision3D è consigliato visionare attentamente il Manuale Operatore o con descrizioni più dettagliate il Manuale Sviluppatore.

## 📄 [Manuale Operatore Vision3D](documents/Manuale_Operatore.pdf)

## 📄 [Manuale Sviluppatore Vision3D](documents/Manuale_Sviluppatore.pdf)

### Environment Setup <a name="setup"></a>

#### Preparazione della UnitV2

Verificare che il firmware Linux della UnitV2 sia correttamente installato e presente sulla scheda SD.

Controllare l’accesso al filesystem della SD card, utilizzata per il salvataggio di immagini, video, file di log e report di missione.

#### Configurazione dell’ambiente Python

Il firmware fornito include già tutte le librerie Python necessarie al corretto funzionamento del sistema.

Verificare la presenza e la corretta installazione dei seguenti pacchetti:

- OpenCV per l’acquisizione e l’elaborazione di immagini e video;

- NumPy per le operazioni numeriche e l’elaborazione dei risultati;

- tflite-runtime per l’esecuzione dei modelli di intelligenza artificiale;

- pySerial per la comunicazione UART;

- requests per la comunicazione HTTPS con le API REST di Dropbox.

Verificare che i modelli TensorFlow Lite (.tflite) e i relativi file di etichette siano presenti nella posizione prevista sulla scheda SD.

#### Configurazione della rete Wi-Fi

Configurare una rete Wi-Fi disponibile sulla UnitV2, necessaria esclusivamente per la fase di caricamento dei dati al termine della missione.

Le modalità di configurazione della rete sono descritte in dettaglio nel manuale dedicato (utente / operatore), a cui si rimanda per ulteriori informazioni.

#### Configurazione del servizio di upload su cloud

Disporre di un account Dropbox valido.

Configurare all’interno degli script le credenziali richieste dalle API di Dropbox (App Key, App Secret e Refresh Token).

Verificare la corretta associazione della cartella di destinazione su Dropbox e, se necessario, la sincronizzazione della stessa con un computer locale per il download automatico dei dati di missione.

#### Verifica hardware preliminare

Controllare il corretto funzionamento e posizionamento delle camere, del LED di stato e del pulsante magnetico.

Verificare l’inizializzazione del sensore di pressione e la corretta calibrazione iniziale a pressione atmosferica prima dell’immersione.

Verificare inoltre i collegamenti hardware facendo riferimento allo schema di collegamento fornito nella documentazione e riproposto di seguito.

![Schema di collegamento Hardware](media/Schema_Hardware.png)

Infine verificare la completa impermeabilità della stereo camera prima di procedere con l'immersione.

#### Avvio del software

Gli script vengono eseguiti automaticamente all’accensione, quindi una volta verificato ciò che è stato descritto in precedenza basterà alimentare tramite cavo la stereo camera, attendere che le UnitV2 si connettino alla rete Wi-Fi (es. hotspot), immergerla in acqua, ed infine utilizzarla come è possibile vedere dagli esempi di esecuzione.
Le istruzioni dettagliate per l’avvio sono riportate nel manuale di riferimento.

## ▶️ Esempi di esecuzione <a name="usage"></a>

Di seguito alcuni esempi di esecuzione del sistema Vision3D.

In primis, un esempio di una missione in acqua pubblicata opportunamente dall camera sinistra in questo caso su Dropbox con all'interno tutto ciò che prima è stato presentato più la cartella "DEBUG" prodotta invece dallo script "vision3d_motion_stereo.py" in post processing.

![Cartella di Dropbox (camera sx)](media/demo_foto/cartella_Dropbox.PNG)

Di seguito invece, una foto caricata nella stessa cartella dove è avvenuto il riconoscimento di cozze e vongole tramite bounding box e confidence e in maniera analoga per il sistema metrico.

![Foto riconscimento cozze e vongole](media/demo_foto/debug_cozze.jpg)

![Foto riconscimento sistema metrico](media/demo_foto/debug_righello.jpg)

Una volta terminata la missione è possibile avviare lo script "vision3d_motion_stereo.py" con il quale si può ottenere un output di esempio come quello in foto. Dove in particolare:

- AlignY: è il disallineamento in pixel tra le due camere nell'asse Y
- Z: è la distanza Z in centimetri tra la stereo camera e la scena inquadrata
- Step: è lo spostamento X in centimetri della stereo camera tra una foto e l'altra
- Tot: è lo spostamento X totale in centimetri

![Foto output script stereo visione](media/demo_foto/output_stereo_vision.PNG)

Successivamente lo scrit salverà automaticamente nella cartella di sinistra che è stata data in input una cartella nominata "DEBUG" con all'interno le foto dell'algoritmo sift prima di essere filtrate. In particolare la prima foto rappresenta la stereo visione che permette di calcolare la distanza Z tra l'oggetto e la scena mentre la seconda il flusso di movimento che permette di calcolare lo spostamento lungo l'asse X.

![Foto output sift stereo visione](media/demo_foto/stereo_vision.jpg)

![Foto output sift motion flow](media/demo_foto/motion_flow.jpg)

Infine due video che possono aiutare a comprendere meglio le applicazioni di questo progetto.

🎥 [![Video demo Vision3D in acqua](media/demo_foto/preview_demo_acqua.png)](media/demo_video/video_demo_acqua.mp4)

🎥 [![Video demo Vision3D in aria](media/demo_foto/preview_demo_aria.png)](media/demo_video/video_demo_aria.mp4)

---

## 📅 Pianificazione del Progetto (Gantt)

La pianificazione temporale del progetto Vision3D è riportata nel diagramma di Gantt,
contenente le attività, le milestone e i deliverable.

📊 [Gantt di progetto – Vision3D](documents/Vision3D_Gantt.xlsx)

## 🧪Test Case, Test Procedure e KPI validati

I Test Case (TC), le Test Procedure (TP) e i Key Performance Indicators (KPI)
sono stati definiti, eseguiti e valutati secondo quanto richiesto dal progetto
e sono documentati nel seguente file:

📄 [TC, TP e KPI – Vision3D](documents/Test_Case_Procedure_KPI_Vision3D.docx)

## 👥 Legal <a name="legal"></a>

### Credits <a name="credits"></a>

If you have any suggestions or comments related to this GitHub project, please contact:

_LabMACS, DII, Università Politecnica delle Marche, Via Brecce Bianche, 12, Ancona, 60131, Italy_ - [https://www.labmacs.university/](https://www.labmacs.university/)

- **Project Leader**: [David Scaradozzi](mailto:d.scaradozzi@staff.univpm.it)
- **Project Developer**: [Flavia Gioiello](mailto:f.gioiello@pm.univpm.it)

### License <a name="license"></a>

[![CC BY-NC-SA 4.0][cc-by-nc-sa-shield]][cc-by-nc-sa]

This work is licensed under a
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License][cc-by-nc-sa].

[![CC BY-NC-SA 4.0][cc-by-nc-sa-image]][cc-by-nc-sa]

[cc-by-nc-sa]: http://creativecommons.org/licenses/by-nc-sa/4.0/
[cc-by-nc-sa-image]: https://licensebuttons.net/l/by-nc-sa/4.0/88x31.png
[cc-by-nc-sa-shield]: https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg
