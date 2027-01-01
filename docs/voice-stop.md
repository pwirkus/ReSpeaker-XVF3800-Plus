# Voice stop for routine HA announcements

I added this because I wanted to say “Stop” during a long Home Assistant announcement without dropping the remaining messages. It uses the existing formatBCE Stop model; normal Assist replies and timer Stop/Snooze paths stay local. The **Stop głosowy komunikatów** switch (`mdi:stop-circle-outline`) is off by default and needs a compatible HA coordinator.

I tested it with two TTS messages in my own HA queue: the first was interrupted by voice, and the second played normally. See [test notes](testing.md) for the versions and the scenarios that remain open.

## Why a confirmation from HA?

The pinned ESPHome 2026.12.3 speaker_source player clears its selected pipeline's playlist when it receives STOP ([source](https://github.com/esphome/esphome/blob/2026.12.3/esphome/components/speaker_source/speaker_source_media_player.cpp)). Even with `announcement: true`, ESP can't tell a routine message from a safety alarm just by looking at the ANNOUNCING state. The existing `h` priority flag alone does not establish a routine owner.

To keep the remaining messages in the queue, the HA coordinator must hold its queue in HA, send **one announcement at a time** (no ESP enqueue), and explicitly grant a unique token only to its current routine item. Do not mix independent writers, or use this as a safety-alarm gate. If your coordinator cannot guarantee exclusive routine playback and revoke a token before preemption, leave the feature off.

## Actions

Replace `respeaker_example` with the actual node prefix shown in HA > Developer Tools > Actions. The switch must be on, the Assist connection and priority record valid and inactive, and no existing announcement, Assist session or ringing timer may be active when arming. Music may be playing on the separate media pipeline.

| ESPHome action suffix | Parameters | Purpose |
| --- | --- | --- |
| `voice_stop_arm` | `token` (nonempty string, max 64 characters) | Grant the next single routine announcement; call before TTS |
| `voice_stop_disarm` | `token` | Revoke only the matching grant, before priority takeover or at completion |
| `voice_stop_confirm` | `token`, `request_id` (strings) | Confirm an outstanding matching request; rechecks device state and priority immediately before issuing announcement STOP |

In the v1.1.1 candidate, a grant expires if ANNOUNCING is not observed within 30 seconds of arming, or 120 seconds after ANNOUNCING is first observed. These are separate windows: slow TTS generation or buffering no longer consumes the live Stop window. The released v1.1.0 uses the earlier limits (10 seconds to start, 120 seconds from arming). It is revoked when playback ends, the microphone is muted, HA connection/priority becomes invalid, priority becomes active, Assist or a timer takes over, or the switch is turned off. Once playback has been announcing for about one second, Stop can be detected. Requests expire after five seconds. A refused or expired request does not stop audio. Tokens are correlation identifiers, not credentials or authorization for untrusted clients.

The coordinator must still revoke the grant on a start timeout or error, and must never reuse it for another message. Its own playback-start timeout may be shorter than the firmware window: increasing the firmware limit does not extend the HA timeout. Do not retry arming an already playing message, run a second writer or renew an expired token. All ownership, priority and preemption rules below still apply.

The action calls are not acknowledgments of success. In particular, an ignored arm or confirm call might still return normally to HA.

## Events

In the ESPHome integration allow the device to perform Home Assistant actions so it can emit events. If this permission is disabled, no routine stop confirmation can happen.

- `esphome.xvf3800_voice_stop_request` — ESP detected Stop in a granted routine playback window. No stop command has been issued yet.
- `esphome.xvf3800_voice_stop_issued` — ESP rechecked the same request and issued STOP for the announcement pipeline. This is not a playback-finished or confirmation-of-interruption event.

Both events contain the configured node name (`node`), HA's routine owner `token`, a string `request_id` and `window_sequence`. Match the node, current live owner, token and request before confirming or updating the item. The sequence is local to the device and resets on reboot; never reuse an owner token across playback attempts. Keep a request outstanding briefly until it completes/expires; the device will not issue two stop commands for one confirmed token.

## Integrating an existing coordinator

These are **integration fragments**, not a standalone alarm manager. The script and entity names below are placeholders; the coordinator is the only writer to its own state and executes requests in its existing serialization/ownership logic. The public queued priority example is not modified: it deliberately holds `h: true` and is ineligible for routine Stop. Do not install a second independent coordinator.

1. For a routine item, verify no active/pending priority or Assist/timer, no other announcement, and a valid `{"v":1,"h":false}` priority record.
2. Keep the remaining queue in HA. Establish a unique routine owner token before the following actions, then call `voice_stop_arm` and play exactly one TTS message using the normal HA announcement path.

```yaml
# Inside your existing, serialized routine-playback sequence.
# routine_token is the unique owner token already recorded by the manager.
- action: esphome.respeaker_example_voice_stop_arm
  data: >-
    {{ dict(token=routine_token | string) }}
- action: tts.speak
  target:
    entity_id: tts.example_engine
  data:
    media_player_entity_id: media_player.respeaker_example
    message: "{{ message }}"
```

