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
  Als einfacherer Fernupdateweg ist eine manuell ausgelöste ESPHome-Update-
  Entität mit Download eigener GitHub-Releases empfohlen, noch nicht umgesetzt
  oder vom Nutzer abschließend als Verteilweg gewählt. Keine Veröffentlichung
  oder Zugangstokens in der Firmware daraus ableiten.
- Firmwarequellen, GitHub-Stand und tatsächlich installierte Gerätefirmware
  getrennt dokumentieren. Der Nutzer möchte vor dem Geräteupdate optimieren.
  Kein automatisches Flashen, keine Geräte- oder HA-Schaltungen durch Tests.
- Für die nächste Firmwareversion ausdrücklich beauftragt: Browser-Updatezugang
  ohne physischen Knopfdruck, getrennt vom dauerhaft inaktiven Einrichtungsmodus.
  rk.4 enthält diese Änderung noch nicht. Fernupdates über Raspi/Tailscale und
  GitHub-Verteilung sind bisher besprochene Optionen, keine Freigabe zur
  Veröffentlichung des Repos, VPN-Änderung oder automatischen Geräteinstallation.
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
