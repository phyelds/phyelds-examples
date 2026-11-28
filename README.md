<div align="center">

# Phyelds Examples

Runnable examples of [phyelds](https://github.com/phyelds/phyelds), the pythonic
aggregate computing toolkit: write one program for the whole network, watch
collective behaviour emerge.

[![Docs](https://img.shields.io/badge/docs-phyelds.github.io-blue.svg)](https://phyelds.github.io/phyelds/)
[![PyPI version](https://img.shields.io/pypi/v/phyelds.svg)](https://pypi.org/project/phyelds/)
[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/phyelds/phyelds-examples/blob/main/binder/phyelds-example.ipynb)
[![Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/phyelds/phyelds-examples/HEAD?labpath=binder%2Fphyelds-example.ipynb)

</div>

| Channel | Self-organising coordination regions | Vicsek flocking (VMAS) |
|:---:|:---:|:---:|
| ![A band of devices grows from the source to the target](assets/channel.gif) | ![The network splits into areas around elected leaders](assets/scr.gif) | ![20 robots align their headings and fly away as one flock](assets/vicsek.gif) |
| [`src/channel.py`](src/channel.py) | [`src/scr.py`](src/scr.py) | [`src/VicsekFlocking.py`](src/VicsekFlocking.py) |

![The same gradient on 5,000 devices: phyelds-gpu settles it before the plain runtime has done a handful of rounds](assets/gpu.gif)

The same gradient, in real time on a CPU: phyelds one device at a time, phyelds-gpu all at
once ([`src/gpu_speedup.py`](src/gpu_speedup.py)).

## The examples

| Example | What it shows | Building blocks |
|---|---|---|
| [`counter.py`](src/counter.py) | Every device counts its own rounds: the smallest stateful program | `remember` |
| [`channel.py`](src/channel.py) | The devices between a source and a target form a band, the shortest path between them | `distance_to`, `collect_or` |
| [`scr.py`](src/scr.py) | The network splits into areas, each with an elected leader, and every device learns the size of its area | `elect_leaders`, `count_nodes`, `broadcast` |
| [`VicsekFlocking.py`](src/VicsekFlocking.py) | 20 robots align their headings with their neighbours (Vicsek model) in the [VMAS](https://github.com/proroklab/VectorizedMultiAgentSimulator) physics simulator | `neighbors`, `phyelds.vmas` |
| [`gpu_speedup.py`](src/gpu_speedup.py) | The same gradient on 1,000 and 10,000 devices, run one device at a time and then all at once as PyTorch tensors with [phyelds-gpu](https://phyelds.github.io/phyelds/integration/gpu/): same results, about 25–60× faster even on a CPU (optional, see below) | `distance_to`, `phyelds.gpu` |

The whole channel is one function, run by every device:

```python
@aggregate
def channel() -> float:
    distances = neighbors_distances()
    target_distance = distance_to(sense("target"), distances)
    nodes_in_path = collect_or(target_distance, sense("source"))
    distance_from_path = distance_to(nodes_in_path, distances)
    return 1.0 if distance_from_path < CHANNEL_WIDTH else 0.0
```

## Try it without installing anything

Open the notebook in [Colab](https://colab.research.google.com/github/phyelds/phyelds-examples/blob/main/binder/phyelds-example.ipynb)
or [Binder](https://mybinder.org/v2/gh/phyelds/phyelds-examples/HEAD?labpath=binder%2Fphyelds-example.ipynb):
Binder builds a Python 3.13 environment with `phyelds-simulator[jupyter]` 10.x.
The notebook also installs this dependency when opened in Colab, then runs the
channel, drawing the network live.

## Run them locally

The examples need Python 3.12 or 3.13 and [Poetry](https://python-poetry.org/):

```bash
poetry install
poetry run python src/counter.py
poetry run python src/channel.py
poetry run python src/scr.py
poetry run python src/VicsekFlocking.py   # VMAS: installs PyTorch, renders with pyglet
```

The GPU example needs phyelds-gpu, an optional group, as it installs PyTorch; it runs on
the GPU if PyTorch sees one, otherwise on the CPU:

```bash
poetry install --with gpu
poetry run python src/gpu_speedup.py
```

On a CPU it prints something like:

```text
 devices |  plain (dev-rounds/s) |  batch (dev-rounds/s) | speedup
    1000 |                68,232 |             1,729,812 |     25x
   10000 |                62,729 |             3,645,410 |     58x
```

The VMAS example renders through pyglet, so it needs a display (or a virtual one,
such as `xvfb-run`).

The examples require phyelds 10.0 or newer (below 11.0), installed from PyPI.

Vicsek flocking reads `agent.sense()` and sends `action.send(...)` through the
typed objects shared with the VMAS host. Each robot sends an action every round,
before the next physics step.

To check the examples without rendering (the GPU one only with the `gpu` group installed):

```bash
PYTHONPATH=src poetry run python -m unittest discover -s tests -v
```

`counter`, `channel` and `scr` save an `.mp4` video (it needs
[ffmpeg](https://ffmpeg.org/)) and `channel` and `scr` also a PDF of the last frame,
styled for papers by [`CustomRenderMonitor`](src/CustomRenderMonitor.py). The
Vicsek example saves `vicsek.gif` and one PDF per frame.

To regenerate the animations at the top of this page:

```bash
poetry run python src/readme_gifs.py
```

## Learn more

- [Tutorial](https://phyelds.github.io/phyelds/tutorial/): the gradient, step by step.
- [Simulator](https://phyelds.github.io/phyelds/simulator/): deployments, neighbourhoods and rendering.
- [Case study: VMAS](https://phyelds.github.io/phyelds/integration/vmas/): how
  `phyelds.vmas` drives the robots of the Vicsek example.
