Gemeinsame Firmware **v1.5.11-rk.5** für originale SENSY-ONE-AirDots in Kress und Vogt.

- Browser-Dateiupload über `/firmware` ohne vorherigen Tastendruck. Die vollständige Einrichtung bleibt per Gerätetaste erreichbar.
- Eigene ESPHome-Update-Entität und Schaltfläche **Firmware prüfen** in Home Assistant. Prüfen und Installieren bleiben ausdrücklich manuell; kein automatischer Herstellercheck, Download oder Merge.
- Die freigegebene gemeinsame OTA-Datei wird direkt über HTTPS von diesem GitHub-Release geladen.
- Während eines tatsächlichen Updates Anzeige/Kamera pausieren; nach einem Fehler vorherigen Displayzustand wiederherstellen. Das Öffnen der Update-Seite startet keinen Einrichtungsmodus.
- Enthält die Ringübersicht, große Raumtemperatur, Warnfokus, flackerfreien Kamerabildwechsel und optionalen PV-Batterieeingang aus rk.4. HA-Datenquellen pro Haus zuordnen.

Für das einmalige Update aus einer älteren Firmware die Datei **AirDot-v1.5.11-rk.5.firmware.ota.bin** über den bisherigen Geräte-Setup-Upload installieren. Keine Factory-Datei oder Speicherlöschung verwenden. Bestehende Geräte-Preferences werden weiterverwendet.

Nach Neustart in Home Assistant das AirDot-Gerät über **ESPHome** öffnen und **Firmware prüfen** betätigen. Eine neue Version wird erst nach gesondertem Installationsbefehl übernommen. Bei derselben Version wird kein Update angeboten.

Voraussetzungen für GitHub-Download: öffentlich abrufbarer eigener Release mit `airdot-manifest.json`, Internetzugang des AirDots und lokale ESPHome-Verbindung zu HA. Nur der bestehende HA-Fernzugriff wird für die Bedienung von außerhalb benötigt.

Herstellerbasis: [SENSY-ONE/AirDot v1.5.11](https://github.com/sensy-one/AirDot/releases/tag/v1.5.11). Eingeschränkte nichtkommerzielle Lizenz für originale SENSY-ONE-Hardware; vollständiger Text als `LICENSE.vendor.txt` beigefügt. Keine Installation oder Hardware-Funktionsprüfung allein durch den Release-Build.
