#!/bin/sh
# Installs the packages, the word list the planner reads with, and the cast voice model. Run it inside a Python environment.
set -e
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt
python3 - <<'PY'
import hashlib, io, tarfile, urllib.request, zipfile
from pathlib import Path
def fetch(url, sha):
    data = urllib.request.urlopen(url, timeout=600).read()
    if hashlib.sha256(data).hexdigest() != sha: raise SystemExit(f"{url} is not the file this was tested with")
    return data
words = Path("paperlight/nltk_data/corpora")
if not (words / "wordnet/index.noun").is_file():
    words.mkdir(parents=True, exist_ok=True)
    zipfile.ZipFile(io.BytesIO(fetch("https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip", "cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59"))).extractall(words)
model = Path("paperlight/speaker/model")
if not (model / "english.onnx").is_file():
    model.mkdir(parents=True, exist_ok=True)
    with tarfile.open(fileobj=io.BytesIO(fetch("https://codeload.github.com/thewh1teagle/pocket-tts-onnx/tar.gz/9860fc0fe0ee5ffb13a4bae2fb99e9bd913acbe5", "436bb4109ebba87d36478e476540d2159341ccd47029b6748abe22f1ee1aaa61"))) as tar:
        for m in tar.getmembers():
            m.name = m.name.partition("/")[2]
            if m.name: tar.extract(m, model, filter="data")
    (model / "english.onnx").write_bytes(fetch("https://github.com/thewh1teagle/pocket-tts-onnx/releases/download/models-v1.0/pocket-tts-english.onnx", "b157f4a949477df83f9d0a141d5bc68de7aa2a6c9dfd3dcdc49c0642e6a66e4c"))
PY
echo ready
