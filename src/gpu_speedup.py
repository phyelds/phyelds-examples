"""
GPU speedup: the same gradient, on the same devices, run by phyelds' plain ``SynchronousRuntime``
(one device at a time, in Python) and by ``BatchSynchronousRuntime`` of phyelds-gpu (all the devices
at once, as PyTorch tensors, on the GPU if there is one, otherwise on the CPU). Both compute the
same distances; the batch runtime is one or two orders of magnitude faster.

phyelds-gpu is optional:

    poetry install --with gpu
    poetry run python src/gpu_speedup.py
"""
import math
import time

import torch

from phyelds.calculus import aggregate
from phyelds.gpu import BatchSynchronousRuntime, GraphTopology, radius_topology
from phyelds.libraries.device import sense
from phyelds.libraries.spreading import distance_to
from phyelds.vm.synchronous import SynchronousRuntime

ROUNDS = 30
SIZES = (1_000, 10_000)
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


@aggregate
def gradient() -> float:
    """The hop distance of this device from the source."""
    return distance_to(sense("source"))


def world(count: int, seed: int, device: str = "cpu") -> tuple[GraphTopology, torch.Tensor]:
    """A random cloud of ``count`` devices with about 8 neighbors each, device 0 the source.

    Args:
        count: The number of devices.
        seed: The seed of the positions.
        device: The torch device holding the tensors.

    Returns:
        The graph of the devices, and the ``source`` sensor, one row per device.
    """
    return radius_topology(cloud(count, seed, device), 1.0), torch.arange(count, device=device) == 0


def cloud(count: int, seed: int, device: str = "cpu") -> torch.Tensor:
    """The positions of ``count`` random devices, dense enough for about 8 neighbors within 1."""
    generator = torch.Generator(device=device).manual_seed(seed)
    side = math.sqrt(count / 2.5)
    return torch.rand(count, 2, dtype=torch.float64, device=device, generator=generator) * side


def run_plain(topology: GraphTopology, source: torch.Tensor, rounds: int) -> list[float]:
    """The distance of each device after ``rounds`` rounds of ``SynchronousRuntime``."""
    runtime = SynchronousRuntime(gradient)
    neighbors = topology.to_neighbors()
    sensors = {device: {"source": flag} for device, flag in enumerate(source.tolist())}
    for _ in range(rounds):
        distances = runtime.run_round(sensors, neighbors)
    return [distances[device] for device in range(len(sensors))]


def run_batch(topology: GraphTopology, source: torch.Tensor, rounds: int) -> list[float]:
    """The distance of each device after ``rounds`` rounds of ``BatchSynchronousRuntime``."""
    runtime = BatchSynchronousRuntime(gradient, topology)
    for _ in range(rounds):
        distances = runtime.run_round({"source": source})
    return distances.tolist()


def device_rounds_per_second(run, topology: GraphTopology, source: torch.Tensor) -> float:
    """How many device-rounds per second ``run`` executes on this world."""
    start = time.perf_counter()
    run(topology, source, ROUNDS)  # tolist() waits for the GPU, so the time is complete
    return topology.num_devices * ROUNDS / (time.perf_counter() - start)


def main() -> None:
    """Time both runtimes on growing worlds and print how much faster the batch one is."""
    print(f"{ROUNDS} rounds of a gradient; batch runtime on {DEVICE}")
    print(f"{'devices':>8} | {'plain (dev-rounds/s)':>21} | {'batch (dev-rounds/s)':>21} | speedup")
    run_batch(*world(100, seed=0, device=DEVICE), rounds=2)  # warm up torch before timing
    for count in SIZES:
        plain = device_rounds_per_second(run_plain, *world(count, seed=0))
        batch = device_rounds_per_second(run_batch, *world(count, seed=0, device=DEVICE))
        print(f"{count:>8} | {plain:>21,.0f} | {batch:>21,.0f} | {batch / plain:>6.0f}x")


if __name__ == "__main__":
    main()
