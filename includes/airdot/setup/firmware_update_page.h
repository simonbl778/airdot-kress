#pragma once

#include <string>
#include "esphome/components/web_server_base/web_server_base.h"
#include "esphome/core/hal.h"
#include "firmware_update_runtime.h"

namespace AirDot::updates {

inline const char UPDATE_PAGE[] = R"HTML(<!doctype html>
<html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AirDot · Firmware</title><style>
:root{color-scheme:dark;font:17px system-ui}body{margin:0;background:#101114;color:#eee}
main{max-width:480px;margin:12vh auto;padding:24px}h1{font-size:30px;margin-bottom:8px}
p{color:#b8bdc7;line-height:1.55}small{color:#b8bdc7}label,button{box-sizing:border-box;display:block;
width:100%;margin:16px 0;padding:16px;border:1px solid #444;border-radius:16px;background:#22252c;color:#fff;
font:inherit;text-align:center;cursor:pointer}button{background:#e2ecff;color:#15223b;font-weight:650}
button:disabled{opacity:.5;cursor:wait}input{width:100%;font:inherit}progress{width:100%;accent-color:#89b5ff}
#result{white-space:pre-wrap;min-height:3em}footer{margin-top:32px;font-size:14px}
</style><main><small>AirDot · Kress &amp; Vogt</small><h1>Firmware aktualisieren</h1>
<p>Installierte Version: <strong id="version"></strong></p>
<p>Eine geprüfte OTA-Datei auswählen und das Update starten. Während des Updates die Stromversorgung angeschlossen lassen.</p>
<label>OTA-Datei auswählen<input id="file" type="file" accept=".bin,application/octet-stream"></label>
<button id="upload" disabled>Update installieren</button><progress id="progress" value="0" max="100"></progress>
<p id="result" role="status" aria-live="polite"></p>
<footer>GitHub-Updates kannst du auch ausdrücklich in Home Assistant prüfen und installieren.
Die Geräteeinrichtung öffnest du weiterhin mit der AirDot-Taste.</footer></main>
<script>
const file=document.querySelector('#file'),button=document.querySelector('#upload'),
  result=document.querySelector('#result'),progress=document.querySelector('#progress');
document.querySelector('#version').textContent=__AIRDOT_VERSION__;
file.onchange=()=>{button.disabled=!file.files.length;result.textContent='';progress.value=0};
const notify=(path)=>fetch(path,{method:'POST',headers:{'X-AirDot-Upload':'1'},cache:'no-store'});
button.onclick=async()=>{
  const image=file.files[0];if(!image)return;
  if(!image.name.endsWith('.firmware.ota.bin')){result.textContent='Bitte die Datei mit Endung .firmware.ota.bin auswählen.';return}
  button.disabled=true;file.disabled=true;result.textContent='Update wird vorbereitet …';
  const fail=()=>{result.textContent='Update fehlgeschlagen oder nicht bestätigt. Prüfe nach kurzer Wartezeit die installierte Version und versuche es bei Bedarf erneut.';
    button.disabled=false;file.disabled=false;notify('/firmware-update-cancel').catch(()=>{})};
  try{
    const ready=await notify('/firmware-update-start');if(!ready.ok){fail();return}
    await new Promise(resolve=>setTimeout(resolve,250));
    const data=new FormData();data.append('firmware',image,image.name);
    const request=new XMLHttpRequest();request.open('POST','/update');request.timeout=180000;
    request.upload.onprogress=e=>{if(e.lengthComputable){progress.value=e.loaded/e.total*100;
      result.textContent='Übertragung: '+Math.round(progress.value)+' %'}};
    request.onload=()=>{if(request.status>=200&&request.status<300&&/successful/i.test(request.responseText)){
      progress.value=100;result.textContent='Update erfolgreich. AirDot startet neu. Diese Seite danach neu öffnen.';
    }else fail()};
    request.onerror=fail;request.onabort=fail;request.ontimeout=fail;request.send(data);
  }catch(error){fail()}
};
</script></html>)HTML";

class UpdatePageHandler : public AsyncWebHandler {
 public:
  explicit UpdatePageHandler(int *setup_active) : setup_active_(setup_active) {}

  // Registered before the native OTA handler: reject cross-origin flash requests.
  bool canHandle(AsyncWebServerRequest *request) const override {
    char buffer[AsyncWebServerRequest::URL_BUF_SIZE];
    const auto url = request->url_to(buffer);
    if (request->method() == HTTP_POST)
      return url == "/firmware-update-start" || url == "/firmware-update-cancel" ||
             (url == "/update" && !same_origin_(request));
    return request->method() == HTTP_GET &&
           (url == "/firmware" || (url == "/" && (setup_active_ == nullptr || *setup_active_ != 1)));
  }

  void handleRequest(AsyncWebServerRequest *request) override {
    if (request->method() == HTTP_POST) {
      if (!same_origin_(request)) {
        send_(request, "403 Forbidden", "text/plain", "Same-origin upload required");
        return;
      }
      char buffer[AsyncWebServerRequest::URL_BUF_SIZE];
      const auto url = request->url_to(buffer);
      const auto header = request->get_header("X-AirDot-Upload");
      if (!header.has_value() || *header != "1") {
        send_(request, "403 Forbidden", "text/plain", "Explicit upload required");
        return;
      }
      if (url == "/firmware-update-start") {
        if (!runtime().arm(esphome::millis())) {
          send_(request, "409 Conflict", "text/plain", "Update already active");
          return;
        }
      } else {
        runtime().cancel_arm();  // A browser cancel cannot interrupt an active flash.
      }
      send_(request, "200 OK", "text/plain", "OK");
      return;
    }
    std::string html(UPDATE_PAGE);
    const auto at = html.find("__AIRDOT_VERSION__");
    html.replace(at, sizeof("__AIRDOT_VERSION__") - 1, "\"" AIRDOT_FIRMWARE_VERSION "\"");
    send_(request, "200 OK", "text/html; charset=utf-8", html.c_str());
  }

 protected:
  static bool same_origin_(AsyncWebServerRequest *request) {
    const auto site = request->get_header("Sec-Fetch-Site");
    if (site.has_value() && *site == "cross-site")
      return false;
    const auto origin = request->get_header("Origin");
    if (!origin.has_value())
      return true;  // Local tools/older browsers; no cross-origin browser request.
    const auto host = request->get_header("Host");
    return host.has_value() && *origin == "http://" + *host;
  }
  static void send_(AsyncWebServerRequest *request, const char *status, const char *type, const char *body) {
    httpd_resp_set_status(*request, status);
    httpd_resp_set_type(*request, type);
    httpd_resp_set_hdr(*request, "Cache-Control", "no-store");
    httpd_resp_set_hdr(*request, "X-Content-Type-Options", "nosniff");
    httpd_resp_set_hdr(*request, "Content-Security-Policy", "frame-ancestors 'none'");
    httpd_resp_send(*request, body, HTTPD_RESP_USE_STRLEN);
  }
  int *setup_active_;
};

inline void register_update_page(int *setup_active) {
  static bool registered = false;
  auto *base = esphome::web_server_base::global_web_server_base;
  if (!registered && base != nullptr) {
    base->add_handler(new UpdatePageHandler(setup_active));
    registered = true;
  }
}

inline void start_update_server() {
  static bool started = false;
  auto *base = esphome::web_server_base::global_web_server_base;
  if (!started && base != nullptr) {
    base->init();  // Permanent reference, independent of temporary setup references.
    started = true;
  }
}

}  // namespace AirDot::updates
