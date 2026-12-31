# Test notes

The first stable audio release is [v1.0.0](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/releases/tag/v1.0.0) (internal revision `priority-hardening-20261231-r1`).

## My setup

- Original circular ReSpeaker XVF3800 with XIAO ESP32-S3
- formatBCE 2026.12.6, PLUM v1.1.0 and ESPHome 2026.12.3
- XMOS 1.1.0, I²S Master 48 kHz

## What works so far

I validated, compiled and installed the combined local configuration on my speaker. All seven diagnostic entities appeared, PLUM resumed after HA and RMS became available following a restart, and my saved volume settings, calibration and LED option were retained. Audio is working in my installation. I also ran 68 HA template tests for the memory-validation change in my existing priority manager.

For the extracted GitHub package, the [ESPHome validation and compilation run](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/runs/52942745841) passed on main at [commit `30232f0`](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/commit/30232f0147200aa4e76f20275e748ced36daa46e). During extraction, four YAML files passed parsing and duplicate-key checks, 45 Jinja templates parsed, and 12 Jinja smoke tests of the supplied manager fragment passed. The seven diagnostic entities, pinned PLUM version, gain and saved volume defaults were also checked.

## What still needs testing

There are a few scenarios I haven't tested on the hardware yet: alarms interrupting Assist, deliberately disconnecting HA and injecting malformed data into the live priority helper. The queued HA notification example hasn't been tested on a running HA installation. The existing manager tests above do not cover that example.

The stable release is for audio. No new XMOS firmware, GPIO assignments or wiring changes are introduced by Plus in this revision. LD2450 is an optional experiment and hasn't been tested on the device. CI and template checks aren't a substitute for testing hardware and real automations.

## Build-only checks

Check out the version you want to test. The [example device](../examples/respeaker.yaml) includes the package directly from that checkout and pins BCE. The Plus package pins PLUM itself. Copy the following fictitious values into `examples/secrets.yaml` for local checks (never commit that file):

```yaml
respeaker_api_key: "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8="
wifi_ssid: "CI-example-only"
wifi_password: "CI-example-only-password"
```

```sh
docker run --rm -v "$PWD:/config" ghcr.io/esphome/esphome:2026.12.3 config /config/examples/respeaker.yaml
docker run --rm -v "$PWD:/config" ghcr.io/esphome/esphome:2026.12.3 compile /config/examples/respeaker.yaml
```

The [CI workflow](../.github/workflows/validate.yml) runs both commands with dummy secrets, without uploading or flashing. Inspect merged IDs, the appended RMS filter, and the script/action overrides; check warnings as well as errors. Never substitute the factory firmware update for rebuilding the customized YAML.

## Manual test matrix

Back up existing YAML and settings first. Perform non-critical tests on a test device, not a live safety-alarm system. Observe the diagnostics, volume and logs together; record expected/observed results and dependency versions.

| Scenario | Expected result |
| --- | --- |
| Cold boot, HA not ready | PLUM and fixed Assist changes blocked until valid helper and accepted RMS; no reset of saved settings |
| Valid inactive priority and quiet/noisy room | PLUM works with existing calibration and configured anchor/strength |
| Assist conversation, wake sound, response, follow-up, cancellation | Fixed day/night target for session; previous level restored only if still recognized; no PLUM fight |
| Day/night, weekday/weekend, unsynchronized clock | Warsaw schedule; no fixed-volume acquisition before time is valid |
| Priority acquired during Assist, timer or playback | No PLUM adjustment or unwanted Anchor restoration during protected audio; Assist restoration waits |
| Hold released | Protective delay and newly accepted filtered RMS before PLUM updates |
| PLUM manually off in idle vs protected state | Existing idle Anchor behavior; protected state does not restore Anchor |
| External volume change during Assist | Preserve detected external change; same-level changes remain a heuristic limitation |
| HA client loss, invalid/missing/helper version, recovery | Fail closed; do not erase ownership by timeout; verify fresh helper update and RMS |
| LED switch off/on; normal audio, mute, DSP status, wake word | Existing behavior and settings retained |
| New HA example: normal TTS, short TTS, queue, timeout, interruption, owner changed, manual mute, restart | Correct owner/restore checks; failures may retain hold; no automatic reset or preemption |
| Build after removing local duplicate extensions | No duplicate PLUM, IDs or scripts; seven diagnostics appear |

Separately validate and test the HA sample (configuration check and script traces, real TTS and entity states). For malformed-memory and disconnect cases use a controlled test system, not the current production helper. I'll keep updating these notes as more scenarios are tested. The sample notification manager and LD2450 need their own tests before they can be considered ready.
