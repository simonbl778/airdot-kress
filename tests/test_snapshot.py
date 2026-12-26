"""Compile the actual snapshot UI functions with instrumented LVGL/heap stubs."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]


def block(text, anchor):
    start = text.index(anchor)
    opening = text.index('{', start)
    depth = 1
    end = opening + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]


def actual_functions():
    source = (ROOT / 'includes/airdot/ui/snapshot_alert.h').read_text()
    image = source[source.index('struct SnapshotImage {'):source.index('struct SnapshotRequest {')]
    globals_ = source[source.index('inline std::atomic<int> &snapshot_task_state_()'):
                      source.index('inline SemaphoreHandle_t snapshot_mutex_()')]
    storage = source[source.index('inline SnapshotImage &pending_snapshot_()'):
                     source.index('inline bool snapshot_generation_current_(')]
    pending = block(source, 'inline void clear_pending_snapshot_()')
    ui = source[source.index('inline lv_obj_t *snapshot_image_from_container_('):source.index('\n#else')]
    return image + globals_ + storage + pending + ui


STUBS = r'''
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <string>
#include <unordered_set>

struct lv_image_dsc_t {
  struct { uint16_t w=0, h=0; } header;
  const uint8_t *data=nullptr;
};
struct lv_obj_t {
  lv_obj_t *child=nullptr;
  const lv_image_dsc_t *src=nullptr;
  bool hidden=false;
  uint16_t w=0, h=0;
};
constexpr int LV_OBJ_FLAG_HIDDEN=1, LV_IMAGE_ALIGN_CENTER=0;
lv_obj_t image_widget, container, screen;
int hide_calls=0, null_binds=0, cache_drops=0, invalidations=0;
bool lock_allowed=true, request_accepted=true;
const uint8_t *last_cache_pixels=nullptr;
std::unordered_set<void *> live;

lv_obj_t *lv_obj_get_child(lv_obj_t *p, int) { return p->child; }
void lv_obj_set_size(lv_obj_t *p,int w,int h) { p->w=w; p->h=h; }
void lv_obj_center(lv_obj_t *) {}
void lv_image_set_antialias(lv_obj_t *,bool) {}
void lv_image_set_inner_align(lv_obj_t *,int) {}
void lv_obj_add_flag(lv_obj_t *p,int) { p->hidden=true; ++hide_calls; }
void lv_obj_clear_flag(lv_obj_t *p,int) { p->hidden=false; }
void lv_image_cache_drop(const void *src) {
  auto *d=static_cast<const lv_image_dsc_t *>(src);
  assert(d && d->data && live.count(const_cast<uint8_t *>(d->data)));
  last_cache_pixels=d->data;
  ++cache_drops;
}
void lv_image_set_src(lv_obj_t *p,const void *src) {
  if(!src) ++null_binds;
  p->src=static_cast<const lv_image_dsc_t *>(src);
  if(p->src) assert(live.count(const_cast<uint8_t *>(p->src->data)));
}
void heap_caps_free(void *pixels) {
  // A buffer must not be released while LVGL still references it.
  assert(!image_widget.src || image_widget.src->data!=pixels);
  assert(live.erase(pixels)==1);
  std::free(pixels);
}
struct SnapshotLock { explicit SnapshotLock(uint32_t) {} bool locked() const { return lock_allowed; } };
struct Script { int stops=0,executes=0; void stop(){++stops;} void execute(){++executes;} };
Script ui_snapshot_restore_display_bandwidth, ui_hide_display_alert;
struct Panel { bool low=false; void set_low_bandwidth_mode(bool b){low=b;} } display_panel;
lv_obj_t *lv_screen_active(){return &screen;}
void lv_obj_invalidate(lv_obj_t *){++invalidations;}
#define id(x) x
namespace AirDot::snapshot_alert {
constexpr int SNAPSHOT_TASK_IDLE=0,SNAPSHOT_TASK_RUNNING=1,SNAPSHOT_TASK_SUCCESS=2,SNAPSHOT_TASK_FAILED=3;
constexpr int SNAPSHOT_DISPLAY_MAX_WIDTH=480,SNAPSHOT_DISPLAY_MAX_HEIGHT=480,SNAPSHOT_DEFAULT_DURATION_SECONDS=30;
bool start_snapshot_request(const std::string &,int,bool){return request_accepted;}
'''

CASES = r'''
using namespace AirDot::snapshot_alert;
uint16_t out_duration=0;
bool out_sound=false;

SnapshotImage make_frame(int width=480,int duration=100,bool sound=false){
  SnapshotImage frame;
  frame.pixels=static_cast<uint8_t *>(std::malloc(32));
  assert(frame.pixels);
  live.insert(frame.pixels);
  frame.dsc.data=frame.pixels;
  frame.dsc.header.w=width; frame.dsc.header.h=width;
  frame.duration_seconds=duration; frame.sound_enabled=sound;
  return frame;
}
void publish(SnapshotImage frame){
  pending_snapshot_()=frame;
  snapshot_task_state_().store(SNAPSHOT_TASK_SUCCESS);
}
void reset_counts(){hide_calls=null_binds=cache_drops=invalidations=0;last_cache_pixels=nullptr;}
void first(){
  container.child=&image_widget;
  container.hidden=true;
  publish(make_frame());
  assert(consume_snapshot_result(&container,out_duration,out_sound)==1);
  assert(!container.hidden && image_widget.src && out_duration==100 && !out_sound);
  assert(live.size()==1);
  reset_counts();
}
void finish(){
  lock_allowed=true;
  clear_active_snapshot(&container);
  assert(live.empty() && !image_widget.src && container.hidden);
}
void run(const std::string &name){
  first();
  auto *old=active_snapshot_().pixels;
  if(name=="running"){
    snapshot_task_state_().store(SNAPSHOT_TASK_RUNNING);
    assert(consume_snapshot_result(&container,out_duration,out_sound)==0);
    assert(active_snapshot_().pixels==old && !container.hidden && live.size()==1);
    assert(hide_calls==0 && null_binds==0);
  }else if(name=="swap"){
    publish(make_frame(320,73,true));
    auto *next=pending_snapshot_().pixels;
    assert(consume_snapshot_result(&container,out_duration,out_sound)==1);
    assert(active_snapshot_().pixels==next && image_widget.src->data==next);
    assert(image_widget.w==320 && image_widget.h==320);
    assert(last_cache_pixels==old && cache_drops==1);
    assert(live.size()==1 && !live.count(old));
    assert(!container.hidden && hide_calls==0 && null_binds==0);
    assert(out_duration==73 && out_sound);
  }else if(name=="failure"){
    pending_snapshot_()=make_frame();
    snapshot_task_state_().store(SNAPSHOT_TASK_FAILED);
    assert(consume_snapshot_result(&container,out_duration,out_sound)==-1);
    assert(active_snapshot_().pixels==old && !container.hidden && live.size()==1);
    assert(hide_calls==0 && null_binds==0 && snapshot_task_state_()==SNAPSHOT_TASK_IDLE);
  }else if(name=="empty"){
    snapshot_task_state_().store(SNAPSHOT_TASK_SUCCESS);
    assert(consume_snapshot_result(&container,out_duration,out_sound)==-1);
    assert(active_snapshot_().pixels==old && !container.hidden && live.size()==1);
    assert(hide_calls==0 && null_binds==0);
  }else if(name=="lock"){
    publish(make_frame());
    lock_allowed=false;
    assert(consume_snapshot_result(&container,out_duration,out_sound)==0);
    assert(active_snapshot_().pixels==old && !container.hidden && live.size()==2);
    lock_allowed=true;
    assert(consume_snapshot_result(&container,out_duration,out_sound)==1);
    assert(live.size()==1 && hide_calls==0 && null_binds==0);
  }else if(name=="clear"){
    pending_snapshot_()=make_frame();
    snapshot_task_state_().store(SNAPSHOT_TASK_RUNNING);
    const auto generation=snapshot_generation_().load();
    clear_active_snapshot(&container);
    assert(snapshot_generation_()!=generation && snapshot_task_state_()==SNAPSHOT_TASK_IDLE);
    assert(live.empty() && !image_widget.src && container.hidden);
    return;
  }else if(name=="repeat"){
    for(int i=0;i<100;i++){
      publish(make_frame(i%2?480:320));
      assert(live.size()==2);
      assert(consume_snapshot_result(&container,out_duration,out_sound)==1);
      assert(live.size()==1 && !container.hidden && hide_calls==0 && null_binds==0);
    }
  }else if(name=="api_rejected" || name=="api_refresh"){
    const std::string image_url="http://camera.invalid/snapshot.jpg";
    int duration_seconds=115;
    bool sound_enabled=false;
    request_accepted=name=="api_refresh";
    api_handler(image_url,duration_seconds,sound_enabled);
    assert(active_snapshot_().pixels==old && !container.hidden && live.size()==1);
    assert(hide_calls==0 && null_binds==0);
    assert(display_panel.low==request_accepted);
    assert(ui_snapshot_restore_display_bandwidth.stops==int(request_accepted));
  }else if(name=="error_handler"){
    error_handler();
    assert(ui_snapshot_restore_display_bandwidth.executes==1);
    assert(ui_hide_display_alert.executes==0);
    assert(active_snapshot_().pixels==old && !container.hidden);
  }else{assert(false);}
  finish();
}
int main(int argc,char **argv){assert(argc==2);run(argv[1]);std::cout<<argv[1]<<": OK\n";}
'''


@unittest.skipUnless(shutil.which('g++'), 'C++ compiler unavailable')
class SnapshotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        api = yaml.safe_load((ROOT / 'packages/core/api.yaml').read_text())
        action = next(a for a in api['api']['actions'] if a['action'] == 'show_snapshot_alert')
        body = action['then'][0]['if']['then'][0]['lambda']
        portal = (ROOT / 'packages/features/setup_portal.yaml').read_text()
        failure = block(portal, 'if (snapshot_result < 0)')
        failure_body = failure[failure.index('{') + 1:failure.rfind('}')]
        source = (STUBS + actual_functions() + '\n}\n'
            'void api_handler(std::string image_url,int duration_seconds,bool sound_enabled){\n' + body + '\n}\n'
            'void error_handler(){\n' + failure_body + '\n}\n' + CASES)
        cls.temp = tempfile.TemporaryDirectory()
        path = Path(cls.temp.name)
        (path / 'test.cpp').write_text(source)
        cls.binary = path / 'test'
        result = subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-g',
            '-fsanitize=address,undefined', '-fno-omit-frame-pointer', str(path / 'test.cpp'), '-o', str(cls.binary)],
            capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError(result.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_running_request_preserves_visible_image(self): self.run_case('running')
    def test_complete_frame_replaces_image_before_old_pixels_are_freed(self): self.run_case('swap')
    def test_failed_download_keeps_image(self): self.run_case('failure')
    def test_empty_decode_keeps_image(self): self.run_case('empty')
    def test_lock_contention_retries_without_blanking(self): self.run_case('lock')
    def test_explicit_clear_cancels_generation_and_releases_images(self): self.run_case('clear')
    def test_repeated_refreshes_remain_bounded_and_do_not_hide(self): self.run_case('repeat')
    def test_rejected_api_call_does_not_change_visible_overlay(self): self.run_case('api_rejected')
    def test_api_refresh_does_not_clear_active_image(self): self.run_case('api_refresh')
    def test_error_handler_restores_bandwidth_without_hiding(self): self.run_case('error_handler')

    def run_case(self, name):
        result = subprocess.run([str(self.binary), name], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


class PolicyTests(unittest.TestCase):
    def test_manual_ota_only_configuration_resolves_no_manufacturer_update(self):
        main = (ROOT / 'AirDot.yaml').read_text()
        ota = yaml.safe_load((ROOT / 'packages/core/ota.yaml').read_text())
        self.assertEqual([o['platform'] for o in ota['ota']], ['esphome', 'web_server', 'http_request'])
        self.assertIn('integration_firmware_update:', main)
        update = yaml.safe_load((ROOT / 'packages/integrations/firmware_update.yaml').read_text())
        self.assertEqual(update['update'][0]['update_interval'], 'never')
        source = yaml.safe_load((ROOT / 'substitutions.yaml').read_text())['common_firmware_manifest_url']
        self.assertEqual(source, 'https://github.com/simonbl778/airdot-kress/releases/latest/download/airdot-manifest.json')
        self.assertNotIn('sensy-one/AirDot/releases', source)
        self.assertNotIn('on_update_available', update['update'][0])

    def test_focus_and_tone_are_separate_native_rules(self):
        predicate = re.search(r'if \((metric_level >= \d+)\)', (ROOT / 'packages/ui/hazard_focus.yaml').read_text()).group(1)
        if not shutil.which('g++'):
            self.skipTest('C++ compiler unavailable')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            source = ('#include <iostream>\n#include "classification.h"\n'
                'int main(){for(float ppm: {999.f,1000.f,1499.f,1500.f,2499.f,2500.f}){'
                'int metric_level=AirDot::threshold_level(ppm,AirDot::indoor_status_thresholds(AirDot::AirQualityMetric::CO2));'
                'std::cout<<ppm<<":"<<(' + predicate + ')<<":"<<AirDot::air_quality_alert_active(metric_level)<<"\\n";}}')
            (path / 'test.cpp').write_text(source)
            result = subprocess.run(['g++', '-std=c++17', '-I', str(ROOT / 'includes/airdot/air_quality'),
                str(path / 'test.cpp'), '-o', str(path / 'test')], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = subprocess.check_output([str(path / 'test')], text=True).splitlines()
            self.assertEqual(rows, ['999:0:0', '1000:1:0', '1499:1:0', '1500:1:0', '2499:1:0', '2500:1:1'])
        settings = json.loads((ROOT / 'kress/upstream.json').read_text())
        version = yaml.safe_load((ROOT / 'substitutions.yaml').read_text())['device_firmware_version']
        self.assertEqual(settings['custom_version'], version)

    def test_device_preferences_sensor_classification_and_alarm_source_are_preserved(self):
        settings = json.loads((ROOT / 'kress/upstream.json').read_text())
        for path in ['includes/airdot/setup/setup_settings.h',
                     'includes/airdot/air_quality/classification.h',
                     'packages/ui/sound_alerts.yaml',
                     'components/ltr303als/ltr303als.cpp']:
            original = subprocess.check_output(['git', '-C', str(ROOT), 'show', settings['base_commit'] + ':' + path])
            self.assertEqual((ROOT / path).read_bytes(), original, path)

        # The Indoor layout changes this feature file, but its entire native
        # audio decision and timing block must remain byte-equivalent after
        # normalizing line endings.
        feature = 'packages/features/air_quality.yaml'
        original = subprocess.check_output(['git', '-C', str(ROOT), 'show',
            settings['base_commit'] + ':' + feature], text=True)
        current = (ROOT / feature).read_text()
        start = 'const bool setup_or_onboarding_active ='
        old_end = 'AirDot::set_text_color(\n            id(air_quality_summary_pm25_indicator_label)'
        native_audio = original[original.index(start):original.index(old_end)].strip()
        updated_audio = current[current.index(start):current.index('auto reading =')].strip()
        self.assertEqual(updated_audio, native_audio)

    def test_ring_focus_preserves_entry_clear_snooze_and_night_rules(self):
        path = 'packages/ui/hazard_focus.yaml'
        previous = subprocess.check_output(['git', '-C', str(ROOT), 'show',
            'v1.5.11-rk.3:' + path], text=True)
        current = (ROOT / path).read_text()
        prefix = previous[:previous.index('          int current_slot = -1;')]
        prefix = prefix.replace('          constexpr uint32_t HAZARD_FOCUS_ROTATE_MS = 3000UL;\n', '')
        self.assertEqual(current[:current.index('          // Keep the circular overview visible,')], prefix)
        self.assertNotIn('HAZARD_FOCUS_ROTATE_MS', current)
        tail = current[current.index('          // Keep the circular overview visible,'):]
        self.assertIn('show_summary_page();', tail)
        self.assertNotIn('history_page)->', tail)

    def test_sensor_calibration_filters_and_detail_histories_are_preserved(self):
        settings = json.loads((ROOT / 'kress/upstream.json').read_text())
        for path, anchor in [
                ('packages/hardware/sen66_sensor.yaml', 'air_quality_summary_temperature_label'),
                ('packages/hardware/spa06_sensor.yaml', 'air_quality_summary_pressure_label')]:
            original = subprocess.check_output(['git', '-C', str(ROOT), 'show',
                settings['base_commit'] + ':' + path], text=True)
            a = original.index('              AirDot::set_formatted_label(\n                id(' + anchor + ')')
            # Remove exactly the two obsolete label calls, never the following
            # pressure-compensation update sent to the CO2 sensor.
            unit_anchor = ('air_quality_summary_temperature_unit_label' if 'sen66_sensor' in path
                           else 'air_quality_summary_pressure_unit_label')
            end_call = original.index(');', original.index('id(' + unit_anchor + ')', a)) + 3
            expected = original[:a] + original[end_call:]
            expected = expected.replace('              AirDot::set_formatted_label(id(air_quality_summary_humidity_label), x, "%.0f");\n', '')
            self.assertEqual((ROOT / path).read_text(), expected, path)
            if 'spa06_sensor' in path:
                self.assertIn('AirDot::update_sen66_ambient_pressure(id(sen66_air_quality_sensor), x, id(sen66_pressure_hpa_sent));',
                              (ROOT / path).read_text())
