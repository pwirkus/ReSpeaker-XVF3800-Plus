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

## Voice stop — v1.1

### First live queue test (31 December 2026)

I installed the voice-stop firmware on my XVF3800 and integrated it into my existing Home Assistant TTS queue and priority manager. HA configuration validation and editor diagnostics passed. Invalid test events were rejected; I also checked that the saved JSON record and string identifiers survived template rendering.

1. I sent two ordinary TTS messages. The first was playing and the second was waiting (`current: 2`).
2. I said “Stop”. The first message was interrupted.
3. The second started automatically and finished normally.
4. I confirmed the result by listening and checked the HA history.

The routine Stop switch remains enabled in my installation. The tested firmware was [`c7cd581`](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/commit/c7cd581e54e78e127b6250b05ccfd97acc828e5e); the subsequent icon-only firmware change [`6e49954`](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/commit/6e4995412a33672b3e0cd5c196526a91734ed11e) passed [validation and compilation](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/runs/53018317826). I have not repeated the physical test on the icon-only build.

My manager records an accepted Stop as `voice_stop_unknown` rather than claiming the message was fully heard, and does not retry it. An issued event only confirms that the ESPHome stop command was sent. The waiting messages stay in HA's FIFO, which does not survive a HA restart.

### Additional scenarios

The following table is a checklist, not a list of completed hardware tests. I haven't run controlled alarm, HA-disconnect or restart tests for this update. Assist, timer and protected priority behavior also need separate regression checks. Use a separate, non-critical test setup with a routine-only coordinator; do not exercise real safety alarms for this feature.

| Scenario | Expected result |
| --- | --- |
| Switch off, Assist reply >1 s, short reply, cancel/follow-up | Existing Assist Stop path; no routine grant needed; no stale model after reply |
| Timer and Snooze, with switch off/on | Original timer handling, no external stop request |
| Switch on, no HA grant or invalid/held priority | No added Stop listener; no external stop action |
| Valid grant, routine announcement >1 s | Local Stop sends one request with matching token and request ID; no playback stop until HA confirms |
| Valid matching confirmation within 5 s | Stop command issued for announcement pipeline only; request is consumed; HA verifies actual playback outcome |
| Wrong/stale token, wrong request ID, expired request or denied event | No stop command; a later eligible detection may request again after timeout |
| Short TTS, normal end, next routine message | Grant revoked at end; next message needs a new token |
| Music only / concurrent music | Music alone cannot arm Stop; confirming a routine announcement targets the announcement pipeline, not the media pipeline |
| Microphone mute, HA disconnect, priority takeover or timer | Routine grant revoked or rejected; recheck on detection and confirmation |
| Priority preemption, seamless playback changes, HA queue | Coordinator disarms prior token and owns all routine submissions; no ESP announcement enqueue; late confirmation cannot be used for a later owner |
| Prior volume setting, PLUM calibration, LED option | No changes made by voice-stop code; existing recovery policies handle playback end |

See [voice-stop.md](voice-stop.md) for the coordinator contract. The ordinary two-message queue test is complete in my installation; the remaining rows are not covered by that result. The public HA example and experimental radar still need their own tests.

## Voice stop — delayed-start candidate (v1.1.1)

The routine grant now waits up to 30 seconds for an observed ANNOUNCING state. The 120-second live window starts at that transition, not when HA arms the grant. Request confirmation is still limited to five seconds. The HA coordinator's own timeout, single-owner contract and revocation rules still apply. The model timing tests exercise the firmware lambdas with a simulated clock and player state, not an actual speaker.

Run locally with Python 3 and a C++ compiler (g++):

```sh
python3 tests/test_voice_stop_timing.py
```

Additional hardware tests to complete before publishing the patch:

| Scenario | Expected result |
| --- | --- |
| Routine TTS starts after 15–25 s, then voice Stop after 1 s | Current routine item can request Stop and await HA confirmation; FIFO continues |
| No playback starts before 30 s; a late announcement appears | Expired grant cannot enable Stop or be reused |
| Slow start followed by a long announcement | Stop remains eligible until 120 s after observed playback start, not arming |
| HA revokes on timeout, priority takeover or a disconnect during preparation | No routine Stop request or confirmation using the old grant |
| Matching confirmation arrives after 5 s or after the live window expires | No stop command |
| Normal Assist, timer, ordinary TTS and music | Existing behavior and settings remain unchanged |

Do these checks in a non-critical test setup. No new hardware results are claimed for this candidate.
