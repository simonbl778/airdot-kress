# AirDot Kress: Entscheidungen und geprüfte Grenzen

Stand: Nutzerauftrag vom 25.12.2026. Persönlicher Quellstand **v1.5.11-rk.5**,
originale SENSY-ONE-AirDot-Hardware, Herstellerbasis v1.5.11 unter dem in
`upstream.json` festgehaltenen Commit. Das spätere Nutzerfoto um **20:15**
bestätigt **v1.5.11-rk.2** auf der geöffneten Geräteseite. Installierter und
gestarteter rk.2-Stand damit durch Nutzerbeleg bestätigt. Die neue rk.5-
Firmware ist als gemeinsamer manueller Release bereitgestellt; Gerätetest offen.

## Gemeinsame Firmware für Kress und Vogt

Nutzeranforderung vom 25.12.2026: In beiden Häusern soll dieselbe AirDot-
Software laufen. Die zuvor besprochene zusätzliche Raspi-Updatebrücke empfindet
der Nutzer als zu kompliziert. **Eine gemeinsame Quelle und dieselbe geprüfte
OTA-Datei für alle originalen AirDots**, keine getrennten Haus-Firmwarezweige.
Der bisherige Repositoryname `airdot-kress` verlangt keine zweite Vogt-Firmware.

