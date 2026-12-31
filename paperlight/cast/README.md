# Drawing people for the library

Draws a person on this machine with an open model, cuts out the limbs that act, and turns them about their joints. Nothing is paid for.

1. **Set up once.** Needs cmake, a C++ compiler, about 7 GB of disk and `../requirements.txt`.

       git clone --recursive https://github.com/leejet/stable-diffusion.cpp sd && cd sd
       git checkout 400a53052b71177602590abfb33f8a39829d7d0a && git submodule update --init --recursive
       cmake -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build -j

   Put these in one folder outside the repository, with `sd/build/bin/sd-cli`:

   | File | From Hugging Face |
   | --- | --- |
   | `flux-2-klein-4b-Q4_0.gguf` | `unsloth/FLUX.2-klein-4B-GGUF` |
   | `Qwen3-4B-Q8_0.gguf` | `unsloth/Qwen3-4B-GGUF` |
   | `vae.safetensors` | `black-forest-labs/FLUX.2-klein-4B`, `vae/diffusion_pytorch_model.safetensors` |

2. **Draw.** Add `"name": ["who and what they are doing", seed]` to `jobs.json`, then `python draw.py FOLDER`. A picture takes 4 to 7 minutes on 8 cores and lands in `drawn/`. Look at it: count the hands, and check that it resembles nobody real.
3. **Rig.** Add a function to `people.py`. A limb is `(polygon, joint, parent, radius kept round the joint, layer)` in pixels of the drawing; a layer is `over` or `under` the body, or `page` when it lies on something. Draw polygons wide of the outline, or slivers stay behind. A position gives each limb degrees, or `(degrees, dx, dy, scale)`; `bend` tilts a head or torso without cutting it. Pass `patch` to `rig` to copy what was hidden under a limb from beside it. `load(..., True)` removes a pale rim round the figure.
4. **Look.** `python people.py NAME` writes every position side by side. Fix stray marks and open seams.
5. **Put it in the library.** Add its line to `put.py`, then `python put.py NAME`. Say only what the picture really shows in `does`: the planner picks on those words.

Asking the model to redraw someone in a new position does not work: it left the old hands in place and added two more.
