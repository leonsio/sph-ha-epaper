# Schulportal Hessen auf E-Paper

ESPHome-Dashboards für Schulportal Hessen, Wetter und Smart Home über Home Assistant.

| Konfiguration | Display | Bedienung |
| --- | --- | --- |
| [SPH TRMNL 7.5 DIY](sph-trmnl-7.5-diy.yaml) | 7,5 Zoll, 800 × 480 Pixel | 3 Tasten |
| [Seeed Studio reTerminal E1003](sph-reterminal-e1003.yaml) | 10,3 Zoll, 1872 × 1404 Pixel | Touchscreen und 3 Tasten |

## Voraussetzungen

- Home Assistant mit ESPHome-Integration und ESPHome Device Builder oder CLI.
- [sph-ha](https://github.com/leonsio/sph-ha) über HACS installieren und für das jeweilige Kind einrichten.
- WLAN, API-Verschlüsselungsschlüssel und Internetzugang beim Kompilieren (Google Fonts).

## Gemeinsame Einrichtung

1. Die gewünschte Konfiguration nach `/config/esphome/` kopieren.
2. [secrets.yaml.example](secrets.yaml.example) als `secrets.yaml` speichern und `wifi_ssid`, `wifi_password` und `API` eintragen. Das voreingestellte Fallback-AP-Passwort ändern. Zugangsdaten nicht einchecken.
3. `child_name` und `child_short` passend zu den sph-ha-Entity-IDs setzen; beim DIY-Display auch `school_class`.
4. Die lokalen Schriftdateien in `/config/esphome/fonts/` ablegen:
   - `NotoSans-Bold.ttf` (DIY)
   - `NotoSansMono-ExtraBold.ttf`
   - `MaterialDesignIconsDesktop.ttf`
   
   Bezugsquellen: [Noto Fonts](https://fonts.google.com/noto), [Material Design Icons](https://pictogrammers.com/library/mdi/).
5. Die benötigten Home-Assistant-Entities prüfen. Bei abweichenden Namen die Konfiguration anpassen.
   - sph-ha: `sensor.stundenplan_<name>_<kürzel>_json`, `sensor.mein_unterricht_<name>_<kürzel>_json`, `sensor.lerngruppen_<name>_<kürzel>_json`, Vertretungsplan; JSON-Attribut `json`.
   - Wetter: `sensor.maxim_epaper_wetter` ([Template](weather_template.example)).
   - Sonne: `sensor.sun_next_rising`, `sensor.sun_next_setting` (ISO-8601).
   - DIY: Feiertagskalender `calendar.deutschland_he`.
6. Konfiguration in ESPHome validieren, kompilieren und installieren. Erstinstallation per USB, anschließend OTA-Updates.

## SPH TRMNL 7.5 DIY

Startseite mit Uhrzeit, Wetter, Hausaufgaben, den nächsten Arbeiten und Tagesstundenplan; Wochenstundenplan mit A/B-Wochen sowie Wetterseite.

![7,5-Zoll-DIY-Display mit schwarzem Rahmen](docs/images/trmnl-75-diy-start.jpg)

### Hardware

ESP32-S3 (Arduino), Waveshare 7,5-Zoll-E-Paper, ESPHome-Modell `7.50inV2p`, Querformat.

| Funktion | GPIO |
| --- | --- |
| SPI CLK / MOSI | 7 / 9 |
| Display CS / DC / RESET / BUSY | 44 / 10 / 38 / 4 (BUSY invertiert) |
| Taster Start / Wochenplan / Wetter | 2 / 3 / 5 (Pull-up, gegen GND) |
| Batteriespannung / Battery Enable | 1 / 6 |

Die GPIO-Belegung und Akkukalibrierung bei abweichender Hardware anpassen.

```sh
esphome config sph-trmnl-7.5-diy.yaml
esphome compile sph-trmnl-7.5-diy.yaml
```

Gerätename: `sph-trmnl-75-diy`. Beim Umstieg vom bisherigen Namen `maxim-epaper` den ersten OTA-Upload über die bisherige IP-Adresse (ggf. vorübergehend mit `wifi.use_address`) ausführen und die Gerätezuordnung in Home Assistant prüfen.

## Seeed Studio reTerminal E1003 mit Touchscreen

- **Schule:** Übersicht des nächsten Schultags, Wochenstundenplan, Vertretungen, Hausaufgaben, Arbeiten und Ferien-Countdown.
- **Start / Home:** Hausübersicht, Müllabfuhr, Haushaltsgeräte, Einkaufsliste, Raumsteuerung, Energie und Solar.
- **RMV / Wetter:** Abfahrten und Wettervorhersage.

![E1003 im weißen Rahmen mit Wochenstundenplan](docs/images/e1003-wochenstundenplan.jpg)

<img src="docs/images/e1003-schuluebersicht.jpg" width="640" alt="E1003 im weißen Rahmen mit Schulübersicht">

### Installation

ESPHome ab 2026.9.0, ESP-IDF, 16 MB Flash und PSRAM.

Zusätzlich zur gemeinsamen Einrichtung folgende Dateien unter `/config/esphome/` mit unveränderter Verzeichnisstruktur ablegen:

- `sph-reterminal-e1003.yaml`
- `packages/e1003/` und `components/` (komplett)
- `screensaver_ui.h`, `it8951_native_gray4.h`, `epaper_home_ui.h`, `esp32_sleep_helpers.h`
- `icons/` mit den lokalen Bilddateien laut [assets.yaml](packages/e1003/assets.yaml)

Entity-Substitutionen in der Hauptdatei und weitere HA-Quellen in [core.yaml](packages/e1003/core.yaml) an die eigene Installation anpassen. Für Updates immer auch Pakete, Komponenten und Header übernehmen.

```sh
esphome config sph-reterminal-e1003.yaml
esphome compile sph-reterminal-e1003.yaml
```

### Home-Assistant-Pakete

Je nach aktivierten Ansichten die benötigten Pakete nach `/config/packages/` kopieren (HA-Paketfunktion aktivieren), Quell-Entities anpassen und Templates neu laden.

| Paket | Funktion |
| --- | --- |
| [epaper_modules_package.yaml](packages/epaper_modules_package.yaml) | Datenbedarf aller E1003-Displays |
| [epaper_start_package.yaml](packages/epaper_start_package.yaml) | Start-Dashboard |
| [epaper_home_package.yaml](packages/epaper_home_package.yaml) | Haussteuerung |
| [epaper_energy_package.yaml](packages/epaper_energy_package.yaml) | Energiefluss |
| [epaper_rmv_package.yaml](packages/epaper_rmv_package.yaml) | RMV-Abfahrten |
| [epaper_maxim_termine_package.yaml](packages/epaper_maxim_termine_package.yaml) | Schultermine (optional) |

**Datenabruf je Display**
Nach Änderungen an den Navigationsschaltern startet das E1003 nach fünf Sekunden und Abschluss des laufenden Refreshs neu. Home umfasst Räume, Energie und Solar. Maxim benötigt auch Tageswetter. Die aktivierte Screensaver-Uhr nutzt Temperatur, Wetterzustand und das Start-Paket für Müll und Geräte.

Damit auch Home Assistant ungenutzte Pakete pausiert, alle E1003 aktualisieren, `epaper_modules_package.yaml` und die verwendeten Pakete gemeinsam einspielen und HA neu starten. `sensor.epaper_datenbedarf` bündelt die Anforderungen aller verbundenen Displays. Die Diagnose-Entitäten müssen auf `e1003_datenmodule` enden (optionaler Zahlensuffix). Sind alle Displays offline, ist der Bedarf `idle`. Ohne erkannte Diagnose-Entitäten bleibt das bisherige Verhalten erhalten. Gemeinsame Quellen wie SPH, Wetter und Energiezähler laufen unabhängig weiter.

Waste Collection Schedule 2.x und 3.x werden unterstützt. Kalender und Sensoren werden automatisch erkannt; bei mehreren Standorten können die Listen `waste_calendar_entities` und `waste_sensor_entities` im Start-Paket begrenzt werden.

Für interaktive Funktionen die benötigten ESPHome-Aktionen in Home Assistant zulassen.

### Einstellungen in Home Assistant

| Einstellung | Standard |
| --- | --- |
| Deep Sleep | Ein, 90 s Leerlauf, Timer-Wakeup nach 60 min |
| Cleanup beim Booten | Ein |
| Full Refresh bei Seitenwechsel | Aus |
| Full Refresh Intervall | Aus |
| Screensaver | Aus; Bild, digitale oder analoge Uhr |
| Navigation | Hauptseiten und zugehörige HA-Abos ein-/ausschalten |

Bilder im Format PNG, BMP oder Gray4 auf der SD-Karte ablegen. Details: [Screensaver-Anleitung](SCREEN_SAVER.md).

Weitere E1003-Geräte über eine Kopie der Haupt-YAML oder [wohnzimmer-epaper.yaml](wohnzimmer-epaper.yaml) einrichten. Pro Gerät `device_name`, `device_friendly_name` und `device_fallback_ssid` eindeutig setzen. Bei einer Namensänderung OTA zunächst über die bisherige IP-Adresse durchführen; geräteabhängige HA-Entities ggf. anpassen.
