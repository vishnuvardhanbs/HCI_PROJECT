const byId = (id) => document.getElementById(id);
const preview = byId("scan-preview");
const canvas = byId("analysis-view");
const context = canvas.getContext("2d");
const fileInput = byId("scan");
const analyze = byId("analyze");
const sample = byId("sample");
const cells = byId("show-cells");
const chamber = byId("show-mask");
const exportButton = byId("export");
let file = null;
let previewUrl = null;
let result = null;

function status(message, isError = false) {
  byId("status").textContent = message;
  byId("status").dataset.error = isError;
}

function clearResult() {
  result = null;
  byId("count").textContent = "—";
  byId("candidates").textContent = "—";
  byId("reference-output").textContent = "Run detection to compare the count.";
  cells.disabled = chamber.disabled = exportButton.disabled = true;
  canvas.hidden = true;
  preview.hidden = false;
}

function selectScan(nextFile) {
  file = nextFile;
  clearResult();
  byId("filename").textContent = file?.name ?? "Bundled AS-OCT example";
  byId("resolution").textContent = "";
  if (previewUrl) URL.revokeObjectURL(previewUrl);
  previewUrl = file ? URL.createObjectURL(file) : null;
  preview.src = previewUrl ?? "/sample";
  status(file ? "Image ready to analyze." : "Sample ready to analyze.");
}

preview.addEventListener("load", () => {
  preview.hidden = Boolean(result);
  byId("resolution").textContent = preview.naturalWidth + " × " + preview.naturalHeight;
});

preview.addEventListener("error", () => {
  preview.hidden = true;
  status("Browser preview unavailable. Run detection to view the scan.");
});

fileInput.addEventListener("change", () => {
  if (fileInput.files.length) selectScan(fileInput.files[0]);
});

sample.addEventListener("click", () => {
  fileInput.value = "";
  selectScan(null);
});

async function loadImage(data) {
  const image = new Image();
  image.src = "data:image/png;base64," + data;
  await image.decode();
  return image;
}

function render() {
  if (!result) return;
  const { width, scan, maskOverlay } = result;
  context.drawImage(scan, 0, 0);
  if (chamber.checked) context.drawImage(maskOverlay, 0, 0);
  if (cells.checked) {
    const radius = Math.max(5, Math.round(width / 180));
    context.lineWidth = Math.max(2, width / 650);
    context.strokeStyle = "#78e9c9";
    context.beginPath();
    for (const [x, y] of result.cells) {
      context.rect(x - radius, y - radius, radius * 2, radius * 2);
    }
    context.stroke();
  }
}

function formatReferenceEstimate(reference) {
  const percent = new Intl.NumberFormat(undefined, { style: "percent" }).format(reference.probability);
  return percent + " fitted reference estimate · " + reference.reference_eyes + " eyes";
}

analyze.addEventListener("click", async () => {
  clearResult();
  analyze.disabled = sample.disabled = fileInput.disabled = true;
  analyze.textContent = "Analyzing…";
  try {
    status("Running detection. The first run may download the model files.");
    const form = new FormData();
    if (file) {
      form.append("scan", file);
    } else {
      const image = await fetch("/sample");
      if (!image.ok) throw new Error("The bundled sample could not be loaded.");
      form.append("scan", await image.blob(), "sample.png");
    }
    const response = await fetch("/analyze", { method: "POST", body: form });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);

    const [scan, mask] = await Promise.all([loadImage(data.image), loadImage(data.mask)]);
    const overlay = document.createElement("canvas");
    overlay.width = data.width;
    overlay.height = data.height;
    const overlayContext = overlay.getContext("2d");
    overlayContext.drawImage(mask, 0, 0);
    const pixels = overlayContext.getImageData(0, 0, overlay.width, overlay.height);
    for (let index = 0; index < pixels.data.length; index += 4) {
      pixels.data[index + 3] = pixels.data[index] ? 100 : 0;
      pixels.data[index] = 105;
      pixels.data[index + 1] = 145;
      pixels.data[index + 2] = 255;
    }
    overlayContext.putImageData(pixels, 0, 0);

    result = { ...data, scan, maskOverlay: overlay };
    canvas.width = data.width;
    canvas.height = data.height;
    preview.hidden = true;
    canvas.hidden = false;
    byId("resolution").textContent = data.width + " × " + data.height;
    byId("count").textContent = data.cell_count;
    byId("candidates").textContent = data.candidate_count;
    const reference = data.inflammation_reference;
    byId("reference-output").textContent = reference.reason ??
      formatReferenceEstimate(reference);
    cells.disabled = chamber.disabled = exportButton.disabled = false;
    render();
    status("Analysis complete.");
  } catch (error) {
    status(error.message || "Analysis could not finish.", true);
  } finally {
    analyze.disabled = sample.disabled = fileInput.disabled = false;
    analyze.textContent = "Run detection";
  }
});

cells.addEventListener("change", render);
chamber.addEventListener("change", render);

exportButton.addEventListener("click", () => {
  if (!result) return;
  const rows = ["cell,x_px,y_px", ...result.cells.map(([x, y], index) => [index + 1, x, y].join(","))];
  const url = URL.createObjectURL(new Blob([rows.join("\r\n") + "\r\n"], { type: "text/csv" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = "mcd-cell-coordinates.csv";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
