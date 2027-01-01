# Home Assistant integration

I use the ReSpeaker for everyday announcements, Assist and priority audio (such as my alarm and doorbell). Plus handles volume on the device; Home Assistant still decides when and what to play.

If you already have your own priority manager, keep it and its helper. The examples below are for a separate test setup.

## Priority helper

The HA Text helper `input_text.audio_plum_priorytet` stores a JSON object with up to 255 characters:

| Field | Type | Meaning |
| --- | --- | --- |
| `v` | integer (exactly 1) | Record version |
| `h` | boolean | Priority audio is holding volume |
| `o` | string (optional) | Run identifier used by the example, not an authorization token |
| `p` | number (optional) | Prior player volume (0–1) |
| `d` | boolean (optional) | Prior Dynamic Volume switch state |
| `b` | boolean (optional) | Prior mute state |
| `l` | number (optional) | Requested notification level (0–1) |

ESPHome only reads `v` and `h`; the HA script handles the other fields. If the record is missing, invalid, has the wrong version or the Assist client disconnects, Plus stops automatic volume adjustments rather than assuming priority is inactive. Once the helper reports a valid inactive state, PLUM can resume after the recovery delay and a new filtered RMS reading. Connection checking here uses the Assist client, not every possible HA client.

### New installation only

Create a Text helper in HA (maximum length 255), or use the example package. Don't set an initial value that resets it on every HA restart. Make sure no priority owner, queued notification, Assist session, timer or playback is active, then initialize the helper once in Developer Tools → Actions:

```yaml
action: input_text.set_value
target:
  entity_id: input_text.audio_plum_priorytet
data:
  value: >-
    {"v":1,"h":false}
```

**Skip this step if your existing priority manager is working.**

## Quiet hours and Assist

The firmware selects the Assist day/night level without changing the player's mute state. A Home Assistant policy that globally mutes the XVF3800 (for example 23:30–05:00) also silences its Assist replies; selecting the nighttime slider does not override mute. If quiet hours should apply only to routine announcements, implement that restriction in the HA announcement coordinator and leave mute unchanged on the player. Keep priority and manual-mute handling in the same HA manager.

## Optional voice stop

I integrated Stop with my existing TTS queue and PLUM priority manager. The speaker requests permission to stop only the current routine announcement. HA checks the live owner and token before confirming; it then continues the original FIFO queue. A stopped item isn't replayed or marked as fully heard.

In my live test, the first of two queued messages stopped on the spoken command, and the second played normally. I kept one queue and one priority manager. The switch is off by default; enabling it alone is not sufficient. The [voice stop guide](voice-stop.md) describes the protocol so you can adapt your own coordinator. The example below is still separate from my working HA setup and does not implement this protocol.

## Entities

| Origin | Controls |
| --- | --- |
| Home Assistant | One shared Text helper; one coordinating script/manager |
| ESPHome / PLUM | Dynamic Volume, Anchor, Strength, RMS, calibration |
| XVF3800 Plus | Assist day/night sliders, LED switch, seven diagnostics, optional routine Stop switch |

There is no need to duplicate the ESPHome volume sliders or calibration controls as helpers in HA.

## Optional queued notification example

I've included a [small example HA package](../examples/homeassistant/plum-notifications.yaml) with a helper and a queued TTS script. It's not the manager I use at home and still needs testing on a running HA system. Try it on a separate test installation with an idle speaker; it must be the only script managing that helper.

If you use HA YAML packages, enable them under your existing `homeassistant:` section and save the file in your packages directory. See [Home Assistant packages](https://www.home-assistant.io/docs/configuration/packages/). Check your configuration before restarting or reloading HA.

Replace the following IDs in the example with the actual entities in your installation:

| Placeholder | Purpose |
| --- | --- |
| `media_player.respeaker_example` | ReSpeaker media player |
| `switch.respeaker_example_dynamic_volume` | PLUM Dynamic Volume |
| `assist_satellite.respeaker_example` | Assist satellite (must report idle when available) |
| `switch.respeaker_example_timer_ringing` | Timer ringing switch |
| `sensor.respeaker_example_audio_priorytet_ha` | Diagnostic text sensor “Audio - priorytet HA”, whose HA domain is sensor; check actual entity ID |
| `tts.example_engine` | Your TTS provider |

The script expects the Polish diagnostic states `Aktywny` and `Nieaktywny`. That diagnostic confirms whether priority is active, not which run owns it, so only one coordinator should write to the helper.

The script queues up to five runs and checks that the speaker is idle and the helper is valid. It saves the previous volume, PLUM and mute states, sets a priority hold with a run ID and waits for ESPHome to acknowledge it. Then it turns off PLUM, unmutes, sets the requested volume and plays the message.

After playback starts and finishes, it checks that the same run still owns the hold. It restores volume only if the current level still matches the requested value, and turns PLUM back on only if it was on before and the level still matches. It respects a new manual mute, restores the previous mute state when appropriate and releases only its own hold. Comparing volume levels can't detect every external volume change.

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

This simply plays TTS; add your own queue and priority checks if needed.

### Failure and recovery

- Messages play in queue order. The example can't interrupt normal audio for alarms, so **don't use it to control safety or emergency alarms**.
- After a timeout, stopped script, TTS error or HA restart, the helper may still hold `h: true` and PLUM, mute or volume may need manual recovery. A new run won't proceed with unknown priority state.
- Very short TTS may skip the observable playing/buffering state. Test with your selected TTS provider and real entity states. Other sources can change playback states; idle alone is not proof of completion.
- For manual recovery first stop new submissions and inspect pending/running scripts, priority owner and saved record, player and Assist activity, timer and mute. Confirm there is no delayed or queued audio. Recover the desired volume/mute/PLUM settings intentionally, then release the correct owner only if safe. Do not schedule any automatic reset of the helper.
- Other integrations can still interfere. In particular, simultaneous writes, external changes back to the same volume and unrelated playback are not fully tracked.
- Validate YAML in HA and exercise the scenarios in [testing.md](testing.md) before considering the example ready.

## Existing advanced HA manager: validation fragment

My own setup uses a more advanced priority manager. It handles multiple owners, priority levels, interruptions, restart recovery and ownership checks. It also has a separate path for preparing critical audio when an earlier priority record is invalid.

Below is **just the first part of the validation sequence**, not the complete manager. It rejects routine and maintenance changes when the memory is invalid, but allows designated `prepare` operations to continue through the existing logic. It doesn't play audio or take ownership on its own. Adapt the entity IDs and policy names to your existing manager and keep its queue, priority, mute and restoration logic. Don't install this fragment as a standalone script.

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
