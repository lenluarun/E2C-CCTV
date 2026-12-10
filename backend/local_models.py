from pathlib import Path
from threading import Lock
import json
import re

ROOT = Path(__file__).resolve().parents[1] / "models"
LOCATE = "LocateAnything-3B"
CATALOG = {LOCATE: "NVIDIA LocateAnything-3B", **{
    f"yolov8{k}": f"YOLOv8 {name}" for k, name in
    (("n", "Nano"), ("s", "Small"), ("m", "Medium"))
}}


def catalog():
    entries = dict(CATALOG)
    for folder in (ROOT, ROOT.parent):
        for path in sorted(folder.glob("*.pt")):
            entries.setdefault(path.stem, path.stem)
    return entries


def weights(key):
    path = ROOT / (key + ".pt")
    return path if path.is_file() else ROOT.parent / path.name


def installed(key):
    if key != LOCATE:
        return weights(key).is_file()
    path = ROOT / key
    if (path / ".installing").exists():
        return False
    try:
        index = json.loads((path / "model.safetensors.index.json").read_text())
        files = set(index["weight_map"].values())
        return bool(files) and all((path / f).is_file() for f in files | {"config.json", "processor_config.json"})
    except (OSError, ValueError, KeyError):
        return False


def download(key):
    from huggingface_hub import hf_hub_download, snapshot_download
    if key == LOCATE:
        path = ROOT / key
        path.mkdir(parents=True, exist_ok=True)
        marker = path / ".installing"
        marker.touch()
        snapshot_download("nvidia/" + LOCATE, revision="c32291ca5e996f5a7a485845b4f57a233936bba0",
                          local_dir=path, ignore_patterns=["assets/*", "training_args.bin"])
        # Use sibling imports as in the Windows-tested local checkpoint.
        for filename in ("modeling_qwen2.py", "modeling_locateanything.py"):
            module = path / filename
            source = re.sub(r"(?m)^from \.(\w+) import ", r"from \1 import ", module.read_text(encoding="utf8"))
            module.write_text(source, encoding="utf8")
        marker.unlink()
    else:
        hf_hub_download("Ultralytics/YOLOv8", key + ".pt", revision="27f858f2dc238503a66ce10248cf7ec71a3ded5d", local_dir=ROOT)


class YoloEngine:
    def __init__(self, key):
        from ultralytics import YOLO
        self.model = YOLO(str(weights(key)))
        self.lock = Lock()
        self.is_loaded = True

    def process_frame(self, frame, prompt, **kwargs):
        labels = {p.strip().lower() for p in re.split(r"</c>|,", prompt)}
        with self.lock:
            result = self.model.predict(frame, imgsz=kwargs.get("imgsz", 640), verbose=False)[0]
        rows = []
        for x1, y1, x2, y2, confidence, cls in result.boxes.data.tolist():
            label = result.names[int(cls)]
            if label in labels:
                rows.append([x1, y1, x2, y2, label, confidence])
        return rows
