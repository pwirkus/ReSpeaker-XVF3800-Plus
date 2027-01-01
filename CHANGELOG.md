# Changelog

## v1.1.1 — Voice Stop grant acknowledgment

- Emit `esphome.xvf3800_voice_stop_armed` only when the device accepts a routine grant.
- Allow up to 15 seconds for playback to start; the existing 120-second limit from arming and five-second request window remain unchanged.
- Document the optional HA acknowledgment flow and quiet-hours behavior. Existing v1.1.0 coordinators can continue without acknowledgment.
- Validate the public HA example and test restoration, missing priority acknowledgment and disconnect behavior using simulated entities in HA Core.
- Keep the example's priority owner and JSON memory as strings when passing data through HA templates.
- No changes to PLUM, Assist, timer, LED, pin assignments or the optional radar. Live verification of the new acknowledgment flow remains pending.

## v1.1.0 — voice Stop and TTS queue

- Optional spoken Stop for ordinary HA announcements, using BCE's existing wake-word model. Off by default.
- Per-message HA grants, matching request/confirmation events and a dedicated configuration switch with `mdi:stop-circle-outline`.
- In my HA queue test, Stop interrupted the current TTS item; the waiting item played next and finished. Stopped items are not retried or marked fully heard by my coordinator.
- Existing Assist/timer paths, PLUM calibration, volume policy and LED controls are unchanged. LD2450 remains opt-in.
- [ESPHome validation and compilation passed](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/runs/53018317826) with the switch icon. See [HA integration](docs/voice-stop.md) and [test notes](docs/testing.md) for setup and remaining hardware scenarios.

## v1.0.0 — first stable audio release

### Audio
- formatBCE 2026.12.6 and PLUM v1.1.0, using microphone channel 1 and gain 1×.
- Adaptive idle volume with ambient noise calibration; fixed day/night Assist volume.
- Priority handling: pauses automatic adjustment when the HA helper is invalid or missing, then waits for a new RMS reading after recovery.
- Optional volume-change LED indication and seven audio diagnostics.

### Documentation
- Power-input precautions and compatibility guidance.
- Recessed ceiling/wall enclosure CAD gallery, with design credit to [rudyk001](https://github.com/rudyk001), and the speaker module used in my build.
- Installation instructions, HA priority helper and test notes.

### Verification
- [Successful ESPHome 2026.12.3 validation and compilation](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/runs/52942745841) of the extracted audio configuration.
- Audio is working on my speaker. See [test notes](docs/testing.md) for the remaining scenarios.
- No changes to the previously verified audio YAML, DSP code, or pin assignments.

### Still experimental
- LD2450 radar is a separate opt-in YAML package; it is not part of the default audio firmware. GPIO, UART and power checks still need to be done on the hardware.
- The example HA notification manager is not a complete alarm manager and hasn't been tested on a running Home Assistant installation.
