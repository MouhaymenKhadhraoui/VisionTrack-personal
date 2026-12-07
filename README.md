# VisionTrack: Underwater Object Detection & Tracking

<div style="display: flex; flex-wrap: wrap; gap: 10px;">

![version](https://img.shields.io/badge/version-1.0-blue.svg)

![IDE](https://img.shields.io/badge/-IDE-blue?style=flat)
![language](https://img.shields.io/badge/-language-blue?style=flat)

</div>

<p align="center">
    <a href="https://www.labmacs.university/">
    <img src="media/LabMACS.png" width=20% height=20%> </a>
</p>

> *Disclaimer:*
> This repository follows the LabMACS GitHub guidelines and the Meccatronica
> project template. It is a work in progress: the components listed as
> **placeholder** in the tables below have not been implemented yet.

Corso di Laboratorio di Meccatronica — Prof. D. Scaradozzi
Academic year 2026/2027

---

| Version | Date       | Description               |
|---------|------------|---------------------------|
| v1.0    | 07/12/2026 | First repository version  |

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
6. [Project Management Data](#project-management-data)
7. [Legal](#legal)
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
    S1["Fase 1: Acquisizione<br>dell'Input"] --> S2["Fase 2: Pre-elaborazione<br>e Cura dei Dati"]
    S2 --> S3["Fase 3: Rilevamento<br>(YOLOv10s)"]
    S3 --> S4["Fase 4: Tracciamento<br>(Deterministic BoT-SORT)"]
    S4 --> S5["Fase 5: Output e<br>Valutazione Quantitativa"]

    S1 --> S2 --> S3 --> S4 --> S5
```

---

## 📁 Folder Structure <a name="folder-structure"></a>

```
visiontrack/
├── README.md
├── LICENSE
├── .gitignore
├── requirements.txt
├── visiontrack.spec              # PyInstaller build specification
├── visiontrack.py                # CLI entry point (executable at repository root)
├── src/
│   ├── detection/                # Object detection and recognition
│   ├── tracking/                 # Temporal object tracking
│   ├── preprocessing/            # Dataset selection and preprocessing
│   └── evaluation/               # Metrics, KPI checks and test protocols
├── documents/
│   ├── manuals/
│   │   ├── user_manual.md
│   │   ├── operator_manual.md
│   │   └── developer_manual.md
│   ├── state_of_the_art.md       # State-of-the-art report
│   ├── test_protocol.md          # Test cases (TC), test procedures (TP), KPI
│   ├── project_timeline.md       # Development timeline, failed attempts
│   ├── kpi_and_results.md        # KPI thresholds and measured results
│   ├── data_analysis/            # Dataset and signal analysis results
│   └── references/               # Useful papers, including those not used
└── media/                        # Images, schematics and demo material
```

-> **`src`**:
  Contains the core software, grouped by pipeline stage.

-> **`documents`**:
  Includes documentation related to the project: manuals, state of the art,
  test protocol, KPI, timeline and analysis results.

-> **`media`**:
  Contains images, schematics, demo videos and support files relevant to the
  project.

> **Note.** Every `.py` file under `src/` is a **placeholder**: the file exists so
> that the folder structure matches the project pipeline, but it contains no
> implementation. The real source files, their names and their contents are not
> yet finalised.

---

## 🖥️ Requirements <a name="requirements"></a>
### Hardware <a name="hardware"></a>

- Development machine with a CUDA-capable GPU. The free GPU environments used
  during development are **Kaggle** and **Google Colab**.
- Edge deployment reference board: **NVIDIA Jetson TX2** (assessment target for
  future embedded deployment; the pipeline has not been deployed on it yet).

### Software <a name="software"></a>
- **Operating Systems**: Windows 10 (local environment) and [Ubuntu 24.04.4 LTS](https://releases.ubuntu.com/24.04/) (Google Colab)
- **Programming Language**: [Python 3.13.18](https://www.python.org/downloads/)
- **Development Tools**: [Visual Studio Code](https://code.visualstudio.com/) and [Google Colab](https://colab.research.google.com/)
- **Dependency Management**: [pip](https://pip.pypa.io/)
- **Core Frameworks & Libraries**:
  * [PyTorch](https://pytorch.org/) (`torch == 2.14.1+cu130`) with [CUDA 13.0](https://developer.nvidia.com/cuda-toolkit) — deep learning framework and GPU acceleration
  * [Ultralytics](https://docs.ultralytics.com/) (`ultralytics == 8.4.219`) — [YOLOv10-s](https://docs.ultralytics.com/models/yolov10/) object detection framework
  * [BoxMOT](https://github.com/mikel-brostrom/boxmot) (`boxmot == 26.0.0`) — [BoT-SORT](https://github.com/NirAharon/BoT-SORT) multi-object tracking framework
  * [OpenCV](https://opencv.org/) (`opencv-python == 5.1.0.95`) — image and video processing
- **Evaluation & Data Processing:**
  * [py-motmetrics](https://github.com/cheind/py-motmetrics) (`motmetrics`) — CLEAR MOT (`MOTA`, `IDSW`, `FP`, `FN`) and `IDF1` evaluation metrics
  * [scikit-learn](https://scikit-learn.org/) (`scikit-learn`) — 3-fold sequence-level `GroupKFold` validation partitioning
  * [NumPy](https://numpy.org/) & [pandas](https://pandas.pydata.org/) — array operations (with `np.asfarray` NumPy 2.x shim) and CSV result exports
  * [KaggleHub](https://github.com/Kaggle/kagglehub) (`kagglehub`) — dataset retrieval for BrackishMOT RGB sequences ❓
 
> **Placeholders.** Version pinning in `requirements.txt` is a `placeholder`. The
> project documentation does not record the exact versions used, so they must be
> fixed by the team before a reproducible release.

---

## ⚙️ Pre-Run Configuration <a name="pre-run-configuration"></a>

> Clear, step-by-step instructions to install the software.
> For detailed installation instructions, refer to the
> [User Manual](documents/manuals/user_manual.md).

### Environment Setup <a name="setup"></a>

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Datasets and model weights

Downloading and configuring the datasets (RUOD-R, JODD, BrackishMOT, DeepSea MOT)
and the trained model weights (`best.pt`) is **not yet documented** in this
repository. Configuration file paths are placeholders.

### Building the executable

`visiontrack.spec` is the PyInstaller build specification. The build is launched as:

```bash
pyinstaller visiontrack.spec
```

> **Status.** The build specification and these instructions are provided, but the
> executable has **not** been built or tested by the team. No pre-built binary is
> committed to this repository.

---

## ▶️ Usage <a name="usage"></a>

### Run the software <a name="run"></a>

The entry point is `visiontrack.py`, located at the repository root.

```bash
python visiontrack.py --help
```

> **Status.** The CLI entry point is a `placeholder`: its argument parser and its
> pipeline stages are **not implemented**. Running it currently reports that the
> pipeline is not implemented.

### Execution Examples <a name="execution-examples"></a>

> **Placeholder.** Execution examples, screenshots and expected outputs are not yet
> available. The project presentation reports the following measured results, which
> will be reproduced as execution examples once the pipeline is integrated:

**Detector unit test (EXP-001, `best.pt`, test set: 6,885 images, 20 classes, pycocotools, weighted mean)**

| Metric | Result | Threshold | Outcome |
| --- | --- | --- | --- |
| mAP50 (RNF01) | 67.1% | ≥ 60% | Passed |
| mAP50 (KPI1.1) | 67.1% | ≥ 75% | Not reached (−7.9 points) |
| mAP50-95 (KPI1.2) | 45.7% | ≥ 46% | Not reached (−0.3 points) |

**Detector, weighted vs standard mean**

|  | Weighted | Standard |
| --- | --- | --- |
| mAP50 | 67.1% | 57.7% |
| mAP50-95 | 45.7% | 41.1% |

**mAP50 by dataset of origin**

| RUOD | JODD | BrackishMOT |
| --- | --- | --- |
| 72.6% | 58.5% | 41.8% |

**Fine-tuning experiment comparison (mAP50-95, shared validation set, pycocotools)**

|  | RUOD-R (882) | JODD (847) | BrackishMOT (179) | Total (1908) |
| --- | --- | --- | --- | --- |
| EXP-001 | 0.483 | 0.412 | 0.240 | 0.385 |
| EXP-002 | 0.485 | 0.435 | 0.082 | 0.394 |

---

## 📊 Project Management Data <a name="project-management-data"></a>

### Gantt

> **Placeholder.** The Gantt diagram is a required element of the README
> (per the GitHub guidelines) and has not been added to this repository yet.

```mermaid
timeline
    title P3AA_VisionTrack milestones (2026–2027)
    12 Nov 2026 : M1<br>Concept Review
    03 Dec 2026 : M2<br>Revisione intermedia Proof of Concept
    17 Dec 2026 : M3<br>Final Delivery & TRL Assessment
```


### Deliverables

| ID | Deliverable | Expected content | Deadline | WP | Status |
| --- | --- | --- | --- | --- | --- |
| D1 | Project planning | Use-case scenario, Gantt diagram, functional and non-functional requirements, KPI with thresholds, test cases and test procedures | 12/11/2026 | WP2 | Completed |
| D2 | State-of-the-art draft and architecture | State-of-the-art draft comparing detectors and trackers, justified choice against constraints, pipeline schematic | 23/11/2026 | WP3 | Completed |
| D3 | Dataset & preprocessing package | Selected, preprocessed datasets split into train/val/test, scripts used | 24/11/2026 | WP4 | Completed |
| D4 | Proof of concept detection & tracking | Software with a base detector and integrated tracker (persistent IDs), working on test data | 07/12/2026 | WP5 | In progress |
| D5 | Evaluation and test report | Report with test protocol, detection and tracking metrics compared against KPI, error analysis, optimisations, regression tests and reproducibility | 12/12/2026 | WP6 | In progress |
| D6 | Software and demonstration | Final software version and demonstration of its operation | 17/12/2026 | WP7 | Not started |
| D7 | GitHub delivery | Versioned repository with code, state of the art and user manual (installation and use) | 17/12/2026 | WP7 | In progress |

### KPI and test case documentation

See [`documents/kpi_and_results.md`](documents/kpi_and_results.md) for the KPI
thresholds and
[`documents/test_protocol.md`](documents/test_protocol.md) for the test cases
(TC) and test procedures (TP) as executed and evaluated.

---

## 👥 Legal <a name="legal"></a>

### Credits <a name="credits"></a>

If you have any suggestions or comments related to this GitHub project, please contact:

*LabMACS, DII, Università Politecnica delle Marche, Via Brecce Bianche, 12, Ancona, 60131, Italy* - [https://www.labmacs.university/](https://www.labmacs.university/)

* **Project Leader**: [David Scaradozzi](mailto:d.scaradozzi@staff.univpm.it)
* **Project Supervisor**: Flavia Gioiello
* **Project Developer**: [Flavia Gioiello](mailto:f.gioiello@pm.univpm.it)

### Team

| Role | Member |
| --- | --- |
| Project Manager | Davide Catrinoiu (S1132328) |
| Computer Vision & AI Engineer | Giulia Santanocito (S1129613), Mouhaimene Khadhraoui |
| Software Integration Engineer | Robert Laurentiu Mincu (S1134525), Abdelmouhaimene Khadhraoui (S1133005) |
| Data Analyst | Davide Catrinoiu, Robert Laurentiu Mincu |
| Validation Engineer | Davide Catrinoiu, Giulia Santanocito, Abdelmouhaimene Khadhraoui, Robert Laurentiu Mincu |

### License <a name="license"></a>

[![CC BY-NC-SA 4.0][cc-by-nc-sa-shield]][cc-by-nc-sa]

This work is licensed under a
[Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International License][cc-by-nc-sa].

[![CC BY-NC-SA 4.0][cc-by-nc-sa-image]][cc-by-nc-sa]

[cc-by-nc-sa]: http://creativecommons.org/licenses/by-nc-sa/4.0/
[cc-by-nc-sa-image]: https://licensebuttons.net/l/by-nc-sa/4.0/88x31.png
[cc-by-nc-sa-shield]: https://img.shields.io/badge/License-CC%20BY--NC--SA%204.0-lightgrey.svg

The "Meccatronica template" is free available.
