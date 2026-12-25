"""Check worst-value selection, circular layout, bounded histories and PV input."""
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
Readings good() {
  Readings r;
  for (auto &v : r) v = {"metric", "unit", 1, 0, false};
  return r;
}
int main(int argc, char **argv) {
  assert(argc == 2);
  const std::string mode(argv[1]);
  if (mode == "selection") {
    // All 6^7 combinations, including native PM1/PM4 focus.
    for (int encoded = 0; encoded < 279936; ++encoded) {
      auto r = good();
      int remaining = encoded, maximum = 0;
      bool missing = false;
      for (auto &v : r) {
        v.level = remaining % 6 - 1; remaining /= 6;
        maximum = std::max(maximum, v.level);
        missing |= v.level < 0;
      }
      auto actual = select_worst(r, false);
      assert(actual.all_good == (maximum == 0 && !missing));
      assert(actual.level == (maximum > 0 ? maximum : missing ? -1 : 0));
      if (!actual.all_good) assert(actual.index >= 0 && actual.index < METRIC_COUNT);
      if (maximum > 0) assert(r[actual.index].level == maximum);
      auto warming = select_worst(r, true);
      assert(warming.warmup && !warming.all_good && warming.index == -1);
      for (int previous = 0; previous < METRIC_COUNT; ++previous) {
        auto stable = select_worst(r, false, previous);
        if (maximum > 0 && r[previous].level == maximum) assert(stable.index == previous);
      }
    }
    auto r = good();
    r[CO2].value = NAN;
    auto actual = select_worst(r, false);
    assert(!actual.all_good && actual.index == CO2 && actual.level == -1);
    r[VOC].level = 2;
    actual = select_worst(r, false);
    assert(actual.index == VOC && actual.level == 2);
  } else if (mode == "ring") {
    for (int metric = 0; metric < METRIC_COUNT; ++metric) {
      auto r = good(); r[metric].level = 3;
      bool found = false;
      for (size_t arc = 0; arc < RING_COUNT; ++arc) found |= ring_metric(r, arc, metric) == metric;
      assert(found);
    }
    auto r = good(); r[PM25].level = r[PM1].level = 2;
    assert(ring_metric(r, 0, PM1) == PM1);
    assert(ring_metric(r, 0, PM25) == PM25);
    r = good(); r[PM4].level = -1;
    assert(ring_metric(r, 4) == PM4);
    r[PM10].level = 2;
    assert(ring_metric(r, 4) == PM10);
    for (auto layout : RING_LAYOUT) {
      assert(layout.middle >= 0 && layout.middle < 360);
      auto rect = layout.label;
      for (int x : {rect.x, rect.x + rect.width})
        for (int y : {rect.y, rect.y + rect.height})
          assert((x-240)*(x-240)+(y-240)*(y-240) < 238*238);
    }
    for (auto rect : {AIR_CHART, PV_CHART, BATTERY_BODY})
      for (int x : {rect.x, rect.x + rect.width})
        for (int y : {rect.y, rect.y + rect.height})
          assert((x-240)*(x-240)+(y-240)*(y-240) < 215*215);
    assert(ARC_RADIUS < 238);
  } else if (mode == "history") {
    AirHistory h;
    for (auto v : h.samples(0)) assert(std::isnan(v));
    h.record(120000, 10); h.record(180000, 20); h.record(360000, 30);
    auto values = h.samples(360000);
    assert(values[56] == 10 && values[57] == 20 && values[60] == 30);
    assert(std::isnan(values[58]) && std::isnan(values[59]));
    h.record(360001, 31);
    assert(h.samples(360001).back() == 31);
    h.record(360002, NAN);
    assert(std::isnan(h.samples(360002).back()));
    for (auto v : h.samples(360000 + 62 * 60000)) assert(std::isnan(v));
    const uint64_t late = (1ULL << 32) + 360000;
    h.record(late, 42);
    assert(h.samples(late).back() == 42);
  } else if (mode == "battery") {
    Battery b;
    assert(std::isnan(b.percent(0)));
    b.receive(100, 0, true); assert(b.percent(100) == 0);
    b.receive(1000, 100, true); assert(b.percent(181000) == 100);
    assert(std::isnan(b.percent(181001)));
    for (float invalid : {-1.f, 100.1f, NAN, INFINITY}) {
      b.receive(200000, invalid, true);
      assert(std::isnan(b.percent(200000)));
    }
    b.receive(200000, 70, true);
    b.receive(300000, 72, true);
    assert(b.percent(300000) == 72);
    assert(b.history.samples(300000)[71] == 70 && b.history.samples(300000)[72] == 72);
    b.receive(310000, 0, false); assert(std::isnan(b.percent(310000)));
  } else if (mode == "plot") {
    std::array<float, 5> a{NAN, 1, 2, NAN, 3};
    auto p = scaled_plot(a, 5);
    assert(std::isnan(p[0]) && std::isnan(p[3]) && p[1] < p[2] && p[2] < p[4]);
    for (auto v : p) assert(std::isnan(v) || (v >= 0 && v <= 1));
    std::array<float, 3> percent{0, 72, 100};
    auto s = scaled_plot(percent, 100, true);
    assert(s[0] == 0 && std::fabs(s[1] - .72f) < .001f && s[2] == 1);
    std::array<float, 2> flat{500,500};
    for (auto v : scaled_plot(flat,100)) assert(std::fabs(v-.5f) < .001f);
  } else if (mode == "native") {
    auto r = good();
    const auto thresholds = AirDot::indoor_status_thresholds(AirDot::AirQualityMetric::CO2);
    for (float ppm : {599.f,600.f,999.f,1000.f,1499.f,1500.f,2499.f,2500.f,NAN}) {
      const float clean = AirDot::sanitized_air_quality_metric_value(AirDot::AirQualityMetric::CO2,ppm);
      const int level = AirDot::threshold_level(clean,thresholds);
      r[CO2] = {"CO2","ppm",clean,level,false};
      auto selection = select_worst(r,false);
      assert(selection.all_good == (level == 0));
      assert(AirDot::air_quality_alert_active(level) == (ppm >= 2500));
    }
  } else if (mode == "format") {
    char value[24];
    auto expect = [&](float raw,int level,bool pm,const char *text){
      format_value({"metric","unit",raw,level,pm},value,sizeof(value));
      assert(std::strcmp(value,text)==0);
    };
    expect(5.14f,1,true,"5.1"); expect(99.96f,3,true,"100");
    expect(5000,4,true,"5000"); expect(10000,4,false,"10000");
    expect(NAN,-1,false,"--"); expect(INFINITY,4,true,"--");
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
            '-Wno-missing-field-initializers', '-fsanitize=address,undefined',
            '-fno-omit-frame-pointer', '-no-pie', '-I', str(ROOT),
            str(directory / 'indoor.cpp'), '-o', str(cls.binary)], capture_output=True, text=True)
        if result.returncode:
            cls.temp.cleanup()
            raise AssertionError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_case(self, mode):
        result = subprocess.run([str(self.binary), mode], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_all_levels_prioritize_worst_and_keep_equal_severities_stable(self): self.run_case('selection')
    def test_all_native_metrics_reach_a_visible_named_ring_segment(self): self.run_case('ring')
    def test_history_preserves_real_time_gaps_and_stays_bounded(self): self.run_case('history')
    def test_battery_validates_zero_full_missing_and_expired_values(self): self.run_case('battery')
    def test_plot_scaling_preserves_gaps_and_percent_scale(self): self.run_case('plot')
    def test_native_thresholds_keep_yellow_focus_and_critical_sound_separate(self): self.run_case('native')
    def test_numbers_keep_useful_precision_without_fake_missing_zeros(self): self.run_case('format')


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

    def test_pv_is_explicitly_optional_persistent_and_only_a_display_input(self):
        controls = yaml.safe_load((ROOT / 'packages/integrations/display_controls.yaml').read_text())
        switch = next(x for x in controls['switch'] if x.get('id') == 'ha_pv_battery_display')
        self.assertEqual(switch['restore_mode'], 'RESTORE_DEFAULT_OFF')
        api = yaml.safe_load((ROOT / 'packages/core/api.yaml').read_text())
        actions = {a['action']: a for a in api['api']['actions']}
        self.assertEqual(set(actions), {'show_display_alert', 'show_snapshot_alert',
            'clear_snapshot_alert', 'clear_display_alert', 'update_pv_battery'})
        self.assertEqual(actions['update_pv_battery']['variables'],
                         {'state_of_charge': 'float', 'available': 'bool'})
