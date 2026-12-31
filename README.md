<div align="center">

# ReSpeaker XVF3800 Plus

**Adaptive audio · Independent Assist volume · Optional mmWave presence**

An independent ESPHome extension for the Seeed Studio reSpeaker XVF3800 USB 4-Mic Array with XIAO ESP32-S3 and Home Assistant.

![Status](https://img.shields.io/badge/status-development-orange)
![Base](https://img.shields.io/badge/formatBCE-2026.12.6-blue)
![PLUM](https://img.shields.io/badge/PLUM-v1.1.0-purple)
![ESPHome](https://img.shields.io/badge/ESPHome-2026.12.3-00A2ED)
![Radar](https://img.shields.io/badge/LD2450-experimental-yellow)

[Features](#features) · [Power supply warning](#important-power-supply-connection) · [Installation](#installation) · [Configuration](#configuration) · [Optional radar](#optional-ld2450-presence-radar) · [Troubleshooting](#troubleshooting)

![Seeed Studio reSpeaker XVF3800 and XIAO ESP32-S3](https://files.seeedstudio.com/wiki/respeaker_xvf3800_usb/respeaker-banner.jpg)

*Hardware image: [Seeed Studio Wiki](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), unmodified.*

</div>

> [!IMPORTANT]
> This is a development project. The original, combined configuration has been used on the project author's hardware. The newly extracted GitHub package still requires validation, compilation and device testing. The LD2450 extension has not yet been tested on this board. No stable release is claimed.

## About

ReSpeaker XVF3800 Plus adds a configurable audio policy to formatBCE's voice satellite firmware, using AnotherMike-exe's PLUM Dynamic Volume package as its ambient-noise engine. The goal is to keep normal announcements, Assist conversations and priority audio from competing for the same volume setting.

The project is intended for the **original circular XVF3800 four-microphone board with the XIAO ESP32-S3**, not the reSpeaker Lite, Flex, 44 mm variant or Satellite1.

## Features

| Feature | Description |
| --- | --- |
| Ambient noise monitoring | PLUM measures the existing microphone audio stream and exposes relative sound level and RMS. |
| Adaptive volume | Adjusts idle media-player volume according to the ambient measurement, calibration, anchor and strength. |
| Quiet and loud calibration | PLUM's calibration controls establish the reference range for the room. |
| Independent Assist volume | Configurable day and night volume sliders, initially 85% and 60%. |
| Day/night schedule | Night begins at 22:00 and ends at 06:00 on weekdays or 07:00 on weekends, using Europe/Warsaw. |
| Volume restoration | After an Assist session, restores the previous volume when it still owns the setting; otherwise retains externally changed volume. |
| Priority coordination | A Home Assistant helper blocks Assist's fixed-volume acquisition and restoration during priority audio. |
| LED volume indication | Optional switch controlling the existing volume-change LED display. |
| Hardware integration | Uses the upstream formatBCE wake word, audio, DSP and LED functionality. |
| Optional LD2450 radar | Experimental, separate UART package for presence and target tracking. |

PLUM uses microphone channel 1 with software gain 1×. Its measurements are relative digital audio levels, not calibrated sound-pressure-level readings (dB SPL).

The project does not independently replace the XMOS firmware. The upstream formatBCE package retains its own DSP initialization and firmware handling.

## Architecture

```mermaid
flowchart TD
    M["XVF3800 audio / DSP"] --> E["XIAO ESP32-S3"]
    E --> P["PLUM ambient measurement"]
    P --> V["Adaptive idle volume"]
    E --> A["Assist day/night policy"]
    H["Home Assistant priority helper"] --> A
    V --> S["Media player"]
    A --> S
    E --> L["Optional volume LEDs"]
    R["LD2450 radar (optional)"] -. UART .-> E
    E --> HA["Home Assistant"]
```

## Hardware

![Original circular reSpeaker board and XIAO hardware overview](https://files.seeedstudio.com/wiki/respeaker_xvf3800_usb/xiao-xvf.jpg)

*Hardware image: [Seeed Studio Wiki](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), unmodified.*

- Seeed Studio reSpeaker XVF3800 USB 4-Mic Array (original circular board).
- Seeed Studio XIAO ESP32-S3.
- Suitable speaker or audio output hardware.
- A regulated 5 V supply with adequate capacity for all connected hardware.
- Home Assistant with ESPHome Device Builder.
- Optional: Hi-Link HLK-LD2450 mmWave radar.

### Important: power supply connection

> [!CAUTION]
> **Do not power the entire reSpeaker XVF3800 through the red-marked XMOS expansion header.** For a wired external supply, use the recommended 5 V and GND pads near the board's USB-C connector, shown in green. This precaution is for the original circular XVF3800 4-Mic Array with XIAO ESP32-S3.

<p align="center">
  <img src="assets/xvf3800-power-guide-v2.jpg" alt="Clean reSpeaker XVF3800 PCB photo with enlarged red XMOS expansion header warning and green 5 V and GND pads near USB-C" width="1000">
</p>

*Clean product photograph of the original circular board (shown without the XIAO module), sourced from [Botland](https://botland.com.pl/img/cms/products_28171/28171_2.jpg). Labels and detail crops were added for this project, using the [Seeed Studio hardware overview and pinout](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/#pin-out) as a reference. See the [original troubleshooting discussion and photograph](https://github.com/formatBCE/Respeaker-ESPHome-integration/issues/153#issuecomment-8213583806). This graphic expresses a precaution, not a confirmed diagnosis or an official manufacturer power-input rating.*

| Marking | Recommendation |
| --- | --- |
| 🔴 **Red — XMOS expansion header** | Do not connect an external 5 V supply here to power the whole board, even when using the pins labeled 5 V and GND. |
| 🟢 **Green — power connection near USB-C** | Recommended connection for a regulated external 5 V supply: 5 V (+) and GND (−). Check the printed labels and board revision before wiring. Alternatively, use the board's USB-C power input. |

#### Why avoid the expansion header as a power input?

- **Potential bypass of power-input protection.** The USB-C power-entry area has nearby components that warrant attention when evaluating the supply path. If the expansion header is connected downstream of any series protection or input filtering, injecting power there could bypass that circuitry. The exact functions and routing of those components have not been verified. In that case, supply transients or fault currents could reach the board's internal power rail more directly.
- **Unverified current path.** A 5 V label establishes the nominal rail voltage, not that the connector and its PCB traces are rated to carry the complete board and speaker-amplifier load. Excessive current through an unsuitable connection may cause voltage drops, overheating or resets. The current rating of this header as a whole-board power input has not been established.
- **Risk of damaging the I/O voltage domain.** VDDIO is adjacent to the 5 V area of the expansion header. It is not a 5 V power-input pin. A misplaced wire or solder bridge could expose the I/O supply or signal pins to an excessive voltage. The [XMOS XVF3800 datasheet](https://www.xmos.com/documentation/XM-014888-PC/pdf/xvf3800_datasheet_v3.2.1.pdf) specifies lower-voltage I/O supply domains (3.3 V and 1.8 V). Such a fault could damage the XMOS, XIAO or other connected circuitry.
- **Backfeeding between supplies.** Using a separate USB power source at the same time as an external supply can create unintended current paths unless appropriate power isolation is confirmed. Use only one power source.

> [!IMPORTANT]
> These are possible electrical risks, not confirmation that the red and green connections have different protection circuits. Seeed Studio stated that the schematic of this board was not publicly available in its [hardware discussion](https://github.com/Seeed-Studio/wiki-documents/discussions/2806). Without the schematic or measurements, the connection topology and the actual protection elements cannot be established.

#### Safe installation

- Use a regulated **5 V** power source with enough current capacity for the entire assembly. Never apply a higher USB-PD voltage directly to the board.
- Verify polarity using the PCB markings: 5 V (+) and GND (−).
- Disconnect the external power source before connecting USB to either the reSpeaker or XIAO for programming.
- Disconnect all power before soldering, moving wires or checking continuity. Never apply 5 V to VDDIO or signal pins.
- Refer to the [Seeed Studio hardware guide](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/) for board identification and pinout.

#### Experience from my own installation

In my earlier builds, I powered the boards through the red-marked expansion header, using the correct 5 V and GND polarity. I never connected two independent power sources at the same time. Some boards subsequently experienced I²C communication failures (SCL held LOW), DSP “No response”, loss of audio and LED ring problems.

I now use the green-marked power connection, and the replacement board has operated correctly in subsequent tests. My experience suggests that the earlier power connection may have contributed to the failures, but the actual cause has not been conclusively identified. The electrical assessment shared by [formatBCE, the author of the upstream integration](https://github.com/formatBCE/Respeaker-ESPHome-integration/issues/153#issuecomment-8215111647), supports using the green-marked connection as a precaution. There is no confirmed evidence that PLUM or the expansion header itself caused permanent damage.

### Compatibility target

| Component | Version |
| --- | --- |
| formatBCE voice satellite | 2026.12.6 |
| ESPHome | 2026.12.3 |
| PLUM Dynamic Volume | v1.1.0 |
| XMOS operating mode | I²S Master 48 kHz |
| XMOS firmware used in the original setup | 1.1.0 |
| XVF3800 Plus | Development candidate |

## Installation

1. Back up your complete working device YAML and firmware before changing anything.
2. Keep the existing device name, Wi-Fi credentials and encryption key.
3. Set the required Home Assistant priority helper as explained below.
4. Use this example in ESPHome Device Builder. It is a **development configuration** until the package has passed testing.

```yaml
substitutions:
  name: respeaker-xvf3800
  friendly_name: ReSpeaker XVF3800

packages:
  bce: "github://formatBCE/Respeaker-ESPHome-integration/config/common/respeaker-xvf-satellite-base.yaml@2026.12.6"

  xvf3800_plus: "github://pwirkus/ReSpeaker-XVF3800-Plus/packages/xvf3800-plus.yaml@main"

esphome:
  name: ${name}
  name_add_mac_suffix: false
  friendly_name: ${friendly_name}

api:
  encryption:
    key: !secret respeaker_api_key

wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password

ota:
  - platform: esphome
    encryption:
```

Set `respeaker_api_key` to your device's existing encryption key in the local ESPHome secrets manager. Never commit secrets, passwords or real API keys to this repository.

5. Run **Validate** first. Then compile without uploading and inspect the output.
6. Only install after reviewing the dependency versions, the merged configuration, and the test results.
7. Test DSP status, wake word, TTS, normal media, alarms, mute and LED behavior.

The `main` branch is mutable. For normal use, prefer an immutable, tested release or commit instead once one is published. Updating the Git repository alone does not flash your device. Updating with a stock prebuilt firmware image can remove the custom features.

## Configuration

### Home Assistant priority helper

The current package reads `input_text.audio_plum_priorytet`. Create a Text helper with that entity ID if you do not already have it. The expected JSON is:

```json
{"v":1,"h":false}
```

When priority audio acquires ownership, your own Home Assistant automation may set the value to `{"v":1,"h":true}` and release it back to false after playback is finished. Do not clear an active priority lock.

An absent, invalid or unknown helper value intentionally blocks the fixed Assist-volume policy. The helper is an interoperability contract, not a complete alarm-management automation. PLUM has separate playback and Assist-session guards; the current package does not independently arbitrate every external media-player volume change.

### Audio controls

| Entity | Function |
| --- | --- |
| Dynamic Volume | Enables adaptive idle volume. |
| Ambient Sound Level / RMS | Relative microphone sound measurements. |
| Dyn. Vol. Anchor / Strength | Sets the baseline and adjustment strength. |
| Calibrate Quiet Floor / Loud Ceiling | Establishes the PLUM measurement bounds. |
| Głośność Assist - dzień | Daytime fixed Assist volume. |
| Głośność Assist - noc | Nighttime fixed Assist volume. |
| LED przy zmianie głośności | Enables the existing LED volume indication. |

Entity names in the current package retain the original Polish labels. Calibration should be performed with the speaker idle, using representative quiet and noisy conditions. Choose appropriate safe playback levels for your room and speaker.

## Optional LD2450 presence radar

> [!WARNING]
> Experimental and disabled by default. This is a separate add-on that must be explicitly included. The proposed UART pins have not yet been verified against the complete formatBCE configuration or tested on this hardware. Do not connect or flash the radar add-on until GPIO and power checks pass.

The LD2450 is a 24 GHz radar which can report the position and movement of up to three detected targets. The add-on exposes presence, moving/still target detection, target counts, coordinates, distance, angle, speed and radar link status. Detailed coordinate entities are disabled by default to limit event traffic. Motionless-person detection is not guaranteed.

Possible Home Assistant uses include room lighting, occupancy-aware routine announcements and zone-based automations. These automations are not bundled, and the radar must not be used as the sole trigger for security or emergency functions.

### Proposed wiring (requires verification)

| LD2450 | ReSpeaker/XIAO connection |
| --- | --- |
| TX | XIAO D0 (GPIO1, ESP RX) |
| RX | XIAO D3 (GPIO4, ESP TX) |
| VCC | Regulated 5 V, separate branch of the same supply |
| GND | Common ground with the ReSpeaker |

The radar needs a 5 V supply with more than 200 mA available; its UART uses 3.3 V logic. Verify the labels and electrical ratings of your exact radar revision. Do not connect 5 V to a GPIO. Power down before connecting or soldering.

Seeed's hardware team reports D0, D2 and D3 have no other carrier-board connections, while D1 resets the XMOS. D2/GPIO3 is a boot-strapping pin and is not used by this proposed extension. Confirm the selected GPIOs and a hardware UART are actually free in the merged ESPHome configuration. Do not use the XMOS expansion header as a UART bridge. Do not share the existing I²C or I²S pins.

Use a single appropriately rated regulated supply with parallel branches for the board and radar, and no simultaneous independent USB/external power sources. Avoid supplying the radar or the complete assembly through an unverified expansion power path. See the [manufacturer's pin discussion](https://github.com/Seeed-Studio/wiki-documents/discussions/3432) and the [board hardware guide](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/).

### Enable the experimental package

Only after GPIO, power and configuration checks, add the following alongside the existing packages:

```yaml
  ld2450_presence: "github://pwirkus/ReSpeaker-XVF3800-Plus/packages/ld2450.yaml@main"
```

The proposed baud rate is 256000, 8N1. Certain radar firmware (including 2.14.25112412) instead starts at 9600 baud; match the radar's actual setting. The optional package exposes substitutions `xvf_ld2450_tx_pin`, `xvf_ld2450_rx_pin`, and `xvf_ld2450_baud_rate` for local overrides.

See [ESPHome LD2450 documentation](https://esphome.io/components/sensor/ld2450/) for the full radar controls. Adding this package does not modify the XMOS firmware or DSP configuration itself. The base firmware may still perform its normal DSP operations on boot.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Missing secret | Verify the exact name in ESPHome's local secrets manager. |
| Invalid component ID or extend error | Confirm the upstream versions and merged component IDs; do not flash an invalid configuration. |
| Assist volume doesn't change | Check clock synchronization and valid priority helper JSON. |
| PLUM doesn't adjust | Check that Dynamic Volume is enabled and no playback or Assist session blocks it. |
| DSP No response / SCL held low | Check power, soldering and the electrical I²C connection first. Reflashing firmware alone cannot repair a stuck physical bus. |
| Radar reports unavailable | Check actual UART baud rate, crossed TX/RX, common ground and 5 V supply. |
| Radar affects audio | Disconnect the optional module and revert to the last known working configuration. |

## Development roadmap

- Validate the extracted Plus package against the pinned dependencies.
- Test audio and priority transitions; publish the first tested version.
- Verify LD2450 GPIO assignments, UART resource availability and power budget on actual hardware.
- Test radar/audio coexistence and optional room automations.
- Add a dedicated wiring guide and real installation photos.

## Credits and licensing

Independent community project maintained by **[pwirkus](https://github.com/pwirkus)**.

- [formatBCE — Respeaker-ESPHome-integration](https://github.com/formatBCE/Respeaker-ESPHome-integration): original voice satellite firmware, hardware integration and DSP support.
- [AnotherMike-exe / Plum Solutions — Plum-Satellite-Configs](https://github.com/AnotherMike-exe/Plum-Satellite-Configs): ambient-noise adaptive volume and calibration. The PLUM-derived fragment retains its [MIT notice](licenses/PLUM-MIT.txt).
- [ESPHome](https://esphome.io/) and [Home Assistant](https://www.home-assistant.io/): the platform and device components.
- [Seeed Studio](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/): hardware documentation and images. Images remain subject to [Seeed's image license](https://wiki.seeedstudio.com/License/).
- Hi-Link: HLK-LD2450 radar hardware.

The upstream components retain their own licenses. This repository is not an official product from, nor endorsed by, the upstream authors or hardware manufacturers. No guarantee of hardware compatibility or damage-free installation is made.

