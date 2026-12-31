# Home Assistant integration

The ESPHome package is an extension of formatBCE and PLUM, not a complete alarm manager. It reads a shared priority record and protects its own automatic volume changes. Home Assistant remains responsible for coordinating announcements. The existing installation that inspired this project has its own manager; do **not** replace it with the example below or reset its helper.

## Contract

The HA Text helper `input_text.audio_plum_priorytet` stores a JSON object with up to 255 characters:

| Field | Type | Meaning |
| --- | --- | --- |
| `v` | integer (exactly 1) | Contract version |
| `h` | boolean | Priority audio is holding volume |
| `o` | string (optional) | Run identifier used by the example, not an authorization token |
| `p` | number (optional) | Prior player volume (0–1) |
| `d` | boolean (optional) | Prior Dynamic Volume switch state |
| `b` | boolean (optional) | Prior mute state |
| `l` | number (optional) | Requested notification level (0–1) |

ESP reads only `v` and `h`. Additional fields are the responsibility of the HA coordinator. Missing data, malformed JSON, wrong version and loss of the Assist client connection fail closed; they are not equivalent to an inactive hold. A valid inactive record allows PLUM to resume after the protective delay and a new filtered RMS report. The Assist client state is the connection signal used here; it does not independently monitor every possible external HA client.

### New installation only