Die Hausprojekte bleiben getrennt: [RaspiKress](https://github.com/simonbl778/raspikress)
und [RaspiVogt](https://github.com/simonbl778/raspivogt). Das Vogt-README nennt
HA im Docker-Container auf einem Pi 4, Tailscale/SSH und Sungrow-PV/Batterie via
Modbus. Bei dieser Prüfung enthält das Vogt-Repo nur README, AGENTS und
`.gitignore`; keine importierte Live-Konfiguration oder bestätigte SoC-Entity.

Die vorhandene Firmware unterstützt bereits MAC-basierte Gerätekennungen und
lokal gespeicherte WLAN-/Standorteinstellungen. Die optionalen PV-Daten und
Kamerabilder werden durch das jeweilige lokale HA eingespeist. Insbesondere
enthält die native Aktion `update_pv_battery` keine fest eingebaute Sungrow-
oder Kress-Entity. Das Beispiel `pv-battery.example.yaml` muss pro Haus die
tatsächliche SoC-Entity und die ESPHome-Aktion des dortigen Geräts verwenden.
Anzeigeoption und Datenzuordnung können sich unterscheiden; das Binary bleibt
gleich. Keine Haus-IP, PV-Entity oder GitHub-Zugangsdaten neu einkompilieren.

**Vom Nutzer am 26.12.2026 bestätigt und ab rk.5 umgesetzt:** eigener GitHub-Releasekanal
mit fertig gebauter OTA-Datei und passendem ESPHome-Manifest. Eine native
ESPHome-Update-Entität im Dot lässt das jeweilige HA ausdrücklich prüfen
und installieren. Das Gerät lädt die freigegebene Datei selbst über
HTTPS; der Pi betreibt nur sein vorhandenes HA. Kein zusätzlicher Uploaddienst,
kein Firmwarebau auf dem Pi und kein Tailscale-Client auf dem Dot erforderlich.
Von außerhalb muss das jeweilige HA bereits erreichbar sein; der tatsächliche
Fernzugriff und die HA-Version in Vogt sind noch zu prüfen.

Quellprüfung: ESPHome 2026.7.0 enthält `http_request`-OTA und die zugehörige
Updatekomponente. Mit `update_interval: never` unterbleiben auch deren
initiale/intervallgesteuerte Checks. Die native
[HA-ESPHome-Updateplattform](https://github.com/home-assistant/core/blob/dev/homeassistant/components/esphome/update.py)
kann CHECK/INSTALL an das Gerät senden, ohne ESPHome Device Builder oder
Kompilierung. Der übliche automatische 6-h-Herstellercheck wird dafür nicht
wiederhergestellt. Herstellervergleich, Freigabe und Geräteinstallation bleiben
bewusste, manuelle Schritte. Ein neuer Release allein darf kein Update starten.

Für den einfachen Download ohne Geräte-Zugangstoken müssen die generischen
Release-Dateien öffentlich abrufbar sein. Ein Release in einem privaten Repo
ist nicht anonym herunterladbar. Die Haus-Repositories bleiben privat.
Der Nutzer hat diesen Weg bestätigt und das AirDot-Repo am 26.12.2026 selbst
öffentlich gestellt. Sichtbarkeit unabhängig über GitHub-Repository-Metadaten
als `public` bestätigt. Die Haus-Repositories bleiben privat. Der öffentliche
Manifest-/OTA-Abruf wird nach dem Release geprüft. Herstellerlizenz und
Herstellerangaben bleiben erhalten.

### Verhalten ab rk.5

- Permanente lokale Uploadseite unter `/firmware`; außerhalb des Setups führt
  auch `/` dorthin. Ein Seitenaufruf öffnet keinen Einrichtungsmodus, pausiert
  keine Kamera und prüft keine Releases. Einstellungen/Sensor-Kalibrierung
  bleiben auf das über die Gerätetaste geöffnete Setup begrenzt.
- In der ESPHome-Integration von HA erscheinen **Firmware** als Update-Entität
  und **Firmware prüfen** als Schaltfläche. Die Schaltfläche prüft unseren
  Releasekanal; Installieren erfolgt gesondert an der Update-Entität.
  Keine regelmäßige Prüfung, auch kein Firmwarecheck beim Booten. Kein
  automatischer Download oder Geräteupdate bei einer neuen Veröffentlichung.
- Releasequelle: `https://github.com/simonbl778/airdot-kress/releases/latest/download/airdot-manifest.json`.
  Das kleine Manifest nennt Version, ESP32-S3, absolute HTTPS-OTA-Adresse,
  vom nativen ESPHome-OTA benötigte MD5 und Releasebeschreibung. Die OTA-Datei
  liegt unter der festen Versions-URL, nicht unter einer beweglichen Branch-URL.
  Zusätzlich SHA-256 und vollständigen Herstellerlizenztext beilegen.
- Alle drei OTA-Wege (native ESPHome-Übertragung, Browserdatei, HTTPS-Download)
  verwenden dieselbe Display-Vorbereitung. Erst der ausdrückliche Uploadstart
  oder tatsächliche OTA-Beginn pausiert Kamera/Onlineaufgaben und schaltet das
  Panel für den Flashvorgang aus. HTTP-Thread ändert nur atomare Anforderungs-
  zustände; Display/LVGL wird im Hauptloop bearbeitet.
- Wird ein Browserupload nach Vorbereitung gar nicht gestartet, verfällt die
  Vorbereitung nach zehn Sekunden. Bei OTA-Fehler/Abbruch den vorherigen Ein-/
  Auszustand des Displays und die gespeicherte Helligkeitslogik wiederherstellen.
  Ein Browser-Abbrechen kann keinen bereits laufenden Flashvorgang freigeben.
- Permanenter Webserver hält eine eigene Referenz; ein Schließen des zeitlich
  begrenzten Setups beendet den Updatezugang nicht. Vor dem nativen OTA-Handler
  wird ein Origin-Filter registriert. Cross-Origin-Browseruploads werden
  abgewiesen. Dieser Weg bleibt für das vertrauenswürdige lokale Netz gedacht;
  Fernbedienung läuft über das vorhandene HA.
- Die vorhandenen Preference-Schlüssel, MAC-basierte Geräteidentität,
  Kalibrierung, Messwertgrenzen und übrigen ESPHome-Aktionsnamen bleiben erhalten.
  Kein Factory-Image und keine Speicherlöschung nötig. Pi/HA brauchen für das
  DOT-Firmwareupdate keinen Neustart.

### GitHub einmal einrichten

1. [Eigene Repository-Einstellungen](https://github.com/simonbl778/airdot-kress/settings)
   öffnen, **General → Danger Zone → Change repository visibility → Public**.
   Nur das gemeinsame AirDot-Repo umstellen. Die beiden Haus-Repositories
   `raspikress` und `raspivogt` bleiben privat. Der Herstellerlizenztext und
   die Herstellerreferenz müssen erhalten bleiben.
2. Unter **Actions** die Ausführung der eigenen Workflows erlauben, falls
   GitHub zuerst eine Bestätigung zeigt. Unter **Settings → Actions → General**
   dürfen die verwendeten offiziellen `actions/*`-Aktionen laufen. Es werden
   keine persönlichen Tokens oder Repository-Secrets benötigt. Der manuelle
   Veröffentlichungsjob fordert gezielt `contents: write` für seinen
   kurzlebigen GitHub-Token an.
3. Unter **Actions → Common AirDot firmware → Run workflow** den geprüften
   Branch/Tag auswählen. Ohne gesetztes **publish** werden nur Tests, Build und
   herunterladbares Artefakt erstellt. **publish** ausdrücklich setzen, wenn
   diese konfigurierte Version als aktueller Release freigegeben werden soll.
   Neue Commits, Tags oder Hersteller-Releases starten keinen Workflow.
4. Der manuelle Workflow prüft Quellen, führt Hosttests aus, baut mit ESPHome
   2026.7.0/PlatformIO und höchstens drei Compilern und prüft das wirkliche
   ESP32-S3-OTA-Image. Erst danach veröffentlicht er die Dateien zusammen.
   Bereits veröffentlichte Releases werden nicht überschrieben; für geänderte
   Firmware die nächste eigene Versionsnummer verwenden.
5. Unter **Releases** prüfen: `.firmware.ota.bin`, zugehörige `.sha256`,
   `airdot-manifest.json`, Build-Info, Releasehinweise und `LICENSE.vendor.txt`.
   Der Release muss **Latest**, nicht Entwurf oder Vorabversion sein. Den
   Manifestlink aus einem Browser ohne GitHub-Anmeldung öffnen: JSON muss
   direkt herunterladbar sein. Ein privater Release liefert dem Dot keinen
   anonymen Zugriff, selbst wenn der Eigentümer ihn im Browser sehen kann.

Der Workflow baut/veröffentlicht Firmware, sendet aber niemals Befehle an
Geräte oder HA. Die manuelle Herstellerprüfung mit `tools/check_upstream.py`
bleibt ein eigener Entwicklungsschritt und ist nicht Teil dieses Workflows.

### Einmaliges Geräteupdate und anschließende Bedienung

1. Die bereitgestellte **AirDot-v1.5.11-rk.5.firmware.ota.bin** herunterladen.
2. Am bisher laufenden Dot wie gewohnt die Taste kurz halten, Geräte-Setup
   öffnen und diese OTA-Datei auswählen. Kein Factory-Image verwenden.
3. Nach Neustart Firmwareversion rk.5 prüfen. Künftig öffnet
   `http://<lokale-Dot-Adresse>/firmware` den Dateiupload ohne Tastendruck.
4. In HA **Einstellungen → Geräte & Dienste → ESPHome → AirDot** öffnen.
   Nach der Wiederverbindung erscheinen **Firmware prüfen** und **Firmware**.
   Den Prüfbefehl ausdrücklich betätigen; falls eine neuere freigegebene
   Version angezeigt wird, deren Hinweise lesen und **Installieren** wählen.
5. Diese Schritte gelten für Kress und Vogt identisch. Nur das jeweilige lokale
   HA-Gerät sowie optionale PV-/Kameraquellen unterscheiden sich. Für Bedienung
   von außerhalb das bereits erreichbare jeweilige HA verwenden.

Optionale zusätzliche Browserprüfung der tatsächlichen Uploadseite, mit
Node.js/Playwright und installiertem Chromium:

```bash
AIRDOT_TEST_BROWSER=/usr/bin/chromium node tools/test_update_browser.cjs
```

Dabei werden sämtliche Geräteanfragen simuliert; keine Verbindung zu einem Dot.

Prüfstatus, Imagegröße und Hash nach dem Bau in `build-info.json` festhalten.
Eine Quellprüfung/Simulation bestätigt weder den Gerätezustand noch den
öffentlichen Releaseabruf oder die erfolgreiche OTA am echten Dot. Die letzte
vom Nutzer belegte Laufversion bleibt rk.2, bis ein neuer Gerätebeleg vorliegt.

## Kreisübersicht und optionale PV-Batterie ab rk.4

Der Nutzer ersetzt die zuvor vorbereiteten Warnwertzeilen durch eine runde
Übersicht nach dem GitHub-Entwurf: alle Ampeln außen, bei guten Luftwerten
Raumtemperatur in der Mitte, sonst ein schlechtester Wert mit Zahl und Chart.
Eine optionale PV-Batteriegrafik mit Prozentwert und kleinem Trend soll unter
Temperatur/Feuchte und Datum/Uhrzeit passen, zunächst auch für später RaspiVogt.

### Statusring und Mitte

- Fünf breite, abgerundete Farbsegmente bleiben in jedem Innen-Modus sichtbar.
  GUT/Grün wird hier wieder gezeigt. Der fokussierte Messwert erhält ein breiteres
  Segment und einen farbigen Namen, alle anderen Farben bleiben erkennbar.
- Alle sieben bisher nativ vom Fokus überwachten Luftwerte bleiben erfasst.
  PM1/PM2.5 teilen das erste Partikelsegment, PM4/PM10 das zweite; jeweils die
  schlechtere Gerätestufe bestimmt Farbe **und Namen**. Bei gleicher Stufe hat
  ein bereits fokussierter Partner Vorrang. Dadurch bleibt kein Ring grün,
  während ein von ihm repräsentierter Partikelwert den Fokus auslöst.
- Sind alle sieben Luftwerte gültig und GUT, steht die Temperatur groß in der
  Mitte (Schriftgröße 80), darunter Feuchte und Datum/Uhrzeit. Druck und die
  einzelnen vollständigen Messwertseiten bleiben über die Seitenauswahl erreichbar.
- Ab MÄSSIG/Gelb/Stufe 1 zeigt die Mitte den schlechtesten Wert mit Einheit,
  kleinerem Status/Handlungstext und **60-Minuten-Trend**. Gleiche Stufen halten
  den bisherigen Fokus; kein periodisches Rotieren zwischen gleich schlechten
  Werten. Ein höherer Schweregrad erhält unmittelbar Vorrang.
- Ein fehlender Luftwert ist grau und `--`, kein guter Wert. Fehlen Werte,
  erscheint der gesunde Komfort-/PV-Modus nicht fälschlich als Entwarnung.
  Während der Sensor-Aufwärmzeit bleiben alle Segmente neutral; die Liste
  behauptet keinen gültigen Gesamtzustand.
- Der automatische Fokus von anderen Seiten springt weiterhin erst ab
  SCHLECHT/Stufe 2 an, zeigt dann aber diese Ringübersicht statt einer separaten
  Verlaufsseite ohne Ring. Die bisherigen Eintritts-/Freigabezeiten, manuelle
  Schlummerfunktion, Nachtbehandlung und Rückkehrseite bleiben erhalten.
  Luftqualitätswarnton weiterhin erst KRITISCH/Stufe 4 nach nativen Regeln.
- Der kleine rote Verbindungspunkt erscheint nur bei konfiguriertem, momentan
  fehlendem WLAN. Uhrzeit nutzt die gespeicherte lokale Zeitzonen-/Sommerzeit-
  Zuordnung und das vorhandene 12-/24-Stunden-Format; ohne gültige Zeit `--:--`.

Gestaltungsreferenz: [PR #34 von aguilaair](https://github.com/sensy-one/AirDot/pull/34),
geprüfter Kopf `965eecdffd1227099b8840f99aad697523711b3c` (geschlossen,
nicht gemergt). Übernommen wird die kreisförmige Komposition als eigene
Implementierung, kein vollständiger Merge des alten Hersteller-Forks. Die
Grafik-/Treiber-, Ruhemodus-, Radar- und sonstigen Fremdänderungen werden nicht
zusätzlich importiert. Lizenz und Herstellerhistorie bleiben erhalten.

### Optionale PV-Batterie aus Home Assistant

Neue Konfigurationsentität **PV Battery Display**, standardmäßig **aus**.
ESPHome speichert ihren Zustand über `RESTORE_DEFAULT_OFF`. Die bisherigen
Preference-Schlüssel, Kalibrierungen und Geräteeinstellungen werden nicht
geändert. Bei eingeschalteter Option und guten Luftwerten erscheinen:

- Eine gezeichnete Batteriegrafik mit proportionaler Füllung und **0–100 %**.
- Ein kleiner **6-Stunden-Trend** mit fester Skala 0–100 %.
- Raumtemperatur, Feuchte, Datum und Uhrzeit bleiben darüber sichtbar.

Neue native ESPHome-Aktion **update_pv_battery** mit `state_of_charge: float`
und `available: bool`. Sie überträgt ausschließlich einen Anzeigewert; sie
sendet keine Befehle an Batterie oder Wechselrichter. Im aktuellen Kress-Gerät
ist der erwartete HA-Aktionsname `esphome.airdot_82bb7c_update_pv_battery`;
die tatsächliche Registrierung in HA und Namen auf weiteren Geräten prüfen.

[Optionales HA-Automationsbeispiel](pv-battery.example.yaml): Quell-Entity und
ESPHome-Aktion ersetzen, Automation bewusst in HA anlegen und den Anzeigeschalter
einschalten. Sie sendet bei Sensoränderung, HA-Start und jede Minute. Auch bei
unverändertem SoC ist der Minutenimpuls nötig, um Aktualität zu bestätigen.
Die Beispielautomation und der Schalter werden hier nicht auf einer Hausanlage
aktiviert. **PV-/RaspiVogt-Entity ist noch nicht bekannt oder angebunden.**

Ungültige, nicht verfügbare oder mehr als **180 Sekunden** alte Daten zeigen
`-- %` und eine graue Grafik; echte 0 % und 100 % bleiben unterscheidbar.
Ein fehlender Wert wird nicht in eine leere Batterie mit 0 % umgedeutet.
Luftwert-Fokus verdrängt das Batteriefeld, erhält aber sämtliche Ringfarben.
Nach Geräte-Neustart ist der SoC zunächst unbekannt und wird aus HA neu gespeist.

### Verlauf, Ressourcen und Prüfgrenzen

Die Szene nutzt genau einen dauerhaft registrierten LVGL-Zeichenaufruf. Gleiche
Frames, auch mit fehlenden Werten, erzeugen keine erneute Invalidierung und
keine wachsende Widget-/Callbackliste. Heller und dunkler Modus werden unterstützt.
Es gibt keinen zusätzlichen Bild- oder Display-Backbuffer.

Lufttrends: pro Messwert 61 Minutenplätze, jeweils letzter Messwert oder
fehlender Zustand je Minute.
PV: 73 Plätze im Abstand von fünf Minuten. Feste Grenzen und monotone 64-Bit-
Zeit verhindern Speicherwachstum und Zeitzonen-/Millis-Überlaufprobleme.
Fehlende Zeitabschnitte bleiben Lücken; keine vorgetäuschten Nullwerte oder
Verbindung über Lücken. Lufttrend skaliert auf seine Werte mit Mindestspanne
(CO₂ 100 ppm, Partikel 5 µg/m³, Indizes 10), PV immer auf 0–100 %.
Verläufe liegen nur im RAM und bauen sich nach Neustart neu auf; kein
ausgelesener HA-Verlauf und kein Langzeitarchiv im Gerät.

Die Softwareprüfungen umfassen alle **279.936** Kombinationen der sieben
Messwertstufen, Priorität und Gleichstände, Partikelsegment-Zuordnung, Warmup,
Zeitlücken/Überlauf, SoC-Gültigkeit/Alter, echte leere/volle Batterie,
unveränderte Sensorfilter/Kalibrierung/Detailverläufe und native Tonregeln.
Der echte Szenencode wird mit instrumentierten LVGL-Zeichenfunktionen unter
AddressSanitizer/UndefinedBehaviorSanitizer getestet. Die Vorschau verwendet
genau diese Zeichenbefehle und die im Firmwarebau erzeugten Glyphen. Neun
Szenenvarianten werden dabei auf Schriftbreite und Kreisrand geprüft; die
Beispielbilder sind **keine Aufnahme des Hausgeräts**. Hardware-/Dauertest offen.

Nach erfolgreichem Build:

```bash
.venv/bin/python tools/preview_indoor.py --output /tmp/AirDot-Ring-Vorschau.png
```

## Größere Innenübersicht ab rk.3

Die folgenden Angaben dokumentieren die zuvor vorbereitete rk.3-Zeilenansicht.
Der nachfolgende Nutzerauftrag ersetzt sie durch die oben beschriebene rk.4.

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
und den [Vergleich des neuen Firmwarestands](https://github.com/simonbl778/airdot-kress/compare/v1.5.11...v1.5.11-rk.4).
Diese Links sind in der README sichtbar hinterlegt. Neue offizielle
[Releases](https://github.com/sensy-one/AirDot/releases) werden weiterhin
bewusst manuell geprüft; die Referenz führt keine Übernahme aus.

Die Herstellerbasis prüft automatisch alle sechs Stunden auf neue Releases;
eine Installation erfolgt laut Hersteller erst nach Bestätigung. Bis rk.4 waren für den
eigenen Stand sowohl die Hersteller-Update-Entität als auch ihr Manifest-Verweis
und der HTTP-Download-OTA-Weg entfernt. Ab rk.5 gibt es stattdessen den eigenen,
ausschließlich manuell bedienten Releasekanal; die Herstellerquelle bleibt
entfernt. Lokaler Web-Dateiupload und natives ESPHome-OTA bleiben erhalten. Es gibt keinen Zeitplan,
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

### Gewünschter Updatezugang ohne physischen Knopf

Weitere Nutzerrückmeldung vom 25.12.2026: Für jeden Browser-Upload erst die
AirDot-Taste zum Öffnen des Einrichtungsmodus halten zu müssen, ist lästig.
Quellprüfung: Der Setup-Webserver wird bisher nur für das Portal gestartet,
der Handler akzeptiert Anfragen nur bei aktivem Portal, nach zehn Minuten
ohne Aktivität wird es geschlossen. Native ESPHome-Netzwerk-OTA ist dagegen
ein eigener, technisch nicht an diese Taste gebundener Uploadweg.

Ein jederzeit im Heimnetz erreichbarer Browser-Updatezugang wäre eine separate
Ergonomieänderung. Dafür nur die Verwaltungs-/Uploadseite bereitstellen und
die bestehenden Upload-Vorbereitungen erst nach Dateiauswahl/Uploadstart
aktivieren. Nicht einfach den ganzen Einrichtungsmodus dauerhaft setzen:
dieser begrenzt normale Onlinefunktionen und unterdrückt Kameraeinblendungen.
Automatische Herstellerchecks/-downloads sollen weiterhin ausgeschaltet bleiben.
**Nachfolgend vom Nutzer ausdrücklich für die nächste Version beauftragt.
In rk.5 implementiert; rk.4 behält historisch den bisherigen Browser-Zugang per Taste.**

<a id="fernupdates-über-raspi-tailscale-oder-github"></a>

### Historische Fernupdate-Optionen bis rk.4

Weitere Nutzerfrage vom 25.12.2026: Updates von außerhalb durchführen, obwohl
der Dot selbst kein Tailscale-Knoten ist; Raspi als Brücke/Dateianbieter und
öffentliches GitHub als mögliche Quelle. Es wurden weder Netzwerkeinstellungen
noch Sichtbarkeit des Repositories oder Gerätefirmware geändert.

- **Tailscale-Subnet-Router:** Der vorhandene Pi-Tailscale-Knoten kann den
  Zugriff auf LAN-Geräte vermitteln, siehe [offizielle Anleitung](https://tailscale.com/kb/1019/subnets).
  Beispielweg: Handy/PC → Tailscale → Pi → AirDot 192.168.178.84. Der Dot
  benötigt keinen eigenen Tailscale-Client. Für diesen Zweck wäre eine einzelne
  Hostroute `192.168.178.84/32` ausreichend; Weiterleitung, Routenfreigabe und
  passende Tailnet-Zugriffsregeln müssen bewusst eingerichtet werden. Der
  gespeicherte Raspi-Inventarstand hat `AdvertiseRoutes: null`, die bestehende
  Tailscale-Anleitung nennt keine Routenfreigabe. Kein aktueller Live-Nachweis.
  Der Browser-Tastenzwang wird durch Routing allein nicht entfernt; dafür ist
  die oben beauftragte Firmwareänderung relevant.
- **Pi als OTA-Sender:** Eine fertig auf PC/Cloud/CI gebaute `.firmware.ota.bin`
  wird auf dem Pi bereitgelegt. Der Pi sendet sie im LAN an den Dot über dessen
  native ESPHome-OTA-Schnittstelle. `packages/core/ota.yaml` enthält diese
  weiterhin; der rk.4-Bau konfiguriert Port **3232**. Dieser Weg ist vom
  Browser-/Einrichtungsmodus getrennt und nicht an die Gerätetaste gebunden.
  Ein passendes Uploadwerkzeug beziehungsweise eine bedienbare Update-Brücke
  auf dem Pi ist bisher nicht eingerichtet oder am Hausgerät getestet. Den
  aufwendigen Firmwarebau weiterhin auf PC/Cloud/CI lassen.
- **Dot lädt selbst herunter:** Möglich wäre ein manuell gestarteter Download
  von einer LAN-Dateiquelle auf dem Pi oder einem GitHub-Release. Dafür braucht
  es ein fertig gebautes OTA-Image und eine Download-/Versionsfunktion im Dot.
  Der damalige eigene Stand bis rk.4 enthält bewusst kein HTTP-Download-OTA und keinen
  automatischen Hersteller-Updater. Das Veröffentlichen von Quellcode allein
  erzeugt keinen Geräte-Updater. Ein manuell gestarteter Download ist von einer
  automatisch installierten neuen Version zu unterscheiden; die bisherige
  manuelle Versionsprüfung/-freigabe bleibt maßgeblich.

Das AirDot-Repo muss für die Pi-Brücke nicht öffentlich sein. Ein Pi kann eine
geprüfte Datei erhalten oder mit eigenem passenden GitHub-Zugang beschaffen;
dafür keinen GitHub-Token in die Firmware einbauen. Öffentliche Releases wären
eine optionale Verteilung, bisher nicht eingerichtet. Der damalige Checkout bis rk.4
hatte keine GitHub-Actions-Workflows. Fertige geprüfte OTA-Dateien wurden bisher
im Chat geliefert; die Tags/Quellen und Prüfnachweise liegen im Repo.

`LICENSE.txt` erlaubt ausdrücklich Publizieren/Verteilen für originale
SENSY-ONE-Hardware unter der eingeschränkten nichtkommerziellen, hardware-
gebundenen Lizenz; Herstellerangaben und Lizenztext müssen erhalten bleiben.
Die Sichtbarkeit wurde nicht geändert. Vor einer tatsächlichen Veröffentlichung
auch die eigenen Notizen und Git-Historie auf persönliche Angaben prüfen.

Freigegebener [GitHub-Release rk.5](https://github.com/simonbl778/airdot-kress/releases/tag/v1.5.11-rk.5)
vom **26.12.2026**: [vollständiger manueller Workflow erfolgreich](https://github.com/simonbl778/airdot-kress/actions/runs/51917942049),
einschließlich aller 43 Tests, frischem vollständigem Build, tatsächlicher
Imageprüfung und Veröffentlichung aus Commit
`15c50fb7cfac13f4026193d90a9626706d560f72`. Öffentliche OTA-Datei erneut
heruntergeladen und unabhängig geprüft: **1.833.376 Bytes**, SHA-256
`4fedd015ebbbcedc0d51468b03f7b18c42a82e901c4a848b66b2737b27cc2b8a`.
Latest-Manifest öffentlich HTTP **200**, zwei Weiterleitungen, bekannte
Inhaltslänge **550 Bytes**; liegt innerhalb der fünf erlaubten Weiterleitungen.
MD5 im Manifest, SHA-256-Datei, Build-Info und gültiges natives ESP32-S3-Image
passen exakt zu dieser Datei. Sechs Release-Dateien einschließlich Hersteller-
lizenz vorhanden; weder Entwurf noch Vorabversion. **Diese veröffentlichte
Datei für das einmalige manuelle Update beider Häuser verwenden.**

Lokaler Kontrollbau **rk.5**, am **26.12.2026** vollständig mit ESPHome 2026.7.0,
PlatformIO und ESP-IDF 5.5.4 gebaut und als ESP32-S3-OTA geprüft:
**1.833.376 Bytes**, SHA-256
`8bb7f54b8a3688046352b4475ca0c00aeb0dc0368cc7e921cee81b67361c9582`.
Datei: `AirDot-v1.5.11-rk.5.firmware.ota.bin`. **43 Tests bestanden**,
zusätzlich Browserprüfung der tatsächlichen Uploadseite auf Handygröße mit
simulierten Geräteanfragen: kein Befehl beim Öffnen, explizite Uploadreihenfolge,
Erfolg und Fehler mit Wiederholung. Natives ESP-Image mit gültiger Prüfsumme,
gültigem Validierungshash und passender ESP32-S3-Kennung. Statisch 74.472 Bytes
RAM, Programm 1.832.967 Bytes Flash; dynamischer Heap nicht am Gerät gemessen.
Lokaler Firmwarequellstand `15c50fb7cfac13f4026193d90a9626706d560f72`;
GitHub baut aus derselben Firmwarequelle ein eigenes zeitgestempeltes Image.
Die zu jedem Release gehörende Build-Info nennt dessen eigenen Hash/Commit.
Keine Gerätefirmware, HA-Konfiguration, Ausgänge oder Netzwerkeinstellungen
bei der Entwicklung verändert. GitHub-Release/Workflow und öffentlicher Abruf sind wie oben separat bestätigt.
Der lokale Kontrollbau hat wegen des anderen Bauzeitpunkts einen eigenen Hash.

Vorheriger Stand **rk.4**, am 25.12.2026 vollständig mit ESPHome 2026.7.0,
PlatformIO und ESP-IDF 5.5.4 gebaut und als ESP32-S3-OTA geprüft:
**1.814.480 Bytes**, SHA-256
`68f638a12f4859fad38fdf0b3dae60dd952394461a0b08776f73fade52a08cac`.
Datei: `AirDot-Kress-v1.5.11-rk.4.firmware.ota.bin`.
**34 Tests bestanden**, gültige Image-Prüfsumme und gültiger Validierungshash;
passt in die 8.126.464-Byte-OTA-Partition. Hersteller-Netzwerkhook und native
CO₂-Druckkorrektur im erzeugten Quelltext geprüft; keine Hersteller-Update-
Komponente oder HTTP-Download-OTA eingebunden. Statisch 73.296 Bytes RAM,
Programm 1.814.075 Bytes Flash; dynamischer Laufzeitheap nicht am Gerät gemessen.
Quellstand `3655ce5f88e81427e84cf6a68681c9c9ec7cd67a`, Details in
`build-info.json`. Noch nicht zum Gerät übertragen oder am Display geprüft.

Vorheriger Stand **rk.3**, am 25.12.2026 vollständig mit ESPHome 2026.7.0,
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

Bei den historischen Ständen bis rk.4 die `.firmware.ota.bin` im lokalen
Geräte-Setup auswählen; ab rk.5 gelten die oben beschriebenen zusätzlichen
Updatewege über HA oder `/firmware`.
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
