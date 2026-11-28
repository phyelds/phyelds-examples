"""
Regenerate the animations shown in the README, from the same simulations as the
examples:

    poetry install --with gpu   # once: the race of the GPU example needs phyelds-gpu
    poetry run python src/readme_gifs.py
"""
import bisect
import time
from collections.abc import Callable
from pathlib import Path

import matplotlib.pyplot as plt
import torch
from PIL import Image, ImageSequence
from phyelds.gpu import BatchSynchronousRuntime, radius_topology
from phyelds.simulator import Simulator
from phyelds.simulator.effects import DrawEdges, DrawNodes, RenderConfig, RenderMode
from phyelds.simulator.render import RenderMonitor
from phyelds.vm.synchronous import SynchronousRuntime

import channel
import gpu_speedup
import scr
import VicsekFlocking
from VMASRenderMonitor import VMASRenderMonitor

ASSETS = Path(__file__).resolve().parent.parent / "assets"
FRAME_MILLISECONDS = 120  # playback speed of every GIF, whatever the simulated time
VMAS_SIZE = 320  # side in pixels of the VMAS animation, rendered at 700
GPU_DEVICES = 5_000  # enough for the plain runtime to take seconds
GPU_ROUNDS = 110  # the gradient settles in about 100 rounds, from a corner of this cloud
VMAS_COLORS = 32  # VMAS draws a fine grid that compresses badly: a small palette keeps the GIF light


def record(simulator: Simulator, name: str, dt: float, duration: float, **draw_nodes) -> None:
    """
    Run ``simulator`` for ``duration`` and save one frame every ``dt`` to ``assets/<name>``.
    The ``draw_nodes`` options (e.g. ``cmap``, ``vmin``) go to ``DrawNodes``.
    """
    path = ASSETS / name
    RenderMonitor(
        simulator,
        RenderConfig(
            effects=[DrawEdges(alpha=0.3), DrawNodes(color_from="result", **draw_nodes)],
            mode=RenderMode.SAVE,
            save_as=str(path),
            dt=dt,
            show_axis=False,
        ),
    )
    simulator.run(duration)
    path.with_suffix(".png").unlink()  # RenderMonitor also saves the last frame
    _set_speed(path)


class _ReadmeVmasMonitor(VMASRenderMonitor):
    """Grab the frames like VMASRenderMonitor, but save only a small GIF, every other frame."""

    def on_finish(self):
        frames = [_shrink(Image.fromarray(frame)) for frame in self.frames[::2]]
        _save_gif(Path(self.config.save_as), frames)


def _shrink(frame: Image.Image) -> Image.Image:
    """Resize a VMAS frame to VMAS_SIZE and reduce it to VMAS_COLORS colours."""
    small = frame.resize((VMAS_SIZE, VMAS_SIZE), Image.Resampling.LANCZOS)
    return small.quantize(colors=VMAS_COLORS, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def record_vicsek(name: str) -> None:
    """Run the Vicsek flock and save it to ``assets/<name>``."""
    torch.manual_seed(42)
    simulator = VicsekFlocking.build_simulator()
    _ReadmeVmasMonitor(simulator, RenderConfig(save_as=str(ASSETS / name), dt=VicsekFlocking.STEP))
    simulator.run(VicsekFlocking.DURATION)


def record_gpu_race(name: str) -> None:
    """
    Run the same gradient with both runtimes, timing each round, and save to ``assets/<name>``
    what each one has computed at the same instants: one frame every FRAME_MILLISECONDS of
    real time, so the GIF plays at the speed of this machine.
    """
    positions = gpu_speedup.cloud(GPU_DEVICES, seed=1)
    topology = radius_topology(positions, 1.0)
    source = torch.arange(GPU_DEVICES) == int(positions.norm(dim=1).argmin())  # the device at a corner
    plain = SynchronousRuntime(gpu_speedup.gradient)
    neighbors = topology.to_neighbors()
    sensors = {device: {"source": flag} for device, flag in enumerate(source.tolist())}
    plain_rounds = _timed(lambda: list(plain.run_round(sensors, neighbors).values()))
    batch = BatchSynchronousRuntime(gpu_speedup.gradient, topology)
    batch.run_round({"source": source})  # warm up torch, then start again
    batch.reset()
    batch_rounds = _timed(lambda: batch.run_round({"source": source}).tolist())
    frames = []
    seconds = FRAME_MILLISECONDS / 1000
    for frame in range(int(plain_rounds[-1][0] / seconds) + 10):  # hold the end for a second
        now = frame * seconds
        panels = [("phyelds", plain_rounds, "one device at a time"), ("phyelds-gpu", batch_rounds, "all at once")]
        frames.append(_race_frame(positions, now, panels))
    _save_gif(ASSETS / name, frames)


def _timed(run_round: Callable[[], list[float]]) -> list[tuple[float, list[float]]]:
    """GPU_ROUNDS rounds of ``run_round``: the seconds since the start at the end of each, and its distances."""
    rounds = []
    start = time.perf_counter()
    for _ in range(GPU_ROUNDS):
        distances = run_round()
        rounds.append((time.perf_counter() - start, distances))
    return rounds


def _race_frame(positions: torch.Tensor, now: float, panels: list) -> Image.Image:
    """Both runtimes side by side, each with the distances of its last round done by ``now``."""
    farthest = max(distance for distance in panels[0][1][-1][1] if distance != float("inf"))
    figure, axes = plt.subplots(1, len(panels), figsize=(8, 4.2), dpi=80)
    figure.subplots_adjust(left=0.02, right=0.98, bottom=0.02, top=0.82, wspace=0.08)
    for axis, (title, rounds, how) in zip(axes, panels):
        done = bisect.bisect_right([end for end, _ in rounds], now)
        distances = rounds[done - 1][1] if done else [float("inf")] * len(positions)
        finite = torch.tensor(distances).isfinite()
        axis.scatter(*positions[~finite].T, s=2, color="lightgray")
        axis.scatter(*positions[finite].T, s=2, c=torch.tensor(distances)[finite], cmap="plasma", vmin=0, vmax=farthest)
        axis.set_title(f"{title}: {how}\nround {done} of {len(rounds)}", fontsize=11)
        axis.set_aspect("equal")
        axis.axis("off")
    figure.suptitle(f"{len(positions):,} devices, t = {now:.1f} s", fontsize=12)
    figure.canvas.draw()
    image = Image.frombuffer("RGBA", figure.canvas.get_width_height(), figure.canvas.buffer_rgba()).convert("RGB")
    plt.close(figure)
    return image.quantize(colors=64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def _set_speed(path: Path) -> None:
    """Replay the GIF at FRAME_MILLISECONDS per frame."""
    with Image.open(path) as gif:
        frames = [frame.copy() for frame in ImageSequence.Iterator(gif)]
    _save_gif(path, frames)


def _save_gif(path: Path, frames: list[Image.Image]) -> None:
    """Save ``frames`` as a GIF at FRAME_MILLISECONDS per frame, looping forever."""
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=FRAME_MILLISECONDS, loop=0)


def main() -> None:
    """Regenerate every animation used by the README."""
    ASSETS.mkdir(exist_ok=True)
    record(channel.build_simulator(), "channel.gif", dt=0.1, duration=5.0, cmap="plasma", vmin=0.0, vmax=1.0)
    record(scr.build_simulator(), "scr.gif", dt=1.0, duration=50.0, cmap="plasma")
    record_vicsek("vicsek.gif")
    record_gpu_race("gpu.gif")


if __name__ == "__main__":
    main()
