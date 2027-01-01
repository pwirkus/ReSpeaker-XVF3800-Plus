"""Exercise the published example with the HA script runner and fake devices."""

import asyncio
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from homeassistant.core import Context, HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.script import Script
from homeassistant.util.yaml import load_yaml


EXAMPLE = Path(__file__).resolve().parents[1] / "examples/homeassistant/plum-notifications.yaml"
PLAYER = "media_player.respeaker_example"
DYNAMIC = "switch.respeaker_example_dynamic_volume"
FEEDBACK = "sensor.respeaker_example_audio_priorytet_ha"
MEMORY = "input_text.audio_plum_priorytet"


async def run_case(case):
    with TemporaryDirectory() as config_dir:
        hass = HomeAssistant(config_dir)
        hass.states.async_set(PLAYER, "idle", {"volume_level": 0.3, "is_volume_muted": True})
        hass.states.async_set(DYNAMIC, "on")
        hass.states.async_set(FEEDBACK, "Nieaktywny")
        hass.states.async_set(MEMORY, '{"v":1,"h":false}')
        hass.states.async_set("assist_satellite.respeaker_example", "idle")
        hass.states.async_set("switch.respeaker_example_timer_ringing", "off")
        playback_calls = []

        async def set_memory(call):
            value = call.data["value"]
            assert isinstance(value, str), "priority memory must be a JSON string"
            record = json.loads(value)
            held = record["h"]
            if held:
                assert isinstance(record["o"], str), "owner must be a string"
            hass.states.async_set(MEMORY, value)
            if case != "no_acknowledgment":
                hass.states.async_set(FEEDBACK, "Aktywny" if held else "Nieaktywny")

        async def switch_on(_call):
            hass.states.async_set(DYNAMIC, "on")

        async def switch_off(_call):
            hass.states.async_set(DYNAMIC, "off")

        def set_player_state(state, **attributes):
            previous = hass.states.get(PLAYER)
            hass.states.async_set(PLAYER, state, {**previous.attributes, **attributes})

        async def set_volume(call):
            set_player_state("idle", volume_level=float(call.data["volume_level"]))

        async def mute(call):
            set_player_state("idle", is_volume_muted=call.data["is_volume_muted"])

        async def speak(call):
            playback_calls.append(call.data["message"])
            set_player_state("playing")
            end_state = "unavailable" if case == "disconnect" else "idle"
            hass.loop.call_later(0.05, set_player_state, end_state)

        hass.services.async_register("input_text", "set_value", set_memory)
        hass.services.async_register("switch", "turn_on", switch_on)
        hass.services.async_register("switch", "turn_off", switch_off)
        hass.services.async_register("media_player", "volume_set", set_volume)
        hass.services.async_register("media_player", "volume_mute", mute)
        hass.services.async_register("tts", "speak", speak)

        sequence = load_yaml(str(EXAMPLE))["script"]["plum_priority_notification_example"]["sequence"]
        # Shorten test waits only; keep YAML conditions, actions and timeout handling.
        for action in sequence:
            if "wait_template" in action:
                action["timeout"] = {"milliseconds": 500}
            if "delay" in action:
                action["delay"] = {"milliseconds": 1}
        script = Script(hass, cv.SCRIPT_SCHEMA(sequence), "Priority example", "script")
        await asyncio.wait_for(script.async_run({"message": "Fixture TTS"}, context=Context()), timeout=5)

        record = json.loads(hass.states.get(MEMORY).state)
        if case == "no_acknowledgment":
            assert playback_calls == [], case
            assert record["h"] is True, case
            assert hass.states.get(DYNAMIC).state == "on", case
        elif case == "disconnect":
            assert playback_calls == ["Fixture TTS"], case
            assert record["h"] is True, case
            assert hass.states.get(DYNAMIC).state == "off", case
        else:
            assert playback_calls == ["Fixture TTS"], case
            assert record["h"] is False, case
            assert hass.states.get(DYNAMIC).state == "on", case
            player = hass.states.get(PLAYER)
            assert player.attributes["is_volume_muted"] is True, case
            assert abs(player.attributes["volume_level"] - 0.3) < 0.005, case
        print(f"PASS: {case}")


async def main():
    for case in ("success", "no_acknowledgment", "disconnect"):
        await run_case(case)


if __name__ == "__main__":
    asyncio.run(main())
