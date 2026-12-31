"""Draw every job in jobs.json that has no picture in drawn/ yet, on this machine, with nothing paid: python draw.py MODELS
{name: [who and what they are doing, seed, optional size]}. MODELS holds sd-cli and the three model files, see README.md."""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent; sys.path.insert(0, str(HERE.parent))
import art

M = Path(sys.argv[1])
for name, (who, seed, *size) in json.loads((HERE / "jobs.json").read_text()).items():
    out = HERE / "drawn" / f"{name}.png"
    if out.exists(): continue
    w, h = (size or ["640x832"])[0].split("x"); t = time.time()
    r = subprocess.run([M / "sd-cli", "--diffusion-model", M / "flux-2-klein-4b-Q4_0.gguf", "--vae", M / "vae.safetensors", "--llm", M / "Qwen3-4B-Q8_0.gguf", "-p", art.LOOK["engraving"] + who + "." + art.INK + art.ALONE,
                        "--cfg-scale", "1.0", "--sampling-method", "euler", "--steps", "4", "-W", w, "-H", h, "-s", str(seed), "-t", "8", "-o", out], capture_output=True, text=True)
    print(name, round(time.time() - t), "s", "done" if out.exists() else (r.stdout + r.stderr)[-800:], flush=True)
