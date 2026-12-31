# Testing and release criteria

Revision: `priority-hardening-20261231-r1` — development candidate.

Target: formatBCE 2026.12.6, PLUM v1.1.0, ESPHome 2026.12.3, the original circular XVF3800 plus XIAO ESP32-S3 (I²S Master 48 kHz, XMOS 1.1.0 in the author's setup). No new XMOS firmware, GPIO, wiring or radar changes in this revision.

## Evidence and outstanding work

The project author reports that the **combined local device configuration** passed validation and compilation on ESPHome 2026.12.3, was flashed, exposed all seven diagnostics, transitioned from HA/RMS waiting to PLUM after a restart, and retained saved volume levels, PLUM calibration and the LED option. The author also reports 68 HA template tests for their existing manager's memory-validation patch. These are reports about the author's local configuration, not independent test results for this extracted package or the new HA example.

The extracted GitHub package requires its own validation and compilation. The workflow below is provided for that purpose; consult the actual GitHub Actions run result for the exact commit. Local structural checks during extraction passed: four YAML files parsed with custom tags and duplicate-key checking; 45 Jinja templates parsed; 12 Jinja smoke tests of the supplied manager fragment’s version/type contract passed. The seven diagnostic entities, pinned PLUM version, gain and saved volume defaults were checked. These checks are not equivalent to ESPHome validation or running on HA. In particular, the new queued HA example has not been validated on a running HA installation or on the author's hardware.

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

Separately validate and test the HA sample (configuration check and script traces, real TTS and entity states). For malformed-memory and disconnect cases use a controlled test system, not the current production helper. Only publish a stable release after the candidate build and appropriate hardware/HA tests pass.
