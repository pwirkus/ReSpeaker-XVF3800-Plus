# Changelog

## v1.0.0 — stable audio milestone

### Audio
- formatBCE 2026.12.6 and PLUM v1.1.0, using microphone channel 1 and gain 1×.
- Adaptive idle volume with ambient noise calibration; fixed day/night Assist volume.
- Priority coordination, fail-closed invalid/missing HA state, and protected recovery.
- Optional volume-change LED indication and seven audio diagnostics.

### Documentation
- Power-input precautions and compatibility guidance.
- Recessed ceiling/wall enclosure CAD gallery, with design credit to [rudyk001](https://github.com/rudyk001), and the speaker module used in the author's build.
- Installation instructions, HA priority-helper contract and test matrix.

### Verification
- [Successful ESPHome 2026.12.3 validation and compilation](https://github.com/pwirkus/ReSpeaker-XVF3800-Plus/actions/runs/52942745841) of the extracted audio configuration.
- Audio operation reported working by the project author. Not every manual scenario has been independently tested.
- No changes to the previously verified audio YAML, DSP code, or pin assignments.

### Experimental, separate options
- LD2450 radar is a separate opt-in YAML package; it is not part of the default audio firmware. GPIO/UART/power compatibility and hardware testing are still required.
- The example HA notification manager is not a complete alarm manager and has not been validated on running Home Assistant.
