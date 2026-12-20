"""Upload validation, quality checks and model-input preprocessing.
Uploads are re-encoded to PNG, which drops EXIF/DICOM metadata (patient-metadata minimisation)."""
import io
import numpy as np
from PIL import Image, UnidentifiedImageError
from .. import config

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".dcm"}
IMG_SIZE = 224
MEAN, STD = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
MODEL_PREPROCESSING = {
    "image_size": IMG_SIZE,
    "channels": 3,
    "grayscale": True,
    "resize": "bilinear",
    "mean": list(MEAN),
    "std": list(STD),
}


class InvalidImage(ValueError):
    pass


def _read_dicom(data: bytes) -> Image.Image:
    try:
        import pydicom
    except ImportError:
        raise InvalidImage("DICOM support needs 'pydicom' (pip install -r requirements-advanced.txt).")
    try:
        ds = pydicom.dcmread(io.BytesIO(data), force=True)
        arr = ds.pixel_array.astype(np.float32)
    except Exception as e:
        raise InvalidImage(f"Could not read DICOM pixel data: {e}")
    if arr.ndim == 3:
        arr = arr[arr.shape[0] // 2] if arr.shape[-1] not in (3, 4) else arr.mean(-1)
    slope, inter = float(getattr(ds, "RescaleSlope", 1) or 1), float(getattr(ds, "RescaleIntercept", 0) or 0)
    arr = arr * slope + inter
    try:  # window centre/width if present, otherwise robust percentile window
        c, w = ds.WindowCenter, ds.WindowWidth
        c = float(c[0] if hasattr(c, "__len__") else c); w = float(w[0] if hasattr(w, "__len__") else w)
        lo, hi = c - w / 2, c + w / 2
    except Exception:
        lo, hi = np.percentile(arr, [1, 99])
    arr = np.clip((arr - lo) / max(hi - lo, 1e-6), 0, 1)
    if str(getattr(ds, "PhotometricInterpretation", "")) == "MONOCHROME1":
        arr = 1 - arr
    return Image.fromarray((arr * 255).astype(np.uint8), "L")


def validate_upload(filename: str, data: bytes) -> tuple[Image.Image, dict]:
    ext = "." + filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in ALLOWED_EXT:
        raise InvalidImage(f"Unsupported file type '{ext or 'none'}'. Allowed: JPG, JPEG, PNG, DCM.")
    if len(data) == 0:
        raise InvalidImage("The file is empty.")
    if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
        raise InvalidImage(f"File is larger than {config.MAX_UPLOAD_MB} MB.")
    if ext == ".dcm":
        img = _read_dicom(data)
    else:
        try:
            img = Image.open(io.BytesIO(data)); img.load()
        except (UnidentifiedImageError, OSError, SyntaxError) as e:
            raise InvalidImage(f"The file is corrupted or is not a valid image ({type(e).__name__}).")
    return img, quality_report(img, len(data))


def quality_report(img: Image.Image, size_bytes: int) -> dict:
    rgb = np.asarray(img.convert("RGB"), dtype=np.float32)
    gray = rgb.mean(-1)
    sat = float((rgb.max(-1) - rgb.min(-1)).mean())          # radiographs/MRI are ~grayscale
    q = {"width": img.width, "height": img.height, "size_kb": round(size_bytes / 1024, 1),
         "contrast_std": round(float(gray.std()), 2), "mean_intensity": round(float(gray.mean()), 2),
         "color_saturation": round(sat, 2), "warnings": [], "usable": True}
    if min(img.size) < 64:
        q["usable"] = False; q["warnings"].append("Image is smaller than 64 px on one side.")
    if gray.std() < 5:
        q["usable"] = False; q["warnings"].append("Image is almost uniform (blank or nearly blank).")
    if sat > 25:
        q["usable"] = False
        q["warnings"].append("Image is strongly coloured; X-ray/MRI images are normally grayscale. Suitability could not be established.")
    if min(img.size) < 224:
        q["warnings"].append("Image is smaller than the 224 px model input and will be upscaled.")
    q["modality_check"] = "Only basic grayscale/contrast checks were done; the app cannot confirm the image really is the selected modality."
    return q


def to_png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.convert("L" if img.mode in ("L", "I;16", "I") else "RGB").save(buf, "PNG")
    return buf.getvalue()


def to_model_array(img: Image.Image) -> np.ndarray:
    """Returns float32 CHW array, resized to 224x224, grayscale replicated to 3 channels, ImageNet-normalised.
    Identical preprocessing must be used in scripts/train_classifier.py."""
    g = img.convert("L").resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR)
    a = np.asarray(g, dtype=np.float32) / 255.0
    a = np.stack([a, a, a])
    m = np.array(MEAN, dtype=np.float32)[:, None, None]; s = np.array(STD, dtype=np.float32)[:, None, None]
    return (a - m) / s


def display_array(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("L").resize((IMG_SIZE, IMG_SIZE), Image.BILINEAR))
