"""Local browser interface for the AS-OCT cell detection pipeline."""

import base64
import io
import os
import tempfile
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, request, send_from_directory
from PIL import Image, UnidentifiedImageError

from inflammation import reference_score

WEB = Path(__file__).resolve().parent
ROOT = WEB.parent
IMAGE_SUFFIXES = {"PNG": ".png", "JPEG": ".jpg", "TIFF": ".tiff", "BMP": ".bmp"}
MAX_PIXELS = 16_000_000

os.environ.setdefault("ASOCT_MCD_CACHE", str(ROOT / ".web-models"))
app = Flask(__name__, static_folder=str(WEB / "assets"), static_url_path="/assets")
app.config.update(MAX_CONTENT_LENGTH=25 * 1024 * 1024, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
pipeline = None
analysis_lock = Lock()


@app.get("/")
def index():
    return send_from_directory(WEB, "index.html")


@app.get("/sample")
def sample():
    return send_from_directory(ROOT / "examples", "image1.png", mimetype="image/png")


@app.errorhandler(413)
def too_large(_error):
    return jsonify(error="Choose an image smaller than 25 MB."), 413


@app.post("/analyze")
def analyze():
    global pipeline
    upload = request.files.get("scan")
    if upload is None:
        return jsonify(error="Choose an AS-OCT image to analyze."), 400

    try:
        with Image.open(upload.stream) as source:
            suffix = IMAGE_SUFFIXES.get(source.format)
            if suffix is None or getattr(source, "n_frames", 1) != 1:
                return jsonify(error="Use a single-frame PNG, JPEG, TIFF, or BMP image."), 400
            if source.width * source.height > MAX_PIXELS:
                return jsonify(error="Choose an image with at most 16 million pixels."), 400
            source.verify()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, ValueError):
        return jsonify(error="This image could not be read. Choose a valid single-frame image."), 400

    try:
        import cv2

        with tempfile.TemporaryDirectory(prefix="mcd-scan-") as directory:
            scan = Path(directory) / ("scan" + suffix)
            upload.stream.seek(0)
            upload.save(scan)
            image = cv2.imread(str(scan), cv2.IMREAD_COLOR)
            if image is None:
                return jsonify(error="This image could not be decoded by the detector."), 400
            height, width = image.shape[:2]
            preview_ok, preview = cv2.imencode(".png", image)
            if not preview_ok:
                return jsonify(error="A preview could not be generated for this scan."), 400
            with analysis_lock:
                if pipeline is None:
                    from asoct_mcd.pipeline import MCDPipelineBuilder

                    pipeline = MCDPipelineBuilder().build()
                result = pipeline.detect_cells(str(scan))

            mask = Image.fromarray((result.chamber_mask != 0).astype("uint8") * 255)
            mask_data = io.BytesIO()
            mask.save(mask_data, format="PNG")
            return jsonify(
                width=width,
                height=height,
                image=base64.b64encode(preview.tobytes()).decode("ascii"),
                mask=base64.b64encode(mask_data.getvalue()).decode("ascii"),
                cells=result.cell_locations,
                cell_count=result.cell_count,
                candidate_count=result.candidate_count,
                inflammation_reference=(
                    reference_score(result.cell_count)
                    if result.chamber_mask.any()
                    else {"reason": "No anterior chamber mask was detected."}
                ),
                method=result.processing_info["threshold_method"],
            )
    except Exception:
        app.logger.exception("MCD analysis failed")
        return jsonify(error="Analysis could not finish. Check that the model files are available and try another AS-OCT scan. See the local server log for details."), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("MCD_WEB_PORT", "8766")))
