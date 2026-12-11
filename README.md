# ASOCT-MCD: Minuscule Cell Detection in AS-OCT Images

A Python package for detecting minuscule cells in Anterior Segment Optical Coherence Tomography (AS-OCT) medical images.

## Installation

```bash
pip install asoct-mcd
```

## Basic Usage

```python
from asoct_mcd.pipeline import MCDPipelineBuilder

# Create pipeline with default settings
pipeline = MCDPipelineBuilder().build()

# Detect cells in image
result = pipeline.detect_cells("image.png")

# Print results
print(f"Detected {result.cell_count} cells")
print(f"Cell locations: {result.cell_locations}")
```

## Custom Configuration

```python
# Using dictionary configuration
config = {
    "threshold": {"lambda_factor": 0.9, "method": "isodata"},
}

pipeline = MCDPipelineBuilder().from_dict(config).build()
result = pipeline.detect_cells("image.png")
```


### Showcase
#### Original image
![](readme_images/asoct_image.png)
#### Anterior Chamber Mask
![](readme_images/chamber_mask.png)
#### Cell Dection by MCD
![](readme_images/asoct_image_with_cell_boxes.png)


## Model Storage and Management
Default Model Storage Locations
The ASOCT-MCD package automatically downloads and manages pre-trained models. Models are cached locally following standard ML library conventions:
Default Cache Directories
Linux/macOS:
```
~/.cache/asoct_mcd/models/
├── sam_vit_b_01ec64.pth              # SAM ViT-B segmentation model (~375MB)
└── spatial_attention_network.pth     # Cell classification model (~1MB)
```
Windows:
```
C:\Users\<username>\.cache\asoct_mcd\models\
├── sam_vit_b_01ec64.pth              # SAM ViT-B segmentation model (~375MB)
└── spatial_attention_network.pth     # Cell classification model (~1MB)
```

## Requirements
- Python >= 3.9
- See requirements.txt for full list

## Citation
To cite MCD in publications, please use:

```bibtex
@inproceedings{chen2025minuscule,
  title={Minuscule Cell Detection in AS-OCT Images with Progressive Field-of-View Focusing},
  author={Chen, Boyu and Solebo, Ameenat and Shi, Daqian and Wu, Jinge and Taylor, Paul},
  booktitle={International Conference on Medical Image Computing and Computer-Assisted Intervention},
  pages={365--375},
  year={2025},
  organization={Springer}
}

```
## Acknowledgements
Thanks to the support of AWS Doctoral Scholarship in Digital Innovation, awarded through the UCL Centre for Digital Innovation. We thank them for their generous support.
![](readme_images/AWS.png)
![](readme_images/CDI.png)

## Local web interface

From the repository folder, use a Python version supported by PyTorch and create
a new virtual environment on the machine that will run the app.

### macOS and Linux

```sh
python3 -m venv .web-venv
.web-venv/bin/python -m pip install -e . -r web/requirements.txt
.web-venv/bin/python web/app.py
```

### Windows PowerShell

```powershell
py -m venv .web-venv
.\.web-venv\Scripts\python.exe -m pip install -e . -r web/requirements.txt
.\.web-venv\Scripts\python.exe web/app.py
```

### Open the app

After setup on macOS, you can double-click `Open MCD.command` in Finder
to start the server. Open http://127.0.0.1:8766. Choose a single AS-OCT image or use the
bundled sample, then select **Run detection**. The scan viewer can overlay the
anterior chamber mask and detected cells. Download the cell locations as a CSV
with x and y coordinates in image pixels.

The web server listens on loopback and processes images locally. The first
analysis may download the original models into the repository's
`.web-models` folder. Uploaded images are removed from temporary storage
after processing. This interface is for research use.

### Exploratory inflammation score

To enable reference scoring, place your copy of
`dataset5_42_eyes_2022.csv` in a `datasets` folder beside this repository.
The detector can run without that CSV. A regularized logistic regression
fits the probability of a clinician-recorded grade of 0.5+ or higher as
`sigmoid(intercept + slope × log(1 + machine_count))`. The model uses the one
42-eye table once. It skips the other CSVs and the published aggregate summaries.
The outcome describes recorded inflammation, and the CSV lacks confirmed
diagnosis labels. The displayed reference estimate is exploratory and unvalidated
for MCD counts. Counts outside the observed range and scans without a chamber
mask receive no estimate. The app reports an unavailable score if the reference
file is missing or invalid. A disease model would need scans with independently
confirmed diagnostic labels, MCD counts from those scans, and external calibration.