3. While the message is active, route the request event to the same coordinator. An example automation forwards the event; it does not stop the player itself.

```yaml
alias: ReSpeaker routine Stop request
triggers:
  - trigger: event
    event_type: esphome.xvf3800_voice_stop_request
conditions:
  - condition: template
    value_template: "{{ trigger.event.data.node == 'respeaker-example' }}"
actions:
  - action: script.turn_on
    target:
      entity_id: script.example_audio_coordinator
    data: >-
      {{ dict(variables=dict(
           operation='voice_stop_request',
           node=trigger.event.data.node | string,
           token=trigger.event.data.token | string,
           request_id=trigger.event.data.request_id | string,
           window_sequence=trigger.event.data.window_sequence | string
         )) }}
mode: parallel
max: 5
```

The existing coordinator must accept a stop request while a routine message is playing (do not queue that request behind the full playback). It must serialize the ownership decision with preemption and recheck all of these conditions **immediately before** confirming: matching device and current live routine owner token, request for that window, separate HA queue with no other ESP announcement queued, currently announcing, valid inactive HA priority record, no pending protected audio or timer/Assist. If any check fails, ignore the request. After recording the pending request for the current owner, call:

```yaml
# Only inside the owner's confirmed routine stop path.
- action: esphome.respeaker_example_voice_stop_confirm
  data: >-
    {{ dict(token=current_routine_token | string,
            request_id=accepted_request_id | string) }}
```

Handle the matching `esphome.xvf3800_voice_stop_issued` event (same device, token, request ID) and observe the actual end of the current item's playback. Record it as interrupted only if the coordinator can establish that outcome; if completion and Stop race, use an unknown/stop-requested outcome instead of claiming it was fully heard. Continue the HA queue normally. Don't clear all scripts, mute state, priority memory or PLUM.

4. On completion, errors or before handing playback to another owner (especially priority/emergency audio), revoke the token. Do not queue or preempt the routine player concurrently with confirming Stop.

```yaml
- action: esphome.respeaker_example_voice_stop_disarm
  data: >-
    {{ dict(token=current_routine_token | string) }}
```

If you cannot maintain this single-owner contract, disable the new switch. Neither the device nor the event can determine which URI is currently audible across a seamless transition to another message. The normal formatBCE wake words can still interrupt playback as before; this extension does not globally prevent all methods of silencing alarms. Do not rely on this speaker path as the sole safety alarm.

## My HA integration

I kept my original queued announcement script (`mode: queued`, maximum 20), single-message playback, priority handover and shared PLUM manager. My manager now owns the short Stop transactions in addition to the volume priority decisions. Separate HA event handlers forward the request and issued events without waiting for the entire TTS queue.

- Each playback attempt gets a fresh token. Only the current routine item can authorize the request, and the matching node, token, request ID, sequence and five-second request window are checked.
- The manager revokes the grant at the end of playback, on priority takeover, when the relevant entities become unavailable, and at HA startup. That does not clear the PLUM priority record.
- After an accepted Stop, my manager records `voice_stop_unknown`, not `done`, and does not replay the item. The next queued message continues normally. A stop-issued event alone cannot establish what was heard.
- Keep token and request identifiers as strings. In HA templates I render complete data maps (as in the fragments above) to avoid numeric-looking identifiers being converted to numbers. If you store the grant as JSON in a text helper, serialize it as a string and respect the helper's length limit.
- Keep the existing priority and alarm behavior. The routine path is opt-in; it is not a replacement for protected notification or emergency playback.

This describes how my own manager works, rather than a complete drop-in HA package. Adapt the fragments to your existing queue and manager, validate the resulting HA configuration, and test the ownership and recovery cases. A HA `script.queued` queue is not persistent across a restart.

## Installation and rollback

Use the published v1.1.0 release below for the voice-stop feature and icon. The delayed-start fix is a candidate until it has been built and tested separately. Keep the existing BCE 2026.12.6 base, secrets and OTA configuration.

```yaml
  xvf3800_plus: "github://pwirkus/ReSpeaker-XVF3800-Plus/packages/xvf3800-plus.yaml@v1.1.0"
```

Validate and compile before uploading. Keep using the release tag until a newer version is tested and published. The v1.0.0 release remains unchanged. Plus includes PLUM and voice-stop internally; do not include either separately. LD2450 remains opt-in.

After installation, first test the base Assist and timer behavior with the switch off, then test one non-critical TTS on a separate test setup with the coordinator. See [testing.md](testing.md). No live HA changes are installed by fetching the ESPHome package.

Turn the switch off to disable routine voice stop; remove or disable the associated HA event handling if you roll back. To return to the stable audio firmware, rebuild and install using:

```yaml
  xvf3800_plus: "github://pwirkus/ReSpeaker-XVF3800-Plus/packages/xvf3800-plus.yaml@v1.0.0"
```