Create the helper once (either in HA's Helpers UI, with max length 255, or using the example package). Do not set an initial value that resets on every HA restart. Only after verifying no owner, pending notification, Assist session, timer or playback, initialize it manually via Developer Tools → Actions:

```yaml
action: input_text.set_value
target:
  entity_id: input_text.audio_plum_priorytet
data:
  value: >-
    {"v":1,"h":false}
```

**Do not run this initialization on an existing installation with a functioning priority manager.**

## Entities

| Origin | Controls |
| --- | --- |
| Home Assistant | One shared Text helper; one coordinating script/manager |
| ESPHome / PLUM | Dynamic Volume, Anchor, Strength, RMS, calibration |
| XVF3800 Plus | Assist day/night sliders, LED switch, seven diagnostics |

There is no need to duplicate the ESPHome volume sliders or calibration controls as helpers in HA.

## Optional queued notification example

The [reference HA package](../examples/homeassistant/plum-notifications.yaml) is a new documentation example, **not** the project author's private manager or a tested production automation. Use on a separate test installation with an otherwise idle speaker. It defines only the helper and script. The package must be the sole coordinator writing that helper. Do not combine with an existing priority manager. If using HA YAML packages, enable packages under the existing `homeassistant:` section and include this file in your chosen packages directory; see [Home Assistant packages](https://www.home-assistant.io/docs/configuration/packages/). Check configuration before reloading/restarting HA.

Replace the following IDs in the example with the actual entities in your installation:

| Placeholder | Purpose |
| --- | --- |
| `media_player.respeaker_example` | ReSpeaker media player |
| `switch.respeaker_example_dynamic_volume` | PLUM Dynamic Volume |
| `assist_satellite.respeaker_example` | Assist satellite (must report idle when available) |
| `switch.respeaker_example_timer_ringing` | Timer ringing switch |
| `sensor.respeaker_example_audio_priorytet_ha` | Diagnostic text sensor “Audio - priorytet HA”, whose HA domain is sensor; check actual entity ID |
| `tts.example_engine` | Your TTS provider |

The example expects the Polish state labels `Aktywny` and `Nieaktywny` from this revision's diagnostic. The acknowledgment indicates the hold state, not the run token; this is why only one coordinator is supported. Assign the helper and script an Audio label/category if useful.

The script serializes up to five runs. It checks idle/valid state, stores prior volume, switch and mute, acquires an owner-tagged hold and waits for ESP acknowledgment, then disables PLUM, unmutes, sets the requested volume and plays TTS. After observing playback start and finish it rechecks the owner. It restores volume only if the current value still matches its requested level and reenables PLUM only if it was previously enabled and the level still matches. It preserves any new manual mute (and restores prior mute), and clears only its own hold after rechecking ownership. The level comparison is a heuristic, not proof of ownership across external audio commands.

```yaml
action: script.plum_priority_notification_example
data:
  message: "This is a test notification."
  volume_percent: 50
```

For an ordinary announcement, your existing coordinator can invoke TTS without setting volume, allowing the last PLUM level to be used:

```yaml
action: tts.speak
target:
  entity_id: tts.example_engine
data:
  media_player_entity_id: media_player.respeaker_example
  message: "This is a routine notification."
```

This second snippet is a TTS call only, not a queue or priority guard.

### Failure and recovery

- The queue is FIFO, not preemptive. It cannot interrupt normal audio for alarms; **do not use it as an alarm/safety gate**.
- A timeout, stopped script, TTS failure or HA restart may leave `h: true`, PLUM disabled or mute/volume modified. That deliberately prevents blind release. A new run refuses unknown memory.
- Very short TTS may skip the observable playing/buffering state. Test with your selected TTS provider and real entity states. Other sources can change playback states; idle alone is not proof of completion.
- For manual recovery first stop new submissions and inspect pending/running scripts, priority owner and saved record, player and Assist activity, timer and mute. Confirm there is no delayed or queued audio. Recover the desired volume/mute/PLUM settings intentionally, then release the correct owner only if safe. Do not schedule any automatic reset of the helper.
- There is no atomic arbitration with arbitrary external integrations. Concurrent writers, same-level external changes and other asynchronous audio sources can defeat the heuristic.
- Validate YAML in HA and exercise the scenarios in [testing.md](testing.md) before considering the example ready.

## Existing advanced HA manager: validation fragment

A more complete manager needs explicit multiple-owner coordination, priority ranking, interruption and restart recovery, owner-specific release and a path to establish new critical priority despite corrupted earlier memory. The following is **only the opening sequence fragment** of such an existing manager. It validates memory and rejects routine/maintenance changes on invalid data while allowing designated explicit prepare operations to continue into the existing advanced logic. It neither plays audio nor acquires a lock itself. The existing manager must still preserve its ordering, ownership, queue, mute and restoration logic. Replace illustrative entity IDs and policy names to match your own manager; do not install this fragment as a standalone script.

```yaml
sequence:
  - variables:
      kind: "{{ policy | default('routine') }}"
      night: >-
        {{ now().hour >= 22 or
           now().hour < (7 if now().weekday() >= 5 else 6) }}
      op: "{{ operation | default('maintenance') }}"
      quiet_hours: >-
        {{ (now().hour == 23 and now().minute >= 30)
           or now().hour < 5 }}
      raw: >-
        {{ states('input_text.audio_plum_priorytet')
           | from_json({}) }}

  - variables:
      memory_valid: >-
        {{ raw is mapping
           and raw.get('v') is integer
           and raw.get('v') == 1
           and raw.get('h') is boolean }}

  - variables:
      m: "{{ raw if memory_valid else {} }}"

  - if:
      - condition: template
        value_template: >-
          {{ not memory_valid
             and not (
               op == 'prepare'
               and kind in [
                 'doorbell',
                 'arming',
                 'flood',
                 'critical',
                 'life_safety',
                 'alarmo',
                 'weather_urgent',
                 'botland_respeaker'
               ]
             ) }}
    then:
      - variables:
          result: >-
            {{ dict(
              accepted=false,
              reason='invalid_priority_memory',
              dynamic=is_state(
                'switch.respeaker_example_dynamic_volume',
                'on'
              ),
              level_percent=state_attr(
                'media_player.respeaker_example',
                'volume_level'
              ) | float(0) * 100
            ) }}
      - stop: >-
          Niepoprawna pamięć priorytetu: bez zmiany sterowania.
          Ważne audio nadal może przejąć głośność.
        response_variable: result

  # Existing manager actions continue here unchanged.
  # Preserve priority levels, ranking, queue, mute policy,
  # playback-owner checks and the safe return procedure.
```
