<div align="center">

# ReSpeaker XVF3800 Plus - by pwirkus

**Adaptive audio · Independent Assist volume · Voice stop · Optional mmWave presence**

An independent ESPHome extension for the Seeed Studio reSpeaker XVF3800 USB 4-Mic Array with XIAO ESP32-S3 and Home Assistant.

![Status](https://img.shields.io/badge/audio-stable-green)
[![Release](https://img.shields.io/github/v/release/pwirkus/ReSpeaker-XVF3800-Plus?label=release)](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/releases)
[![ESPHome validation and compilation](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/workflows/validate.yml/badge.svg)](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/workflows/validate.yml)
![Base](https://img.shields.io/badge/formatBCE-2026.12.6-blue)
![PLUM](https://img.shields.io/badge/PLUM-v1.1.0-purple)
![ESPHome](https://img.shields.io/badge/ESPHome-2026.12.3-00A2ED)
![Radar](https://img.shields.io/badge/LD2450-experimental-yellow)

[Features](#features) · [Recessed enclosure](#recessed-ceiling-or-wall-enclosure) · [Power supply warning](#important-power-supply-connection) · [Installation](#installation) · [Configuration](#configuration) · [Home Assistant](docs/home-assistant.md) · [Testing](docs/testing.md) · [Optional radar](#optional-ld2450-presence-radar) · [Troubleshooting](#troubleshooting)

![Seeed Studio reSpeaker XVF3800 and XIAO ESP32-S3](https://files.seeedstudio.com/wiki/respeaker_xvf3800_usb/respeaker-banner.jpg)

*Hardware image: [Seeed Studio Wiki](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/), [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), unmodified.*

</div>

> **New in v1.1 — voice Stop for HA announcements.** I've tested this with my own XVF3800 and Home Assistant queue: saying “Stop” interrupted the first of two messages, and the next one played normally. The [updated ESPHome package builds successfully](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/runs/53018317826). See the [setup guide](docs/voice-stop.md) and [test notes](docs/testing.md). The original [v1.0.0 audio release](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/releases/tag/v1.0.0) is still available. LD2450 remains a separate, experimental add-on.

## About

I started this project because I wanted my ReSpeaker to do three things without constantly changing the volume myself: adjust everyday announcements to the noise in the room, speak at a separate fixed volume for Assist, and let important notifications take priority.

It builds on [formatBCE's voice satellite firmware](https://github.com/formatBCE/Respeaker-ESPHome-integration) and [PLUM Dynamic Volume](https://github.com/AnotherMike-exe/Plum-Satellite-Configs). I've added separate day/night Assist settings, priority handling, LED control, diagnostics and an optional spoken Stop for ordinary HA announcements.

This is for the **original circular XVF3800 four-microphone board with XIAO ESP32-S3**, not the reSpeaker Lite, Flex, 44 mm variant or Satellite1.

## Features

| Feature | Description |
| --- | --- |
| Ambient noise monitoring | PLUM measures the existing microphone audio stream and exposes relative sound level and RMS. |
| Adaptive volume | Adjusts idle media-player volume according to ambient measurement, calibration, anchor and strength. Pauses during protected audio or when HA priority state is unknown. |
| Quiet and loud calibration | PLUM's calibration controls establish the reference range for the room. |
| Independent Assist volume | Configurable day and night volume sliders, initially 85% and 60%. |
| Day/night schedule | Night begins at 22:00 and ends at 06:00 on weekdays or 07:00 on weekends, using Europe/Warsaw. |
| Volume restoration | After Assist, restores the previous volume when the current level still matches the session target; otherwise retains detected external changes. |
| Priority coordination | PLUM and Assist respect the priority helper in HA. Both stop making automatic adjustments if the record is invalid, missing, or the Assist client disconnects. |
| Protected recovery | Turning PLUM off during protected audio leaves the volume alone. After priority ends, PLUM waits briefly for a fresh accepted RMS reading and keeps its calibration. |
| Audio diagnostics | Seven read-only entities show who's likely controlling the volume, why PLUM is paused, HA priority state and Assist settings. |
| Routine announcement Stop | Optional spoken Stop interrupts the current routine TTS item; the next message stays in the HA queue. Requires a compatible HA coordinator. |
| LED volume indication | Optional switch controlling the existing volume-change LED display. |
| Hardware integration | Uses the upstream formatBCE wake word, audio, DSP and LED functionality. |
| Optional LD2450 radar | Experimental, separate UART package for presence and target tracking. |

PLUM uses microphone channel 1 with software gain 1×. Its measurements are relative digital audio levels, not calibrated sound-pressure-level readings (dB SPL).

The formatBCE package still handles DSP initialization and XMOS firmware.

## Architecture

```mermaid
flowchart TD
    M["XVF3800 audio / DSP"] --> E["XIAO ESP32-S3"]
    E --> P["PLUM ambient measurement"]
    P --> V["Adaptive idle volume"]
    E --> A["Assist day/night policy"]
    H["Home Assistant priority helper"] --> A
    H --> V
    E --> D["Audio diagnostics"]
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

### Recessed ceiling or wall enclosure

For my own installation I wanted a recessed speaker that could sit flush with the ceiling or wall. Thanks to **[rudyk001](https://github.com/rudyk001)** for the enclosure design. Here are a few CAD views of the assembly.

| Side view | Rear perspective |
| :---: | :---: |
| <img src="assets/enclosure/side-view.webp" alt="CAD side view showing the assembly depth and mounted circular board" width="430"> | <img src="assets/enclosure/rear-perspective.webp" alt="CAD angled view of the rear enclosure and mounting flange" width="430"> |
| **Circular mounting view** | **Front assembly perspective** |
| <img src="assets/enclosure/mounting-view.webp" alt="CAD view of the circular mounting plate and fastening holes" width="430"> | <img src="assets/enclosure/front-perspective.webp" alt="CAD angled view of the circular cover, mounting posts and housing" width="430"> |

#### Speaker used in this build

<p align="center">
  <img src="assets/enclosure/speaker-module.webp" alt="Compact enclosed 5 W, 4 ohm speaker" width="340">
</p>

I use the enclosed speaker shown above: **5 W, 4 Ω**. If you choose a different speaker, check that it matches the amplifier and fits the enclosure.

Leave room for the PCB, microphone openings, sound output, wiring and ventilation. Make sure the assembly can be removed for servicing, and measure it before cutting the opening. The CAD views are for reference; STL/CAD files are not included.

### Important: power supply connection

> [!CAUTION]
> **Do not power the entire reSpeaker XVF3800 through the red-marked XMOS expansion header.** For a wired external supply, use the recommended 5 V and GND pads near the board's USB-C connector, shown in green. This precaution is for the original circular XVF3800 4-Mic Array with XIAO ESP32-S3.

<p align="center">
  <img src="assets/xvf3800-power-guide-v2.jpg" alt="Clean reSpeaker XVF3800 PCB photo with enlarged red XMOS expansion header warning and green 5 V and GND pads near USB-C" width="1000">
</p>

*Clean product photograph of the original circular board (shown without the XIAO module), sourced from [Botland](https://botland.com.pl/img/cms/products_28171/28171_2.jpg). Labels and detail crops were added for this project, using the [Seeed Studio hardware overview and pinout](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/#pin-out) as a reference. See the [original troubleshooting discussion and photograph](https://github.com/formatBCE/Respeaker-ESPHome-integration/issues/153#issuecomment-8213583806). The markings show my recommended precaution, not an official power-input rating.*

| Marking | Recommendation |
| --- | --- |
| 🔴 **Red — XMOS expansion header** | Do not connect an external 5 V supply here to power the whole board, even when using the pins labeled 5 V and GND. |
| 🟢 **Green — power connection near USB-C** | Recommended connection for a regulated external 5 V supply: 5 V (+) and GND (−). Check the printed labels and board revision before wiring. Alternatively, use the board's USB-C power input. |

#### Why I don't use the expansion header for power

- **Input protection:** Powering the board through the expansion header could bypass protection or filtering near the USB-C input if the header connects further along the power circuit. That may leave the internal supply more exposed to voltage spikes or fault currents.
- **Current capacity:** The 5 V label tells us the rail voltage, not how much current the connector and traces can safely carry. The speaker amplifier adds to the load, so I wouldn't rely on this header to power the whole board.
- **VDDIO:** This pin is next to the 5 V pins but is not a 5 V input. A misplaced wire or solder bridge could damage the XMOS or other circuitry. See the [XMOS datasheet](https://www.xmos.com/documentation/XM-014888-PC/pdf/xvf3800_datasheet_v3.2.1.pdf) for its 3.3 V and 1.8 V I/O supply domains.
- **Two power sources:** External and USB supplies may feed current into each other if there is no suitable isolation. Use only one supply at a time.

I haven't established how the two connectors are wired internally or whether they actually have different protection. Seeed said the board schematic was not publicly available in [this hardware discussion](https://github.com/Seeed-Studio/wiki-documents/discussions/2806). Until the schematic or measurements confirm otherwise, I'd stick with the green-marked connection.

#### Safe installation

- Use a regulated **5 V** power source with enough current capacity for the entire assembly. Never apply a higher USB-PD voltage directly to the board.
- Verify polarity using the PCB markings: 5 V (+) and GND (−).
- Disconnect the external power source before connecting USB to either the reSpeaker or XIAO for programming.
- Disconnect all power before soldering, moving wires or checking continuity. Never apply 5 V to VDDIO or signal pins.
- Refer to the [Seeed Studio hardware guide](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/) for board identification and pinout.

#### What happened with my boards

I originally powered the boards through the red-marked header. The polarity was correct, and I never used two independent supplies at once. I later ran into I²C errors (SCL held LOW), DSP “No response”, no sound and LED ring problems.

I've since switched to the green-marked power connection, and the replacement board has been working correctly in my tests. I discussed these issues with [formatBCE](https://github.com/formatBCE/Respeaker-ESPHome-integration/issues/153#issuecomment-8215111647). The power connection may have contributed to the failures, but I can't say for certain what caused them. I'm sharing this so others can avoid the same potential problem.

### Compatibility target

| Component | Version |
| --- | --- |
| formatBCE voice satellite | 2026.12.6 |
| ESPHome | 2026.12.3 |
| PLUM Dynamic Volume | v1.1.0 |
| XMOS operating mode | I²S Master 48 kHz |
| XMOS firmware used in the original setup | 1.1.0 |
| XVF3800 Plus | v1.0.0 (stable audio); v1.1 voice-stop update (build-checked commit `6e49954`) |

## Installation

1. Back up your complete working device YAML and firmware before changing anything.
2. Keep the existing device name, Wi-Fi credentials and encryption key.
3. Keep your existing priority manager and helper, if you have one. For a new setup, follow the [Home Assistant guide](docs/home-assistant.md).
4. Paste this audio-only example into ESPHome Device Builder and adjust the device name and secret names to match your setup.

```yaml
substitutions:
  name: respeaker-xvf3800
  friendly_name: ReSpeaker XVF3800
  respeaker_lite_ref: "2026.12.6"

packages:
  bce: "github://formatBCE/Respeaker-ESPHome-integration/config/common/respeaker-xvf-satellite-base.yaml@2026.12.6"

  xvf3800_plus: "github://pwirkus/ReSpeaker-XVF3800-Plus/packages/xvf3800-plus.yaml@6e4995412a33672b3e0cd5c196526a91734ed11e"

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
7. Check DSP status, wake word, routine TTS, normal media, mute and LEDs on a non-critical test setup. Follow the [test notes](docs/testing.md) for timer and priority scenarios.

The example pins the [voice-stop build `6e49954`](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/commit/6e4995412a33672b3e0cd5c196526a91734ed11e) including the new switch icon. Use a published release tag once available rather than following `main`. To keep the previous audio-only release, change the Plus ref to `@v1.0.0`. The [build-only example](examples/respeaker.yaml) uses the local checkout for CI.

**Plus already includes PLUM v1.1.0.** Keep formatBCE as the separate base package, but remove any duplicate PLUM package and local copies of the Plus extensions. The LD2450 radar is not compiled unless you add its separate package.

Changes on GitHub are picked up when you rebuild the ESPHome configuration; they don't automatically flash the speaker. If you use an upstream prebuilt firmware update instead, you may lose the Plus features.

## Configuration

### Home Assistant priority helper

Plus reads the current priority state from `input_text.audio_plum_priorytet`. When nothing is holding the volume, the version 1 helper should contain:

```json
{"v":1,"h":false}
```

Set the boolean `h` to `true` while priority audio owns the volume. If the helper is missing or invalid, or the Assist client disconnects, Plus leaves the automatic PLUM and fixed Assist adjustments paused. Timers, playback and Assist also protect the volume. When priority is released, PLUM waits for a short recovery period and a new accepted RMS reading. The helper is never cleared automatically.

See the [Home Assistant setup guide](docs/home-assistant.md) for details. Keep just one manager writing to the helper. The [queued notification example](examples/homeassistant/plum-notifications.yaml) is for testing ordinary notifications in a separate setup, not an alarm manager. Don't use it to gate safety alarms or reset a working priority helper.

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
| Stop głosowy komunikatów | Optional spoken Stop for routine HA announcements (`mdi:stop-circle-outline`); off by default. |

Day/night sliders use `restore_value: true`; initial defaults do not replace values already stored on the device. 

### Audio diagnostics

| Entity | Interpretation |
| --- | --- |
| Audio - regulator głośności | Inferred regulator/owner: PLUM, Assist, HA priority, timer, playback, manual or waiting |
| Audio - powód blokady PLUM | Current reason for blocking automatic updates, including recovery or missing RMS |
| Audio - dane priorytetu HA | Connection and JSON/version validity |
| Audio - priorytet HA | Active, inactive or unknown (Polish state labels) |
| Audio - pora Assist | Day, night or unknown before clock sync |
| Audio - cel bieżącej sesji Assist | Acquired session target (%); unknown when no fixed-volume session is held |
| Audio - rewizja sterowania | `priority-hardening-20261231-r1` |

These are read-only diagnostics. They update when their values change. The regulator is an estimate based on available states, not a record of every external volume change. The session target reports the active Assist target, not simply the slider value.

I've kept the original Polish entity names. Calibrate PLUM while the speaker is idle, first in a quiet room and then with typical background noise. Adjust the volume to suit your speaker and room.

## Voice stop for routine HA announcements

formatBCE already handles Stop during Assist replies and ringing timers. I wanted the same convenience for ordinary HA announcements, without losing the rest of my TTS queue.

In my setup the queue stays in Home Assistant. I tested two messages: the first was playing and the second waiting. Saying “Stop” interrupted the first, and the second started automatically and finished normally. The stopped message is not replayed or recorded as fully heard.

The new **Stop głosowy komunikatów** switch (`mdi:stop-circle-outline`) is off by default. Only a routine message explicitly armed by the HA coordinator is eligible. Each message gets its own token, and HA must confirm the matching request. Music is not targeted. Priority audio, invalid/disconnected HA state, microphone mute and ringing timers block the added routine path.

Keep your existing queue and priority manager; do not install a second one. The firmware does not configure HA automatically. See [Voice stop setup](docs/voice-stop.md) for the action names, events, integration details and rollback. My queue test passed; recovery and protected takeover scenarios still need separate testing. The original wake-word behavior is not a general safety-alarm lockout.

## Optional LD2450 presence radar

> [!WARNING]
> **Experimental — not included in the normal audio firmware.** I haven't yet verified the proposed UART pins against the full formatBCE configuration or tested the radar on this hardware. Check GPIO availability and power before connecting or flashing it.

The LD2450 is a 24 GHz radar which can report the position and movement of up to three detected targets. The add-on exposes presence, moving/still target detection, target counts, coordinates, distance, angle, speed and radar link status. Detailed coordinate entities are disabled by default to limit event traffic. Motionless-person detection is not guaranteed.

I'd like to use it for room lighting, announcements when someone is present and zone-based automations. These automations aren't included yet. Don't rely on the radar alone for security or emergency functions.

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
  ld2450_presence: "github://pwirkus/ReSpeaker-XVF3800-Plus/packages/ld2450.yaml@v1.0.0"
```

The radar package is still experimental, even when using the v1.0.0 tag. The default baud rate is 256000, 8N1. Certain radar firmware (including 2.14.25112412) instead starts at 9600 baud; match the radar's actual setting. The optional package exposes substitutions `xvf_ld2450_tx_pin`, `xvf_ld2450_rx_pin`, and `xvf_ld2450_baud_rate` for local overrides.

See [ESPHome LD2450 documentation](https://esphome.io/components/sensor/ld2450/) for the full radar controls. Adding this package does not modify the XMOS firmware or DSP configuration itself. The base firmware may still perform its normal DSP operations on boot.

## Troubleshooting

| Symptom | First check |
| --- | --- |
| Missing secret | Verify the exact name in ESPHome's local secrets manager. |
| Invalid component ID or extend error | Confirm the upstream versions and merged component IDs; do not flash an invalid configuration. |
| Assist volume doesn't change | Check clock synchronization and valid priority helper JSON. |
| PLUM doesn't adjust | Check the PLUM block diagnostic, HA priority data, fresh RMS and Dynamic Volume switch. |
| DSP No response / SCL held low | Check power, soldering and the electrical I²C connection first. Reflashing firmware alone cannot repair a stuck physical bus. |
| Radar reports unavailable | Check actual UART baud rate, crossed TX/RX, common ground and 5 V supply. |
| Radar affects audio | Disconnect the optional module and revert to the last known working configuration. |

## What's next

- Keep checking builds with [GitHub Actions](.github/workflows/validate.yml).
- Finish the remaining [audio and HA tests](docs/testing.md), including interruptions and invalid helper data.
- Check the LD2450 wiring, free UART and power on the actual board, then test it together with audio.
- Add room automations and more photos and measurements from the installation.

## Credits and licensing

Made and maintained by **[pwirkus](https://github.com/pwirkus)**. Thanks to everyone whose work made this project possible!

- [formatBCE — Respeaker-ESPHome-integration](https://github.com/formatBCE/Respeaker-ESPHome-integration): original voice satellite firmware, hardware integration and DSP support.
- [AnotherMike-exe / Plum Solutions — Plum-Satellite-Configs](https://github.com/AnotherMike-exe/Plum-Satellite-Configs): ambient-noise adaptive volume and calibration. The PLUM-derived fragment retains its [MIT notice](licenses/PLUM-MIT.txt).
- [ESPHome](https://esphome.io/) and [Home Assistant](https://www.home-assistant.io/): the platform and device components.
- [Seeed Studio](https://wiki.seeedstudio.com/respeaker_xvf3800_xiao_getting_started/): hardware documentation and images. Images remain subject to [Seeed's image license](https://wiki.seeedstudio.com/License/).
- [rudyk001](https://github.com/rudyk001): recessed enclosure design.
- Hi-Link: HLK-LD2450 radar hardware.

This is a personal community project, not an official Seeed, formatBCE or PLUM product. The upstream components keep their own licenses. Check hardware compatibility before making changes to your device.

