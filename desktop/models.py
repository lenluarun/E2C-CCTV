"""Model diagnostics run on aggregate statistics or a synthetic ONNX input."""
import hashlib
import json
import os
import time
from urllib.request import Request, urlopen

import cv2
import numpy as np

OLLAMA = "http://127.0.0.1:11434"
CLOUD = "https://api.openai.com/v1/chat/completions"


def post(url, data, headers=None, timeout=90):
    request = Request(url, data=json.dumps(data).encode(),
                      headers={"Content-Type": "application/json", **(headers or {})})
    with urlopen(request, timeout=timeout) as response:
        return json.load(response)


def describe(provider, model, metrics):
    if not model.strip():
        raise ValueError("Enter a model name.")
    prompt = ("Explain these desktop video playback diagnostics in two short sentences. "
              "Limit your answer to decoder performance and evidence catalog health. "
              + json.dumps(metrics))
    if provider == "Ollama":
        result = post(OLLAMA + "/api/generate", {"model": model, "prompt": prompt, "stream": False})
        return result["response"]
    token = os.environ.get("OPENAI_API_KEY")
    if not token:
        raise ValueError("Set OPENAI_API_KEY and restart E2C to enable cloud summaries.")
    result = post(CLOUD, {"model": model, "messages": [{"role": "user", "content": prompt}]},
                  {"Authorization": "Bearer " + token})
    return result["choices"][0]["message"]["content"]


def pull_model(name):
    if not name.strip():
        raise ValueError("Enter an Ollama model name.")
    result = post(OLLAMA + "/api/pull", {"model": name, "stream": False}, timeout=1800)
    return result["status"]


def benchmark(path, size):
    if size not in (320, 640, 1280):
        raise ValueError("Select a supported test input size.")
    with open(path, "rb") as source:
        digest = hashlib.file_digest(source, "sha256").hexdigest()
    net = cv2.dnn.readNetFromONNX(path)
    tensor = np.zeros((1, 3, size, size), dtype=np.float32)
    net.setInput(tensor)
    start = time.perf_counter()
    outputs = net.forward(net.getUnconnectedOutLayersNames())
    elapsed_ms = (time.perf_counter() - start) * 1000
    shapes = ", ".join(str(output.shape) for output in outputs)
    return (f"ONNX test completed at {size} × {size} in {elapsed_ms:.1f} ms. "
            f"OpenCV {cv2.__version__}; zero float32 input {tensor.shape}; "
            f"output shapes {shapes}; model SHA-256 {digest}.")
