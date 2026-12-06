# LabMACS Project Template
<div style="display: flex; flex-wrap: wrap; gap: 10px;">

![version](https://img.shields.io/badge/version-1.0-blue.svg)

![IDE](https://img.shields.io/badge/-IDE-blue?style=flat)
![language](https://img.shields.io/badge/-language-blue?style=flat)

These are recommended guidelines for the proper creation and management of a GitHub repository.

<p align="center">
    <a href="https://www.labmacs.university/">
<img src="media/LabMACS.png" width=20% height=20%> </a>
</p>

> *Disclaimer:*  
> This is only a template. Feel free to modify, adapt, or extend it as needed to best fit the specific requirements of your project.    
> You may also consider adding a logo for the group or project next to the LabMACS logo.

---


| Version | Date       | Description               |
|---------|------------|---------------------------|
| v1.0    | 2025-10-27 | First guidelines version  |

---

## 📑 Table of Contents
1. [Project Overview](#project-overview)
2. [Folder Structure](#folder-structure)
3. [Requirements](#requirements)
    1. [Hardware](#hardware)
    2. [Software](#software)
4. [Pre-Run Configuration](#pre-run-configuration)
    1. [Environment Setup](#setup)
5. [Usage](#usage)
   1. [Run the software](#run)
   2. [Execution Examples](#execution-examples)
6. [Legal](#legal)
    1. [Credits](#credits)
    2. [License](#license)

---

## 🧩 Project Overview <a name="project-overview"></a>
**VisionTrack** is an end-to-end computer vision pipeline developed for the *Mechatronics Laboratory* course (A.A. 2026/2027) at **Università Politecnica delle Marche**. The system enables autonomous underwater vehicles (AUVs) and remotely operated vehicles (ROVs) to automatically detect, classify, and persistently track marine organisms with a primary focus on **benthic seabed species** across underwater imagery and real-time video streams.

### Core Objectives
* **Underwater Object Detection:** Accurately localize and classify **20 marine species** (including 12 benthic classes such as sea urchins, starfish, holothurians, scallops, crabs, and corals/anemones) under challenging underwater conditions such as color distortion, low contrast, turbidity, and occlusion.
* **Persistent Multi-Object Tracking (MODT):** Maintain consistent object identities (`track_id`) and visualize movement trajectories across consecutive video frames without relying on computationally heavy neural re-identification (Re-ID) networks.
* **Edge Deployment Feasibility:** The system is designed to be lightweight enough for future deployment on an embedded **NVIDIA Jetson TX2** board.

### System Pipeline Architecture
The software architecture is organized into five sequential stages:

1. **Input Acquisition:** Ingests single underwater frames or continuous video/image sequences from ROV/AUV cameras.
2. **Preprocessing & Data Curation:** Performs frame extraction, perceptual-hash (`pHash`) deduplication, sequence-level splitting (preventing data leakage), and domain-specific underwater data augmentation across a unified **23,283-image dataset** (**186,054 bounding boxes**) combining **RUOD-R**, **JODD**, **BrackishMOT**, and **DeepSea MOT**.
3. **Detection (`YOLOv10s`):** Lightweight NMS-free single-stage detector fine-tuned on underwater imagery to output bounding boxes, species class labels, and confidence scores.
4. **Tracking (`Deterministic BoT-SORT`):** Tracking-by-detection module combining Kalman filtering, Camera Motion Compensation (`CMC`), two-stage IoU association, and extended occlusion buffering (`with_reid: False`) to assign persistent IDs and log trajectory histories.
5. **Output & Evaluation:** Renders annotated frames with bounding boxes, persistent IDs, trajectory trails, and real-time FPS/latency telemetry, alongside quantitative Verification & Validation (`pycocotools` for `mAP50`/`mAP50-95` and `motmetrics` for `IDF1`/`IDSW`).

```mermaid
flowchart LR
    S1["Stage 1: Input Data<br/>(src/visiontrack/input, data)<br/>Underwater Images, Videos & Image Sequences<br/>Image Loader,<br/>Video Loader"]

    S2["Stage 2: Preprocessing<br/>(src/visiontrack/preprocessing)<br/>Video Frame Extraction, 640 × 640 Resizing,<br/>Image Normalization, Optional Underwater Enhancement,<br/>Sequence-Aware Dataset Splitting"]

    S3["Stage 3: Object Detection<br/>(src/visiontrack/detection)<br/>YOLOv10-s Model,<br/>Model Loader,<br/>Bounding Boxes,<br/>Species Class Labels & Confidence Scores"]

    S4["Stage 4: Temporal Tracking<br/>(src/visiontrack/tracking)<br/>BoT-SORT Tracker,<br/>Kalman Filter Motion Prediction,<br/>Camera Motion Compensation (CMC ON),<br/>Neural ReID OFF, Persistent Track IDs"]

    S5["Stage 5: Output & Quantitative Evaluation<br/>(src/visiontrack/output, src/visiontrack/evaluation)<br/>Annotated Images & Videos,<br/>Bounding Boxes, Species Labels & Track IDs,<br/>Detection Metrics, Tracking Metrics,<br/>FPS, Inference Latency & Memory Usage"]

    S1 --> S2 --> S3 --> S4 --> S5
```

---

## 📁 Folder Structure <a name="folder-structure"></a>

The project is organized into the following main directories:

-> **`src`**:  
  Contains the core software.

-> **`documents`**:  
  Includes documentation related to the project, such as manuals, datasheets, the state of the art and reports. Detailed guidelines for managing the GitHub repository and creating manuals and the state of the art can be found here.
  
-> **`media`**:  
  Contains images, schematics, and support files relevant to the project.

-> **`old`**:  
  Contains earlier versions of the software.

---

## 🖥️ Requirements <a name="requirements"></a>
> List all required components **with versions** and **official links** to download them.

### Hardware <a name="hardware"></a>
- Microcontrollers: `e.g., M5CoreS3, ...`
- Sensors/Actuators: `e.g., Witmotion WTGAHRS2, depth sensor, BLDC motor, ...`

### Software <a name="software"></a>
- OS: `e.g. Ubuntu 22.04, Windows 10, ...`
- Languages: ` e.g. Python 3.11`, `C++20`, ...
- Main dependencies and versions: `numpy 1.26.4`, `opencv 4.9.0`, ...
- Toolchain/IDE: `CMake 3.28`, `PlatformIO 6.1.16`, `VS Code 1.105, ...`


---

## ⚙️ Pre-Run Configuration <a name="pre-run-configuration"></a>
> Clear, step-by-step instructions to **install and compile** the software.
> For detailed installation instructions, refer to the **User Manual**.

### Environment Setup <a name="setup"></a>
```bash
# Example (Python)
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
---

## ▶️ Usage <a name="usage"></a>

### Run the software <a name="run"></a>
> Clear, step-by-step instructions to **launch** the software.
> The executable should be located in the repository root (not inside any folder)

### Execution Examples <a name="execution-examples"></a>
> Provide some practical use cases and expected output examples

## 👥  Legal <a name="legal"></a>
### Credits <a name="credits"></a>
If you have any suggestions or comments related to this GitHub project, please contact:

*LabMACS, DII, Università Politecnica delle Marche, Via Brecce Bianche, 12, Ancona, 60131, Italy* - [https://www.labmacs.university/](https://www.labmacs.university/)

* **Project Leader**: [David Scaradozzi](mailto:d.scaradozzi@staff.univpm.it)
* **Project Developer**: [Flavia Gioiello](mailto:f.gioiello@pm.univpm.it)

### License <a name="license"></a>
[![CC BY-NC-SA 4.0][cc-by-nc-sa-shield]][cc-by-nc-sa]

This work is licensed under a
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License][cc-by-nc-sa].

[![CC BY-NC-SA 4.0][cc-by-nc-sa-image]][cc-by-nc-sa]

[cc-by-nc-sa]: http://creativecommons.org/licenses/by-nc-sa/4.0/
[cc-by-nc-sa-image]: https://licensebuttons.net/l/by-nc-sa/4.0/88x31.png
[cc-by-nc-sa-shield]: https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg

The “Meccatronica template” is free available.
