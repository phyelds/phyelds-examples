"""The batch runtime of phyelds-gpu computes what the plain runtime computes, device by device."""

import importlib.util
import unittest

GPU_INSTALLED = importlib.util.find_spec("phyelds.gpu") is not None


@unittest.skipUnless(GPU_INSTALLED, "phyelds-gpu is optional: poetry install --with gpu")
class GpuSpeedupTest(unittest.TestCase):
    """Both runtimes run the same gradient on the same graph."""

    def test_runtimes_agree_on_every_distance_after_some_rounds(self) -> None:
        """After 20 rounds on 200 devices, each device has the same distance in both runtimes."""
        from gpu_speedup import run_batch, run_plain, world  # pylint: disable=import-outside-toplevel

        topology, sensors = world(200, seed=0)

        plain = run_plain(topology, sensors, rounds=20)
        batch = run_batch(topology, sensors, rounds=20)

        self.assertEqual(plain, batch)


if __name__ == "__main__":
    unittest.main()
