"""Exercise the actual scene renderer with bounded, instrumented draw calls."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class IndoorSceneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which('g++'):
            raise unittest.SkipTest('C++ compiler unavailable')
        cls.temp = tempfile.TemporaryDirectory()
        cls.binary = Path(cls.temp.name) / 'scene'
        result = subprocess.run(['g++', '-std=c++17', '-fsanitize=address,undefined',
            '-fno-omit-frame-pointer', '-no-pie', '-I', str(ROOT / 'tests/stubs/indoor'),
            '-I', str(ROOT), str(ROOT / 'tests/indoor_scene_host.cpp'), '-o', str(cls.binary)],
            capture_output=True, text=True)
        if result.returncode:
            cls.temp.cleanup()
            raise AssertionError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_case(self, mode):
        result = subprocess.run([str(self.binary), mode], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_equal_frames_with_missing_values_do_not_repaint_or_grow_callbacks(self): self.run_case('cache')
    def test_all_modes_keep_all_five_outer_status_segments(self): self.run_case('ring')
    def test_worst_value_and_chart_take_priority_over_pv(self): self.run_case('priority')
    def test_battery_icon_distinguishes_empty_full_and_missing(self): self.run_case('battery')
    def test_all_scene_primitives_stay_inside_display_bounds(self): self.run_case('bounds')
