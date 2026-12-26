# AirDot Kress – persönliche Firmware

Eigenes Repository: [simonbl778/airdot-kress](https://github.com/simonbl778/airdot-kress).

**Gemeinsame Firmware für Kress und Vogt:** Der Repositoryname bleibt bestehen;
beide Standorte sollen dieselbe OTA-Datei verwenden. Hausbezogene HA-Datenquellen
werden im jeweiligen Hausprojekt zugeordnet. Der empfohlene gemeinsame Updateweg
und sein noch offener Umsetzungsstand stehen in den
[bestehenden Notizen](kress/NOTES.md#gemeinsame-firmware-für-kress-und-vogt).

**Offizielle Herstellerreferenz (upstream):**
[sensy-one/AirDot](https://github.com/sensy-one/AirDot).
Unsere festgehaltene Basis ist
[v1.5.11, Commit b3c34f3](https://github.com/sensy-one/AirDot/tree/b3c34f31861401dddec96ff7a420516fe7052309).

- [Unsere aktuellen Änderungen gegenüber der Herstellerbasis](https://github.com/simonbl778/airdot-kress/compare/v1.5.11...main)
- [Vergleich des vorbereiteten Firmwarestands v1.5.11-rk.5](https://github.com/simonbl778/airdot-kress/compare/v1.5.11...v1.5.11-rk.5)
- [Offizielle Hersteller-Releases und Änderungsbeschreibungen](https://github.com/sensy-one/AirDot/releases)

Eigener Stand **v1.5.11-rk.5** für originale SENSY-ONE-AirDots:
Innenübersicht mit farbigen Statussegmenten im Kreis. Bei guten Luftwerten
große Raumtemperatur, Feuchte, Datum/Uhrzeit und optional eine PV-Batterie
mit Prozentwert und Trend. Ab Gelb steht der schlechteste Luftwert mit Zahl
und Verlauf in der Mitte; die äußeren Segmente bleiben sichtbar. Kamerabilder ohne
Rücksprung zur Innen-Seite aktualisieren, Fokus ab SCHLECHT und
Luftqualitätswarnton erst bei KRITISCH. Firmwarepflege
bewusst manuell. Eigener GitHub-Updatekanal mit explizitem Prüfen/Installieren in
Home Assistant; Browser-Dateiupload über `/firmware` ohne physischen Knopf.
Kein automatischer Hersteller-Updatecheck oder OTA-Download.

[Eigene Änderungen, Build, Prüfung und Updateablauf](kress/NOTES.md) ·
[Herstellerbasis und geschützte Bereiche](kress/upstream.json) ·
[Arbeitsregeln für spätere KI-/Modellwechsel](AGENTS.md)

Vorbereitung auf Nutzerauftrag vom 25.12.2026. **Nutzerfoto um 20:15 bestätigt
v1.5.11-rk.2 am Hausgerät. rk.5 ist ein separat bereitzustellendes manuelles
OTA-Update; die neue Darstellung ist noch am echten Gerät zu prüfen.**
Details und Layout-Vorschau-Werkzeug stehen in den eigenen Notizen.
Der Ring greift die Gestaltungsidee aus [aguilaairs PR #34](https://github.com/sensy-one/AirDot/pull/34)
auf. Die optionale PV-Datenquelle ist noch nicht mit einer Hausanlage verbunden;
Einrichtung und [HA-Beispiel](kress/pv-battery.example.yaml) stehen in den Notizen.
[GitHub einmal einrichten und gemeinsames Update installieren](kress/NOTES.md#github-einmal-einrichten).
Die nachfolgende Herstelleranleitung
beschreibt teilweise Funktionen der unveränderten Herstellerfirmware.
Für Updates dieses persönlichen Stands gilt ausschließlich `kress/NOTES.md`.

---

<a href="https://sensy-one.com/products/airdot-white"><picture><source media="(prefers-color-scheme: dark)" srcset=".github/logo-dark.svg"><img alt="Sensy-One" src=".github/logo-light.svg" height="40"></picture></a>

# AirDot

[![Firmware](https://img.shields.io/github/v/release/sensy-one/AirDot?style=for-the-badge&label=official%20firmware&color=2EA44F)](https://github.com/sensy-one/AirDot/releases/latest) [![Home Assistant](https://img.shields.io/badge/Home%20Assistant-ESPHome%20%7C%20MQTT-18BCF2?style=for-the-badge&logo=homeassistant&logoColor=white)](#get-started) [![Homey Pro](https://img.shields.io/badge/Homey%20Pro-app-7B61FF?style=for-the-badge)](https://homey.app/a/com.sensy-one/) [![Discord](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fdiscord.com%2Fapi%2Fv9%2Finvites%2FTB78Wprn66%3Fwith_counts%3Dtrue&query=%24.approximate_member_count&suffix=%20members&label=Discord&logo=discord&logoColor=white&color=5865F2&style=for-the-badge)](https://discord.com/invite/TB78Wprn66)

## Welcome

<p align="center"><img src="https://sensy-one.com/cdn/shop/files/airdot-white-home-overview.png?width=600" alt="AirDot" width="220"></p>

AirDot shows the air in your room on a round colour display: one clear status, what to do about it, and a history page for every measurement. It works on its own without Wi-Fi, or connects locally to Home Assistant and Homey Pro, or to your own MQTT broker, with no cloud account. It comes in black and white, and both run the same firmware.

This repository holds the firmware and the setup guide. For specifications, see the product page for the [AirDot (Black)](https://sensy-one.com/products/airdot) or the [AirDot (White)](https://sensy-one.com/products/airdot-white).

## Get started

### What you need

- AirDot and the included USB-C cable.
- A 5 V USB-C power supply.
- A 2.4 GHz Wi-Fi network, if you want to connect AirDot. 5 GHz networks are not supported. AirDot also works without Wi-Fi.
- A phone, tablet or computer with a web browser.
- One or more of these:
  - Home Assistant with the ESPHome integration.
  - Homey Pro with the [SENSY-ONE app](https://homey.app/a/com.sensy-one/).
  - An MQTT broker.
- AirDot and your Home Assistant or Homey Pro on the same local network.

### 1. Power on

1. Connect AirDot to the 5 V USB-C power supply with the included cable.
2. Wait until the display shows **Choose language**.
3. Short-press the action button to move to the next language.
4. Hold the action button to confirm your choice.
5. The display shows **Set up AirDot** with the name of its setup network. Leave the button alone now: holding it on this screen selects **Later** and closes the setup network. If it happens, hold the button again to reopen setup.

### 2. Connect to your network

1. On your phone, tablet or computer, open the Wi-Fi settings and join the network shown on the display. It is called `airdot-` followed by six characters from its MAC address, for example `airdot-a1b2c3`. It has no password.
2. Open `http://192.168.4.1` in your browser. The **Set up AirDot** page opens.
3. Under **Connection**, select your 2.4 GHz network from **Wi-Fi network** and enter the **Wi-Fi password**. If you do not want to use Wi-Fi, select **Continue without Wi-Fi** instead.
4. Under **Integrations**, turn on what you want to use. [Step 3](#3-add-to-home-assistant), [step 4](#4-add-to-homey-pro) and **Optional: Connect to MQTT** under [Optional steps](#optional-steps) explain each option. You can also come back to this later.
5. Check the other sections, such as **Time**, **Location** and **Alerts**. You can leave them at their defaults.
6. Select **Save** from a device that uses your local time zone. AirDot takes its time zone, including daylight saving time, from the browser you save with.
7. AirDot shows **Connecting** while it tests your Wi-Fi details, for up to 60 seconds. When it works, the display shows **AirDot is set up** and then opens the overview. If the connection fails, AirDot goes back to the setup screen so you can correct the network or password.

To change settings later, hold the action button for about 1 second. When AirDot is on your Wi-Fi, the display shows **Open AirDot setup in your browser:** with a local address, for example `http://192.168.1.42`. Open that address on a phone, tablet or computer on your network. Without Wi-Fi, AirDot starts the `airdot-` setup network again and you use `http://192.168.4.1`. After first-time setup, the setup page closes on its own after 10 minutes without activity.

### 3. Add to Home Assistant

Do not combine this step with MQTT discovery (**Optional: Connect to MQTT** under [Optional steps](#optional-steps)), or AirDot shows up twice.

1. Open AirDot setup: hold the action button for about 1 second and open the address shown on the display. Turn on **Home Assistant & Homey Pro** under **Integrations** and select **Save**. This option is off by default, and Home Assistant cannot find AirDot until you turn it on.
2. In Home Assistant, go to **Settings > Devices & services**.
3. Under **Discovered**, find AirDot as an ESPHome device and select **Add**.
4. Confirm. Home Assistant does not ask for an encryption key, because the firmware does not use one.
5. AirDot shows up as a device with its measurements and display controls. This personal firmware provides its own manual **Firmware** update entity and **Firmware prüfen** button; see [our update setup](kress/NOTES.md#github-einmal-einrichten).

If AirDot is not discovered, select **Add integration**, choose **ESPHome** and enter the IP address that AirDot shows when you open setup.

Your automations can also send messages and camera snapshots to the display through the ESPHome actions `show_display_alert` and `show_snapshot_alert`.

### 4. Add to Homey Pro

1. Install the [SENSY-ONE app](https://homey.app/a/com.sensy-one/) on your Homey Pro.
2. Make sure AirDot and Homey Pro are on the same local network.
3. Open AirDot setup: hold the action button for about 1 second and open the address shown on the display. Turn on **Home Assistant & Homey Pro** under **Integrations** and select **Save**. You do not need Home Assistant for this.
4. In the Homey app, go to **Devices**, select **+** and choose **SENSY-ONE**, then **AirDot**.
5. Select your sensor in the list and finish pairing.
6. The measurements appear in Homey. Setup is complete.

You can now use them in Flows and Insights. Flows can also show messages and camera snapshots on AirDot.

### Optional steps

<details>
<summary>Optional: Connect to MQTT</summary>

Only if you use your own MQTT broker.

If you already added AirDot in Home Assistant in [step 3](#3-add-to-home-assistant), do not also use MQTT discovery, or AirDot shows up twice.

MQTT works on its own and does not need the **Home Assistant & Homey Pro** option.

1. Open AirDot setup: hold the action button for about 1 second and open the address shown on the display. Turn on **MQTT** under **Integrations**.
2. Enter the **Server**: the IP address or host name of your broker.
3. Enter the **Port**. The default is `1883`.
4. Enter a **Username** and **Password** if your broker needs them.
5. If you want, enter a **Topic prefix**. If you leave it at the default `airdot`, AirDot uses its device name, for example `airdot-a1b2c3`, so several AirDots can share a broker without changes. If you type your own prefix, give each AirDot a different one.
6. Select **Save**.

AirDot publishes on the standard ESPHome topics, `<prefix>/<component>/<name>/state`, for example `airdot-a1b2c3/sensor/co2/state`, and listens for commands on `.../command`. The prefix is the device name unless you set your own. Home Assistant MQTT discovery is on, so Home Assistant with the MQTT integration picks AirDot up automatically.

</details>

## Firmware updates – manual for AirDot Kress

This personal firmware has **no scheduled release check or automatic install**.
From rk.5, our own GitHub releases can be checked and installed explicitly
through Home Assistant. The local `/firmware` upload page works without the
physical button. The official manufacturer updater remains disabled.

Check official releases deliberately on the development computer:

```bash
python3 tools/check_upstream.py
```

Read the report and compare official changes with our snapshot, warning,
settings and networking changes before deciding whether to merge. The tool
never merges or installs firmware. The official
[release page](https://github.com/sensy-one/AirDot/releases) is a reference,
not an automatic update source for this device.

After an accepted source update, run the tests and a complete build described
in [our notes](kress/NOTES.md), verify the OTA image and its checksum, then
publish the reviewed common release or select its `.firmware.ota.bin` at
`http://<device-address>/firmware`. Updating an older firmware to rk.5 once
still uses its existing button/setup upload. Keep power connected until the
update completes. See [GitHub setup and first update](kress/NOTES.md#github-einmal-einrichten).
Normal OTA preserves the existing preference keys; it is not a settings backup.

An official image replaces our custom behavior. Factory/USB recovery is a
separate recovery operation; do not erase the device for a normal OTA update.

---

Questions or ideas? Join the community on Discord or open an [issue](../../issues).

[![Join our Discord](https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fdiscord.com%2Fapi%2Fv9%2Finvites%2FTB78Wprn66%3Fwith_counts%3Dtrue&query=%24.approximate_member_count&suffix=%20members&label=Join%20our%20Discord&logo=discord&logoColor=white&color=5865F2&style=for-the-badge)](https://discord.com/invite/TB78Wprn66)

[sensy-one.com](https://sensy-one.com) · [Licence](LICENSE.txt)
