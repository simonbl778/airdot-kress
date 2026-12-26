"""Exercise the actual HTTP handler and OTA display lifecycle with host stubs."""
from pathlib import Path
import json
import shutil
import subprocess
import tempfile
import unittest

import yaml

ROOT = Path(__file__).resolve().parents[1]
STUB = r'''
#pragma once
#include <map>
#include <optional>
#include <string>
#include <vector>
#include <cstdint>
enum { HTTP_GET=0, HTTP_POST=1 };
constexpr int HTTPD_RESP_USE_STRLEN=-1;
struct AsyncWebServerRequest {
 static constexpr int URL_BUF_SIZE=128;
 int verb=HTTP_GET;
 std::string url="/",status,body;
 std::map<std::string,std::string> headers;
 int method()const{return verb;}
 std::string url_to(char *)const{return url;}
 std::optional<std::string> get_header(const char *key)const{
  auto at=headers.find(key);return at==headers.end()?std::nullopt:std::make_optional(at->second);
 }
};
inline void httpd_resp_set_status(AsyncWebServerRequest &r,const char *s){r.status=s;}
inline void httpd_resp_set_type(AsyncWebServerRequest &,const char *){}
inline void httpd_resp_set_hdr(AsyncWebServerRequest &,const char *,const char *){}
inline void httpd_resp_send(AsyncWebServerRequest &r,const char *body,int){r.body=body;}
struct AsyncWebHandler {
 virtual ~AsyncWebHandler()=default;
 virtual bool canHandle(AsyncWebServerRequest *)const{return false;}
 virtual void handleRequest(AsyncWebServerRequest *){}
};
namespace esphome {
 inline uint32_t clock_now=1000000;
 inline uint32_t millis(){return clock_now;}
 namespace web_server_base {
 struct WebServerBase {
  int references=0;
  std::vector<AsyncWebHandler *> handlers;
  ~WebServerBase(){for(auto *h:handlers)delete h;}
  void add_handler(AsyncWebHandler *h){handlers.push_back(h);}
  void init(){++references;}
  void deinit(){--references;}
 };
 inline WebServerBase base;
 inline WebServerBase *global_web_server_base=&base;
 }
}
'''
CASES = r'''
#include <cassert>
#include <iostream>
#include "firmware_update_page.h"
using namespace AirDot::updates;
int main(int argc,char **argv){
 std::string mode=argc>1?argv[1]:"";
 if(mode=="runtime"){
  Runtime state;assert(!state.busy()&&!state.needs_prepare()&&!state.needs_restore());
  assert(state.arm(1000000)&&state.busy()&&state.needs_prepare());
  assert(!state.arm(2000000)); // Rejected requests do not extend the arm timeout.
  assert(state.prepare_display(false)&&!state.prepare_display(true));
  state.expire_arm(1009999);assert(state.busy());
  state.expire_arm(1010000);assert(!state.busy()&&state.needs_restore());
  bool powered=true;assert(state.restore_display(powered)&&!powered);
  assert(!state.restore_display(powered));
  assert(state.arm(0xffffff00U));state.expire_arm(0xffffff00U+9999U);assert(state.busy());
  state.expire_arm(0xffffff00U+10000U);assert(!state.busy());
  state.begin();assert(state.busy());assert(state.prepare_display(true));
  assert(!state.cancel_arm());state.expire_arm(123456789);assert(state.busy());
  state.failed();assert(state.restore_display(powered)&&powered);
  return 0;
 }
 int setup=0;UpdatePageHandler handler(&setup);AsyncWebServerRequest request;
 if(mode=="page"){
  assert(handler.canHandle(&request));handler.handleRequest(&request);
  assert(request.status=="200 OK"&&!runtime().busy());std::cout<<request.body;return 0;
 }
 assert(handler.canHandle(&request));setup=1;assert(!handler.canHandle(&request));
 request.url="/firmware";assert(handler.canHandle(&request));
 request.url="/settings";assert(!handler.canHandle(&request));
 request.verb=HTTP_POST;assert(!handler.canHandle(&request));
 request.url="/update";assert(!handler.canHandle(&request));
 request.headers={{"Origin","https://other.invalid"},{"Host","dot.local"}};
 assert(handler.canHandle(&request));handler.handleRequest(&request);assert(request.status=="403 Forbidden");
 request.headers={{"Origin","null"}};assert(handler.canHandle(&request));
 request.headers={{"Sec-Fetch-Site","cross-site"}};assert(handler.canHandle(&request));
 request.headers={{"Origin","http://dot.local"},{"Host","dot.local"}};
 assert(!handler.canHandle(&request)); // The native OTA handler receives valid local uploads.
 request.url="/firmware-update-start";assert(handler.canHandle(&request));
 handler.handleRequest(&request);assert(request.status=="403 Forbidden"&&!runtime().busy());
 request.headers["X-AirDot-Upload"]="1";handler.handleRequest(&request);
 assert(request.status=="200 OK"&&runtime().busy());
 handler.handleRequest(&request);assert(request.status=="409 Conflict");
 runtime().begin();request.url="/firmware-update-cancel";handler.handleRequest(&request);
 assert(runtime().busy());runtime().failed();
 setup=0;register_update_page(&setup);register_update_page(&setup);
 assert(esphome::web_server_base::base.handlers.size()==1);
 start_update_server();start_update_server();assert(esphome::web_server_base::base.references==1);
 esphome::web_server_base::base.init();esphome::web_server_base::base.deinit();
 assert(esphome::web_server_base::base.references==1); // Closing setup keeps update access alive.
}
'''


class FirmwareUpdateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not shutil.which('g++'):
            raise unittest.SkipTest('C++ compiler unavailable')
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name)
        for name in ['esphome/components/web_server_base/web_server_base.h', 'esphome/core/hal.h']:
            dest = cls.path / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(STUB if name.endswith('base.h') else '#pragma once\n')
        (cls.path / 'test.cpp').write_text(CASES)
        cls.program = cls.path / 'test'
        subprocess.run(['g++', '-std=c++17', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined',
                        '-fno-omit-frame-pointer', '-no-pie', '-DAIRDOT_FIRMWARE_VERSION="test-version"',
                        '-I', str(cls.path), '-I', str(ROOT / 'includes/airdot/setup'),
                        str(cls.path / 'test.cpp'), '-o', str(cls.program)], check=True, capture_output=True)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_idle_arming_abort_failure_display_restore_and_time_wrap(self):
        subprocess.run([self.program, 'runtime'], check=True, capture_output=True)

    def test_http_routes_origin_checks_and_permanent_server_reference(self):
        subprocess.run([self.program, 'routes'], check=True, capture_output=True)

    def test_page_read_has_no_update_side_effects_and_embeds_current_version(self):
        html = subprocess.check_output([self.program, 'page']).decode()
        self.assertIn('test-version', html)
        self.assertNotIn('__AIRDOT_VERSION__', html)
        self.assertIn("request.open('POST','/update')", html)
        self.assertIn(".firmware.ota.bin", html)
        self.assertIn("request.timeout=180000", html)
        self.assertIn('nicht bestätigt', html)
        self.assertNotIn('bisherige Firmware bleibt erhalten', html)

    def test_all_ota_providers_prepare_and_restore_through_the_same_runtime(self):
        providers = yaml.safe_load((ROOT / 'packages/core/ota.yaml').read_text())['ota']
        self.assertEqual(len(providers), 3)
        for provider in providers:
            self.assertEqual(provider['on_begin'][0]['lambda'], 'AirDot::updates::runtime().begin();')
            for event in ['on_error', 'on_abort']:
                self.assertEqual(provider[event][0]['lambda'], 'AirDot::updates::runtime().failed();')
                self.assertEqual(provider[event][1]['script.execute'], 'firmware_update_restore')

    def test_no_automatic_release_or_upstream_checks_and_no_setup_mode_toggle(self):
        config = yaml.safe_load((ROOT / 'packages/integrations/firmware_update.yaml').read_text())
        self.assertEqual(config['update'][0]['update_interval'], 'never')
        self.assertNotIn('on_update_available', config['update'][0])
        intervals = json.dumps(config['interval'])
        self.assertNotIn('update.check', intervals)
        self.assertNotIn('update.perform', intervals)
        self.assertNotIn('setup_portal_active) =', json.dumps(config))
        priorities = [block['priority'] for block in config['esphome']['on_boot']]
        self.assertGreater(priorities[0], 200)  # Origin gate precedes native web OTA registration.
        self.assertIn('AirDot::updates::busy()', (ROOT / 'includes/airdot/setup/setup_runtime.h').read_text())


if __name__ == '__main__':
    unittest.main()
