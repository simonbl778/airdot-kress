# AirDot Kress: Einstieg für spätere Arbeiten

- Persönliche Firmware für die originale SENSY-ONE-AirDot-Hardware. Lizenz
  und Herstellerhinweise erhalten. `README.md`, `kress/NOTES.md` und
  `kress/upstream.json` zuerst lesen.
- Das allgemeine Hauswissen bleibt im Repository
  `simonbl778/raspikress`, Datei `docs/hauswissen.md`. Hier die AirDot-spezifischen
  Entscheidungen und geprüften Grenzen in `kress/NOTES.md` fortschreiben.
- Nutzeranforderung vom 25.12.2026: dieselbe Firmware und dieselbe OTA-Datei für
  Kress und Vogt. Dieses Repo bleibt die gemeinsame Quelle; keinen zweiten
  Haus-Firmwarezweig anlegen. WLAN/Geräteeinstellungen lokal, HA-Datenquellen
  im jeweiligen Hausprojekt konfigurieren. Vogt: `simonbl778/raspivogt`.
  Seit dem Folgeauftrag ist die native HA-Updatebedienung mit eigenen GitHub-
  Releases ausdrücklich beauftragt. rk.5 implementiert manuelles Prüfen und
  Installieren sowie Browserupload ohne physischen Knopf. Automatische Checks,
  Installationen und Hersteller-Merges bleiben aus. Der Nutzer nimmt die
  öffentliche Sichtbarkeit auf GitHub selbst vor; Haus-Repositories bleiben privat.
- Firmwarequellen, GitHub-Stand und tatsächlich installierte Gerätefirmware
  getrennt dokumentieren. Kein automatisches Flashen, keine Geräte- oder
  HA-Schaltungen durch Tests. Ein Build/Release ist kein Geräteupdate.
- Eigene Releases mit `.github/workflows/firmware-release.yml` ausdrücklich
  manuell bauen/veröffentlichen. Das Manifest muss auf die unveränderliche
  OTA-Datei derselben Version zeigen. `tools/package_release.py` prüft das
  tatsächliche Image; keine Binärdateien in die Quellhistorie committen.
- Die Update-Webseite allein darf weder Einrichtung noch OTA-Vorbereitung
  starten. HTTP-Handler registrieren, bevor der native Web-OTA-Handler aktiv
  wird, damit der Origin-Schutz greift. Setup-Serverreferenz und dauerhaft
  benötigte Updatereferenz getrennt verwalten; Display/LVGL nur im Hauptloop.
- `upstream` bezeichnet ausschließlich `https://github.com/sensy-one/AirDot.git`.
  `origin` muss vor einem Push auf das eigene Repository des Nutzers zeigen.
  Herstellerhistorie erhalten; niemals auf das Herstellerrepository pushen.
- Offizielle Versionen ausschließlich manuell mit `tools/check_upstream.py`
  prüfen. Kein geplanter Abruf, automatischer Merge oder automatischer OTA-
  Download. Neue Versionen erst vergleichen, Änderungen bewusst übernehmen,
  Tests und vollständigen Build ausführen. Upload anschließend separat.
- Kamerabild bis zum vollständig dekodierten Nachfolgebild erhalten; bei
  Ladefehlern den letzten gültigen Frame und die bestehende Ablaufzeit behalten.
  Explizites Schließen muss laufende Anfragen weiterhin ungültig machen.
- Fokus ab SCHLECHT/Stufe 2; Luftqualitätswarnton weiterhin erst KRITISCH/Stufe 4.
  Messwertgrenzen, Kalibrierung, Preference-Schlüssel und ESPHome-Aktionsnamen
  ohne eigenen Nutzerauftrag nicht ändern.
- Seit rk.4 zeigt die Innenübersicht ab Gelb/Stufe 1 einen schlechtesten Wert
  mit Verlauf, behält alle fünf Ringsegmente und hält bei gleicher Stufe den
  bisherigen Fokus. Automatisches Anspringen von anderen Seiten bleibt ab
  SCHLECHT. PM1/PM2.5 sowie PM4/PM10 teilen je ein korrekt benanntes Segment.
  PV ist ein optionaler Anzeigewert, keine Batterie-/Wechselrichtersteuerung.
  Ungültige/über 3 Minuten alte PV-Werte niemals als 0 % oder aktuell darstellen.
- Keine echten WLAN-/MQTT-Passwörter, HA-/Kamera-Token oder Kamerabilder in Git.
  Firmware-Binaries nur als gesonderte, geprüfte Artefakte bereitstellen.
- Vor jedem Commit `python3 tools/check_repository.py --staged`, Diff prüfen.
  Gezielte Tests: `python3 -m unittest discover -s tests -p 'test_*.py' -v`.
  Dafür die dokumentierte Build-Umgebung verwenden; sie enthält PyYAML.
- Vollständiger Build mit ESPHome 2026.7.0 und ausdrücklich PlatformIO;
  der Hersteller-Netzwerkhook muss laufen. Höchstens drei parallele Compiler.
  Keine TLS-Zertifikatsprüfung abschalten.
