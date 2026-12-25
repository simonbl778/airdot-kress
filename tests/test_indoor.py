"""Exercise the Indoor selection, real thresholds and round-screen geometry."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]

SOURCE = r'''
#include "includes/airdot/ui/indoor_model.h"
#include "includes/airdot/air_quality/classification.h"
#include <cassert>
#include <cstring>
#include <string>
using namespace AirDot::indoor;

int main(int argc, char **argv) {
  assert(argc == 2);
  std::string mode(argv[1]);
  if (mode == "selection") {
    // Every combination of unknown/good/moderate/poor/unhealthy/critical.
    for (int encoded = 0; encoded < 7776; ++encoded) {
      int remaining = encoded;
      std::array<Reading, 5> inputs{};
      size_t expected_count = 0;
      for (size_t i = 0; i < inputs.size(); ++i) {
        int level = remaining % 6 - 1;
        remaining /= 6;
        inputs[i] = {"metric", "ppm", static_cast<float>(i), level, false};
        expected_count += level != 0;
      }
      auto actual = select_attention(inputs, false);
      assert(actual.count == expected_count);
      assert(select_attention(inputs, true).count == 0);
      for (size_t i = 0; i < actual.count; ++i) {
        const auto &r = actual.readings[i];
        assert(r.level != 0);
        assert(inputs.at(static_cast<size_t>(r.value)).level == r.level);
        if (i) {
          const auto &previous = actual.readings[i - 1];
          assert(previous.level >= r.level);
          if (previous.level == r.level) assert(previous.value < r.value);
        }
      }
    }
  } else if (mode == "round_geometry") {
    for (size_t count = 1; count <= METRIC_COUNT; ++count) {
      auto bounds = attention_bounds(count);
      for (size_t i = 0; i < count; ++i) {
        auto rect = slot(i, count);
        assert(rect.x >= 0 && rect.y >= 0);
        assert(rect.x + rect.width <= bounds.width);
        assert(rect.y + rect.height <= bounds.height);
        for (int x : {rect.x, rect.x + rect.width}) {
          for (int y : {rect.y, rect.y + rect.height}) {
            int dx = bounds.x + x - 240, dy = bounds.y + y - 240;
            assert(dx * dx + dy * dy < 238 * 238);
          }
        }
        for (size_t j = 0; j < i; ++j) {
          auto other = slot(j, count);
          assert(rect.x >= other.x + other.width || other.x >= rect.x + rect.width ||
                 rect.y >= other.y + other.height || other.y >= rect.y + rect.height);
        }
      }
    }
  } else if (mode == "format") {
    char value[24];
    auto expect = [&](float raw, int level, bool pm, const char *text) {
      format_value({"metric", "unit", raw, level, pm}, value, sizeof(value));
      assert(std::strcmp(value, text) == 0);
    };
    expect(5.14f, 1, true, "5.1");
    expect(99.9f, 3, true, "99.9");
    expect(99.96f, 3, true, "100");
    expect(5000, 4, true, "5000");
    expect(10000, 4, false, "10000");
    expect(NAN, -1, false, "--");
    expect(INFINITY, 4, true, "--");
    expect(0, -1, false, "--");
    char short_value[3];
    format_value({"CO2", "ppm", 10000, 4, false}, short_value, sizeof(short_value));
    assert(short_value[2] == '\0');
  } else if (mode == "native_thresholds") {
    using namespace AirDot;
    const auto thresholds = indoor_status_thresholds(AirQualityMetric::CO2);
    for (float ppm : {599.f, 600.f, 999.f, 1000.f, 1499.f, 1500.f, 2499.f, 2500.f, NAN}) {
      std::array<Reading, 5> inputs{};
      for (auto &r : inputs) r = {"CO2", "ppm", 500, 0, false};
      const auto clean = sanitized_air_quality_metric_value(AirQualityMetric::CO2, ppm);
      const int level = threshold_level(clean, thresholds);
      inputs[0] = {"CO2", "ppm", clean, level, false};
      auto actual = select_attention(inputs, false);
      assert(actual.count == (level == 0 ? 0 : 1));
      if (actual.count) assert(actual.readings[0].level == level);
      // Showing yellow on the summary does not produce a focus or sound alert.
      assert(air_quality_alert_active(level) == (ppm >= 2500));
    }
  } else return 1;
}
'''


class IndoorModelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which('g++'):
            raise unittest.SkipTest('C++ compiler unavailable')
        cls.temp = tempfile.TemporaryDirectory()
        directory = Path(cls.temp.name)
        (directory / 'indoor.cpp').write_text(SOURCE)
        cls.binary = directory / 'indoor'
        result = subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror',
            '-Wno-missing-field-initializers',  # Upstream deliberately uses zero-init {}.
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', '-no-pie',
            '-I', str(ROOT), str(directory / 'indoor.cpp'), '-o', str(cls.binary)],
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

    def test_all_levels_hide_only_green_keep_unknown_and_prioritize_worst(self):
        self.run_case('selection')

    def test_all_visible_rows_fit_round_display_without_overlap(self):
        self.run_case('round_geometry')

    def test_numbers_keep_useful_precision_and_missing_values_are_neutral(self):
        self.run_case('format')

    def test_real_native_thresholds_keep_summary_and_sound_separate(self):
        self.run_case('native_thresholds')


class IndoorLanguageTests(unittest.TestCase):
    def test_summary_fonts_cover_all_existing_translations(self):
        fonts = {f['id']: f for f in yaml.safe_load((ROOT / 'packages/ui/fonts.yaml').read_text())['font']}
        for path in (ROOT / 'i18n').glob('*.yaml'):
            language = yaml.safe_load(path.read_text())
            texts = [('header', language['connection']['indoor'])]
            for entry in language['air_quality'].values():
                texts.extend([('status', entry['status']), ('action', entry['action'])])
            for role, value in texts:
                supported = set(fonts['ui_font_summary_' + role]['glyphs'])
                self.assertFalse(set(value) - supported, (path.name, role, value, set(value) - supported))
