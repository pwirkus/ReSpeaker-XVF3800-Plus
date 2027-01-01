#!/usr/bin/env python3
"""Exercise the actual voice-stop timing lambdas using simulated device state.

This catches timing/guard regressions without ESPHome dependencies or hardware.
It does not test the audio pipeline, HA coordinator or ESPHome action dispatch.
"""
import pathlib
import subprocess
import tempfile
import textwrap

ROOT = pathlib.Path(__file__).resolve().parents[1]
LINES = (ROOT / "packages/voice-stop.yaml").read_text().splitlines()


def lambda_body(*markers):
    """Select a uniquely identifiable YAML block lambda by its C++ contents."""
    matches = []
    for i, line in enumerate(LINES):
        if line.strip() not in ("lambda: |", "- lambda: |"):
            continue
        indent = len(line) - len(line.lstrip())
        block = []
        for following in LINES[i + 1:]:
            if following.strip() and len(following) - len(following.lstrip()) <= indent:
                break
            block.append(following)
        body = textwrap.dedent("\n".join(block))
        if all(marker in body for marker in markers):
            matches.append(body)
    if len(matches) != 1:
        raise AssertionError(f"Expected one lambda containing {markers!r}, got {len(matches)}")
    return matches[0]


def main():
    source = r"""
#include <cassert>
#include <cstdint>
#include <iostream>
#include <string>
#include <limits>
#define id(x) x
#define ESP_LOGD(...) ((void)0)

struct Switch { bool state = false; };
struct VA {
    bool running = false;
    bool is_running() const { return running; }
};
namespace media_player {
enum State { MEDIA_PLAYER_STATE_IDLE, MEDIA_PLAYER_STATE_ANNOUNCING };
}
struct Player {
    media_player::State state = media_player::MEDIA_PLAYER_STATE_IDLE;
};
static Switch voice_stop_announcements_enabled, mic_mute_switch, timer_ringing;
static VA va;
static Player external_media_player;
static bool assist_ha_connected, assist_priority_valid, assist_priority_held;
static bool vs_assist_pending, vs_assist_live, vs_external_live, vs_request_pending;
static uint32_t vs_assist_since, vs_armed_at, vs_external_since, vs_window_sequence;
static uint32_t vs_request_sequence, vs_requested_at, clock_ms;
static std::string vs_token;

uint32_t millis() { return clock_ms; }
void reset(uint32_t start = 100) {
    clock_ms = start;
    voice_stop_announcements_enabled.state = true;
    assist_ha_connected = assist_priority_valid = true;
    assist_priority_held = mic_mute_switch.state = timer_ringing.state = va.running = false;
    vs_assist_pending = vs_assist_live = vs_external_live = vs_request_pending = false;
    vs_assist_since = vs_armed_at = vs_external_since = vs_window_sequence = 0;
    vs_request_sequence = vs_requested_at = 0;
    vs_token.clear();
    external_media_player.state = media_player::MEDIA_PLAYER_STATE_IDLE;
}
void advance(uint32_t ms) { clock_ms += ms; }
void announcement() {
    external_media_player.state = media_player::MEDIA_PLAYER_STATE_ANNOUNCING;
}
void idle() {
    external_media_player.state = media_player::MEDIA_PLAYER_STATE_IDLE;
}
"""
    functions = [
        ('void arm(std::string token)', 'Routine grant refused'),
        ('void refresh()', 'const bool announcing ='),
        ('bool listen()', 'if (id(mic_mute_switch).state ||'),
        ('bool detect()', '!id(vs_assist_pending) && !id(vs_assist_live) &&', '!id(vs_request_pending) &&'),
        ('void request()', '++id(vs_request_sequence);'),
        ('bool confirm(std::string token, std::string request_id)', 'request_id == std::to_string'),
    ]
    for signature, *markers in functions:
        source += f"\n{signature} {{\n{lambda_body(*markers)}\n}}\n"

    source += r"""
void live_after(uint32_t delay) {
    arm("routine");
    refresh();
    advance(delay);
    announcement();
    refresh();
    assert(vs_external_live && vs_token == "routine");
}
std::string request_id() { return std::to_string(vs_request_sequence); }

int main() {
    // Delayed start works; no Stop model during preparation or the first second.
    reset();
    arm("routine");
    advance(15000);
    refresh();
    assert(vs_token == "routine" && !vs_external_live && !listen() && !detect());
    announcement();
    refresh();
    advance(999);
    assert(!listen() && !detect());
    advance(1);
    assert(listen() && detect());
    request();
    assert(!listen() && !detect());
    assert(!confirm("wrong", request_id()));
    assert(!confirm("routine", "wrong"));
    assert(confirm("routine", request_id()));
    advance(5000);
    assert(confirm("routine", request_id()));
    advance(1);
    assert(!confirm("routine", request_id()));
    refresh();
    assert(!vs_request_pending && detect());

    // The start deadline is exclusive; no stale grant can authorize late audio.
    reset();
    arm("routine");
    advance(30000);
    announcement();
    refresh();
    assert(vs_token.empty() && !listen() && !detect());
    arm("new");
    assert(vs_token.empty());  // Can't arm an already playing announcement.

    // A very late but valid start gets its own full live window.
    reset();
    live_after(29999);
    advance(119999);
    refresh();
    assert(vs_external_live && listen() && detect());
    request();
    assert(confirm("routine", request_id()));
    advance(1);  // Check actions even before the next 100 ms refresh.
    assert(!listen() && !detect() && !confirm("routine", request_id()));
    refresh();
    assert(vs_token.empty() && !vs_external_live && !vs_request_pending);

    // Normal end revokes the grant; a different item can't inherit it.
    reset();
    live_after(10);
    advance(1000);
    request();
    idle();
    refresh();
    announcement();
    refresh();
    assert(vs_token.empty() && !detect() && !confirm("routine", request_id()));

    // Priority, HA loss, invalid priority, mute, timer, Assist and switch off
    // must revoke while preparing; recheck while playing, before refresh.
    for (int guard = 0; guard < 7; ++guard) {
        auto block = [guard]() {
            switch (guard) {
                case 0: assist_priority_held = true; break;
                case 1: assist_ha_connected = false; break;
                case 2: assist_priority_valid = false; break;
                case 3: mic_mute_switch.state = true; break;
                case 4: timer_ringing.state = true; break;
                case 5: va.running = true; break;
                case 6: voice_stop_announcements_enabled.state = false; break;
            }
        };
        reset();
        arm("routine");
        advance(20000);
        block();
        refresh();
        assert(vs_token.empty());
        reset();
        live_after(15000);
        advance(1000);
        assert(detect());
        block();
        assert(!detect());
        request();  // Simulate an earlier outstanding request.
        assert(!confirm("routine", request_id()));
        refresh();
        assert(vs_token.empty() && !vs_request_pending);
    }

    // Unsigned elapsed-time calculations are safe across millis() wraparound.
    reset(std::numeric_limits<uint32_t>::max() - 15000);
    live_after(20000);
    advance(1000);
    assert(detect());
    request();
    advance(5001);
    assert(!confirm("routine", request_id()));
    advance(120000 - 6001);
    refresh();
    assert(vs_token.empty());

    std::cout << "Voice Stop timing and guard tests passed\n";
}
"""
    with tempfile.TemporaryDirectory() as tmp:
        cpp = pathlib.Path(tmp) / "voice_stop.cpp"
        exe = pathlib.Path(tmp) / "voice_stop"
        cpp.write_text(source)
        subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror",
                        str(cpp), "-o", str(exe)], check=True)
        subprocess.run([str(exe)], check=True)


if __name__ == "__main__":
    main()
