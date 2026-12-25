# AirDot Kress: Entscheidungen und geprüfte Grenzen

Stand: Nutzerauftrag vom 25.12.2026. Persönlicher Quellstand **v1.5.11-rk.3**,
originale SENSY-ONE-AirDot-Hardware, Herstellerbasis v1.5.11 unter dem in
`upstream.json` festgehaltenen Commit. Das spätere Nutzerfoto um **20:15**
bestätigt **v1.5.11-rk.2** auf der geöffneten Geräteseite. Installierter und
gestarteter rk.2-Stand damit durch Nutzerbeleg bestätigt. Die neue rk.3-
Darstellung ist für manuellen OTA-Upload vorbereitet; Gerätetest offen.

## Größere Innenübersicht ab rk.3

Der Nutzer empfindet Text und Ampelpunkte als zu klein. Gewünscht sind eine
große Temperatur, größere auffällige Luftwerte, ausgeblendete grüne Werte
und ein kleinerer Gesamtstatus wie „MÄSSIG“.

- Temperatur auf der Innenübersicht: Schriftgröße **80 statt 26**, mit einer
  Nachkommastelle; Einheit 40. Temperatur auf ihrer Verlaufsseite: aktueller
  Messwert **64 statt 48**, Einheit 32.
- Innen-Titel, Feuchte und Druck: 32. Gesamtstatus: **32 statt 52**, Handlungstext
  20. Dadurch bleiben Temperatur und konkrete Messwerte im Vordergrund.
- PM2.5, CO₂, VOC, PM10 und NOx erhalten zusätzlich zur Farbe die Messzahl und
  Einheit. Nur GUT/Stufe 0 wird ausgeblendet. Ab MÄSSIG/Gelb/Stufe 1 sichtbar;
  höchste Stufe zuerst, Gleichstände in ursprünglicher Reihenfolge.
- Ampelpunkte sind echte **26-Pixel-Kreise**. Bis drei auffällige Werte stehen
  in großen Zeilen (Name 32, Zahl 36). Vier oder fünf Werte nutzen zwei Spalten
  (Name 28, Zahl 30), eine einzelne letzte Kachel steht mittig.
- Unbekannte oder ungültige Messwerte bleiben neutral mit grauem Punkt und
  `--` sichtbar; sie gelten nicht als grün. Während des Sensor-Warmups wird
  die Liste noch nicht gezeigt. Wenn alles grün ist, bleibt der untere Teil
  frei und der kleine Gesamtstatus GUT sichtbar.
- Es bleiben dieselben fünf Luftwerte wie in der ursprünglichen Gesamtwertung;
  PM1/PM4 sind weiter auf ihren eigenen Detailseiten. Bestehende Geräteprofile
  und benutzerdefinierte Grenzwerte bestimmen weiterhin die Farben.

Die Anzeige nutzt fünf einmal angelegte, wiederverwendete LVGL-Zeilen und
behält auch den hellen Modus bei. Keine neuen Preference-Schlüssel und kein
Zurücksetzen von Einstellungen. Kalibrierung, Messwertklassifikation,
Alarm-/Schlummerlogik und Kameraüberlagerung bleiben erhalten. Das vollständige
native Ton-Entscheidungsstück wird trotz der neuen Anzeige weiter gegen die
Herstellerbasis geprüft. Warnfokus bleibt ab SCHLECHT, Ton erst bei KRITISCH.

