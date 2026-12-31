# Testing and release criteria

Audio milestone: `v1.0.0` (internal revision `priority-hardening-20261231-r1`). The release status applies to the audio package only; see [Releases](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/releases) for tag availability.

Target: formatBCE 2026.12.6, PLUM v1.1.0, ESPHome 2026.12.3, the original circular XVF3800 plus XIAO ESP32-S3 (I²S Master 48 kHz, XMOS 1.1.0 in the author's setup). No new XMOS firmware, GPIO, wiring or radar changes in this revision.

## Evidence and outstanding work

The project author reports that the **combined local device configuration** passed validation and compilation on ESPHome 2026.12.3, was flashed, exposed all seven diagnostics, transitioned from HA/RMS waiting to PLUM after a restart, and retained saved volume levels, PLUM calibration and the LED option. The author also reports 68 HA template tests for their existing manager's memory-validation patch. These are reports about the author's local configuration, not independent test results for this extracted package or the new HA example.

The extracted GitHub audio package passed both ESPHome validation and compilation on [main, run 52942745841](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/runs/52942745841), commit [`30232f0147200aa4e76f20275e748ced36daa46e`](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/commit/30232f0147200aa4e76f20275e748ced36daa46e). The project author subsequently confirmed the audio configuration works on their speaker and requested a stable audio release. This confirms working audio in the author's setup, not every scenario in the matrix or safety certification. The release documentation changes do not modify firmware code. Local structural checks during extraction passed: four YAML files parsed with custom tags and duplicate-key checking; 45 Jinja templates parsed; 12 Jinja smoke tests of the supplied manager fragment’s version/type contract passed. The seven diagnostic entities, pinned PLUM version, gain and saved volume defaults were checked. These checks are not equivalent to ESPHome validation or running on HA. In particular, the new queued HA example has not been validated on a running HA installation or on the author's hardware.

Not yet performed on the hardware: alarm interruption during an Assist session, intentional HA disconnect, or malformed JSON injection into the live helper. The optional LD2450 is out of scope.

## Build-only checks

Use a checkout of the exact candidate commit. The [example device](../examples/respeaker.yaml) includes the package directly from that checkout and pins BCE. The Plus package pins PLUM itself. Copy the following fictitious values into `examples/secrets.yaml` for local checks (never commit that file):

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

Separately validate and test the HA sample (configuration check and script traces, real TTS and entity states). For malformed-memory and disconnect cases use a controlled test system, not the current production helper. The stable audio milestone is scoped to the CI-verified audio configuration and the author's reported device operation. Continue controlled HA and hardware scenario tests, and keep the sample notification manager and LD2450 explicitly experimental or unverified until separately validated.