Öffentlich gibt es den [Display-Neugestaltungsvorschlag PR #34](https://github.com/sensy-one/AirDot/pull/34)
beim Hersteller (geprüft am 25.12.2026: geschlossen, nicht gemergt). Das belegt
Interesse an einer anderen Darstellung, keine verbreitete identische
Beschwerde über die Schriftgröße. Die fremde Neugestaltung wurde nicht
übernommen; rk.3 passt gezielt unsere bestehende Basis an.

### Weitere Werte und später RaspiVogt/PV

Der Nutzer möchte später eventuell PV-Werte von RaspiVogt anzeigen. Noch kein
RaspiVogt-Zugriff, keine PV-Entity-IDs und keine neue HA-Automation eingerichtet.
Die aktuelle Herstellerbasis bietet HA-Text- und Snapshot-Einblendungen, aber
keine frei belegbaren dauerhaften PV-Felder auf der Innenübersicht. Für solche
Felder braucht es eine bewusste Firmware-Erweiterung mit definierter Datenquelle,
Einheiten und Kennzeichnung veralteter/fehlender Daten. Erzeugung, Netzbezug/
Einspeisung und gegebenenfalls Akku sind mögliche spätere Felder, noch kein
aktivierter Umfang. Die aktuelle rk.3 zeigt zusätzlich die Zahlen der vorhandenen
Luftwerte; ein universeller PV-/HA-Feldeditor ist darin nicht enthalten.

### Layout-Vorschau

`tools/preview_indoor.py` rendert drei illustrative Zustände aus den tatsächlich
generierten Firmware-Glyphen und dem C++-Auswahl-/Geometriemodell. Keine echten
Hausmessungen, kein Geräte-Foto und kein Nachweis der realen Bildwiederholung.
Nach Codegenerierung beziehungsweise Build:

```bash
.venv/bin/python tools/preview_indoor.py --output /tmp/AirDot-Innen-Vorschau.png
```

Tests prüfen alle **7.776** Kombinationen der fünf Messwertstufen einschließlich
fehlender Werte, Sortierung und Warmup; außerdem Kreisrand, Überlappungen,
Zahlenformatierung, native CO₂-Grenzen und Glyphen für alle acht vorhandenen
Sprachen. Der vollständige Firmware-Build bleibt zusätzlich erforderlich.

## Nutzerbeleg zum OTA-Upload

Das nach Bereitstellung der rk.2-Datei gesendete Nutzerfoto (Telefon-Uhrzeit
20:11) zeigt die AirDot-Einrichtung unter **192.168.178.84**, den grünen Status
**„Update erfolgreich“** und noch die Versionsplakette **v1.5.11**. Dieses erste
Foto belegte die Erfolgsmeldung, damals noch nicht die gestartete rk.2-Firmware.

Quellprüfung: Die Plakette wird beim Laden der HTML-Seite aus
`AIRDOT_FIRMWARE_VERSION` erzeugt. Nach erfolgreicher OTA-Antwort ändert das
JavaScript nur den Uploadstatus; die Plakette wird dabei nicht aktualisiert.
Die alte Plakette auf derselben Seite beweist daher keinen fehlgeschlagenen
Firmwarewechsel. Nach Neustart die Einrichtung erneut öffnen/neu laden und
**v1.5.11-rk.2** ablesen. Kamerawechsel und Warnoptionen anschließend vor Ort
prüfen.

**Anschließendes Nutzerfoto, Telefon-Uhrzeit 20:15:** Dieselbe Geräteseite unter
192.168.178.84 zeigt nun ausdrücklich **v1.5.11-rk.2**, der Uploaddialog wieder
„Firmwaredatei wählen“. Damit gilt die gestartete Version als durch Nutzerfoto
bestätigt. Ruhiger Kamerawechsel, Warnfokus, Ton und Langzeitstabilität sind
dadurch noch nicht praktisch bestätigt. Sichtbare Anzeigeoptionen: dunkler
Modus, Standortpunkt und automatische Helligkeit ein; automatischer
Bildschirmwechsel aus. Keine Einstellungen vom Assistenten geschaltet.
Ein rein lesender Zugriff aus der Cloud ergab HTTP 503; daraus keinen Defekt
des Hausgeräts ableiten. Es wurden keine Formulardaten oder Zugangsdaten ausgegeben.

Der Nutzer hat das private Repository
[simonbl778/airdot-kress](https://github.com/simonbl778/airdot-kress) angelegt;
Lese- und Schreibzugriff sind geprüft. Hier wird der Firmwarequellstand samt
Tests und Buildnachweis gepflegt. Die geprüfte OTA-Datei wird als manuelle
Testversion separat im zugehörigen Chat bereitgestellt. Ein Git-Push oder Release führt keinen Upload
zum AirDot aus. Die ursprüngliche Repository-Anlage war mit dem verfügbaren
GitHub-Zugang nicht möglich; die anschließende Nutzeranlage hat dies gelöst.

Quellen werden auf `main` gepflegt; `v1.5.11-rk.2` markiert den zuvor geprüften
und durch Nutzerfoto installierten Quellstand, `v1.5.11` die Herstellerbasis.
Der zusätzliche Versuch, die fertige rk.2-
OTA-Datei als GitHub-Release-Anhang zu speichern, wurde von `uploads.github.com`
mit **HTTP 401 Bad credentials** abgewiesen. Anschließend wurden keine Releases
oder verbliebenen Entwürfe gefunden. Dies betrifft den Binär-Upload; Git-Push,
Repository-Lesezugriff und Buildnachweis sind verifiziert. Datei und Prüfsumme
sind im Chat vorhanden, ein neuer Build ist mit den unten dokumentierten
Quellen und Abhängigkeiten möglich. Der Repository-Push führt kein Geräteupdate
aus; der spätere Nutzerbeleg zum manuellen Upload ist oben dokumentiert.

## Bildfolge ohne Wechsel zur Innen-Seite

Der Nutzer berichtet, dass zwischen den Kameraaufnahmen immer wieder die
Innen-Seite sichtbar wird. Die Herstellerquelle erklärt dies: Die API-Aktion
entfernt vor jedem Download das aktive Bild und blendet das Overlay aus.
Außerdem schließt der Fehlerpfad die Anzeige bei einem fehlgeschlagenen Bild.

Der eigene Stand lädt und dekodiert zunächst das neue JPEG, während das alte
Bild sichtbar bleibt. Erst der Haupt-/LVGL-Loop tauscht den Bildinhalt aus.
Der Bild- und Headercache wird vor Wiederverwendung des Deskriptors verworfen;
der alte Pixelpuffer wird erst nach dem Binden des neuen Bildes freigegeben.
Kein Ausblenden des Widgets/Overlays zwischen den Frames.

Ungültige, beschäftigte oder fehlgeschlagene Anfragen verändern das sichtbare
Bild nicht. Ein Fehler verlängert die bestehende Anzeigezeit nicht. Explizites
Schließen, das Erreichen der Ablaufzeit oder das Öffnen des Setups beendet die
Einblendung weiterhin. Generationen verhindern, dass ein überholter Download
nach dem Schließen wieder sichtbar wird. Es läuft höchstens eine aktive
Anfrage; weitere Aufrufe währenddessen werden übersprungen.

Die bestehende HA-Sequenz aus RaspiKress bleibt zuständig: zwei Minuten,
etwa alle fünf Sekunden ein Bild. Ausschnitt und Auswahl des größten Motivs
der letzten Minute bleiben beim vorhandenen Pi-Bilddienst. Das ist eine
JPEG-Bildfolge, kein Video und keine neue semantische Personenerkennung.
Bei einem erfolgreichen Frame wird die von HA übergebene verbleibende Zeit
verwendet; Netzwerk-/Dekodierlaufzeit kann das sichtbare Ende etwas verschieben.

Zusätzlich zum neuen/dekodierten Bild wird während des Ladens ein bisheriger
480×480-RGB565-Frame gehalten, also höchstens etwa 450 KiB für diesen Puffer.
RAM-Bedarf, Anzeigeverhalten und längere Laufzeit auf dem echten AirDot sind
nach dem manuellen Update noch vor Ort zu prüfen.

## Beobachtung: links teilweise schwarz

Nach Installation von rk.2 berichtete der Nutzer zunächst ein links teilweise
abgeschnittenes Bild und präzisierte auf Rückfrage: **„ganz links war zum Teil
schwarz“**. Eine seitlich verschobene gesamte Aufnahme oder ein abgeschnittenes
Motiv sind dadurch noch nicht belegt; ein Foto dieser Darstellung liegt nicht vor.

Die Firmware-Konfiguration setzt Overlay, Snapshot-Container und Bild mittig
auf eine 480×480-Fläche, ohne Container-Padding. Der Pi-Bilddienst zentriert
erkannte Änderungen auch nahe am Kamerarand: Ausschnittkoordinaten dürfen
negativ werden, Pillow füllt außerhalb des Quellbildes schwarz auf. Dies ist
ein plausibler Erklärungsansatz für den schwarzen linken Bereich, keine bereits
bestätigte Diagnose des konkreten Nutzerbildes. In synthetischen Randmotiven
reproduziert: links liegendes Motiv erzeugt linken Schwarzraum, mittiges Motiv
nicht. Erkannte Motive bleiben dabei innerhalb des Displaykreises.

Sechs vorhandene Framing-Tests mit Pillow 13.0.0 bestanden; sechs zusätzliche
linke Randpositionen geometrisch geprüft. Ein weiterer synthetischer Test zeigt
eine unabhängige Grenze: Bei wenig kontrastreichen Körperteilen kann nur ein
heller Teil erkannt werden, sodass nicht erkannte Motivteile außerhalb des
Zooms liegen. Daraus keine Aussage über das tatsächliche Nutzerbild ableiten.
Kamera-/Pi-Zugriff aus der Cloud war zuletzt nicht verfügbar. Kein neuer
Firmwarestand und keine Änderung an Ausschnitt oder laufenden Einstellungen
für diese noch unbestätigte Ursache vorgenommen.

## Warnregeln aus dem vorherigen Auftrag

- Normalanzeige: die im Gerät gespeicherte Seitenwahl; für die gewünschte
  Innenübersicht dort nur Übersicht im automatischen Wechsel auswählen.
- Fokus ab SCHLECHT/Orange (Stufe 2), auch bei UNGESUND/Rot (Stufe 3).
- Akustische Luftqualitätswarnung weiterhin erst KRITISCH/Pink (Stufe 4).
- Fokus und Tonwarnungen im Geräte-Setup einschalten und speichern.
- Sensorbewertung, Grenzwerte, Kalibrierung, Preference-Schlüssel und native
  ESPHome-Aktionsnamen bleiben erhalten. Kamera-Overlay liegt über dem Fokus.

## Bewusst manuelle Firmwarepflege

Verbindliche Herstellerreferenz ist
[sensy-one/AirDot](https://github.com/sensy-one/AirDot), festgehaltene Basis
[v1.5.11 / b3c34f3](https://github.com/sensy-one/AirDot/tree/b3c34f31861401dddec96ff7a420516fe7052309).
Die gemeinsame Herstellerhistorie und die erhaltenen Tags ermöglichen direkt
auf GitHub den [Vergleich unserer aktuellen Änderungen](https://github.com/simonbl778/airdot-kress/compare/v1.5.11...main)
und den [Vergleich des neuen Firmwarestands](https://github.com/simonbl778/airdot-kress/compare/v1.5.11...v1.5.11-rk.3).
Diese Links sind in der README sichtbar hinterlegt. Neue offizielle
[Releases](https://github.com/sensy-one/AirDot/releases) werden weiterhin
bewusst manuell geprüft; die Referenz führt keine Übernahme aus.

Die Herstellerbasis prüft automatisch alle sechs Stunden auf neue Releases;
eine Installation erfolgt laut Hersteller erst nach Bestätigung. Für den
eigenen Stand sind sowohl diese Update-Entität als auch ihr Manifest-Verweis
und der HTTP-Download-OTA-Weg entfernt. Der lokale Web-Dateiupload und das
bewusst gestartete ESPHome-OTA bleiben erhalten. Es gibt keinen Zeitplan,
automatischen Hersteller-Merge oder automatischen Geräte-Upload.

Manuelle Prüfung auf dem Entwicklungsrechner:

```bash
python3 tools/check_upstream.py
# Optional einen Bericht in eine selbst gewählte Datei schreiben:
python3 tools/check_upstream.py --json > upstream-review.json
```

Das Werkzeug liest ausschließlich die offizielle stabile Veröffentlichung,
deren Vergleich zur eigenen Basis und einen lokalen Git-Diff. Es verändert
keine Git-Refs oder Geräte. Die Liste betroffener eigener Bereiche ist eine
Prüfhilfe, keine automatische Zusage zur Merge-Sicherheit.

Am 25.12.2026 ist offiziell **v1.5.12** veröffentlicht: zusätzliche, ab Werk
deaktivierte lokale Sensor-HTTP-API `/api/v1/sensors`. Noch nicht übernommen.
Diese Funktion ist für die beauftragte Kamera-/Update-Korrektur nicht nötig.
Vor einer Übernahme insbesondere Setup, Preferences, Snapshot-Aktionen,
Netzwerkhook, Warnfokus, Sensorgrenzen und OTA-Wege vergleichen. Eigene Version
und Basis erst nach bewusster Übernahme ändern, dann Tests und kompletten
Build ausführen. Geräteupdate bleibt ein eigener manueller Schritt.

## Build und Installation

Neuer Stand **rk.3**, am 25.12.2026 vollständig mit ESPHome 2026.7.0,
PlatformIO und ESP-IDF 5.5.4 gebaut und als ESP32-S3-OTA geprüft:
**1.805.696 Bytes**, SHA-256
`e48f59efafa47aa9d43bd5d2cf981cb3c1b6d3e53774220187a20fb91439a3e4`.
Datei: `AirDot-Kress-v1.5.11-rk.3.firmware.ota.bin`.
**23 Tests bestanden**, gültige Image-Prüfsumme und gültiger Validierungshash;
passt in die 8.126.464-Byte-OTA-Partition. Hersteller-Netzwerkhook geprüft,
kein automatischer Hersteller-Updater und kein HTTP-Download-OTA eingebunden.
Statisch 64.536 Bytes RAM, Programm 1.805.295 Bytes Flash; das ist keine Messung
des dynamischen Laufzeitheaps. Quellstand und weitere Builddaten in
`build-info.json`. Noch nicht zum Gerät übertragen oder am Display geprüft.

Vorheriger Stand **rk.2**, am 25.12.2026 vollständig gebaut und als ESP32-S3-OTA-Image geprüft:
**1.777.744 Bytes**, SHA-256
`be766606c2fbdbb44d78d7220324c6a24d530c142c6afe226f8e20b9504f0f6e`.
18 Tests bestanden; tatsächliche UI-Funktionen mit instrumentierten
LVGL-/Heap-Ersatzfunktionen, AddressSanitizer und UndefinedBehaviorSanitizer
geprüft, zusätzlich klassifikationsbasierte CO₂-Grenzfälle und unveränderte
Preference-/Sensor-/Alarmquellen. OTA-Prüfsumme und Validierungshash gültig;
der Hersteller-Netzwerkhook läuft, Hersteller-Updatekomponente und HTTP-
Download-OTA fehlen im erzeugten Programm. Details in `build-info.json`.
Der Bildcache-Header wird ausdrücklich eingebunden, wie LVGL 9.5.0 es benötigt.
**Kein Upload durch das Build-Werkzeug.** Spätere Nutzerfotos bestätigen den
manuellen Upload und die gestartete rk.2-Version. Funktionen am Gerät noch prüfen.

Python 3.12–3.14, Abhängigkeiten aus `requirements-build.lock`, ESPHome
2026.7.0 und ausdrücklich **PlatformIO** verwenden. Der Hersteller-
Netzwerkhook wird vom nativen ESP-IDF-Bauweg nicht ausgeführt.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r kress/requirements-build.lock
.venv/bin/python -m unittest discover -s tests -p 'test_*.py' -v
ESPHOME_DEFAULT_COMPILE_PROCESS_LIMIT=3 .venv/bin/esphome --toolchain platformio compile AirDot.yaml
```

Der Build führt keinen Upload aus. Build-Ergebnis und Prüfsumme getrennt
protokollieren. Die zusätzlich im veröffentlichten Herstellerquelltext
fehlende Öffnung `struct RadarLayout {` ist wie in rk.1 ergänzt; bestehende
Layoutberechnung unverändert. Herstellerlizenz in `LICENSE.txt` erhalten.

Die `.firmware.ota.bin` nur im lokalen Geräte-Setup manuell auswählen.
Keine Factory-Datei oder Speicherlöschung verwenden. Bestehende Geräte-
Einstellungen sollen durch dieselben Preference-Schlüssel erhalten bleiben;
dies ist kein ausgelesenes Einstellungsbackup. Kein HA-/Pi-Neustart nötig.
Rückweg ist ein manueller OTA-Upload eines zuvor geprüften Stands.

## Herkunft und allgemeines Hauswissen

Hersteller: [SENSY-ONE/AirDot](https://github.com/sensy-one/AirDot), private
Änderungen ausschließlich auf Originalhardware gemäß `LICENSE.txt`.
Allgemeine Hausdaten, Messwert-Erklärung und laufende HA-/Pi-Einrichtung:
[RaspiKress-Hauswissen](https://github.com/simonbl778/raspikress/blob/main/docs/hauswissen.md#airdot-raumluft-und-display).
Hier keine Zugangsdaten, echten Kamerabilder oder zweite Hauswissenssammlung.
