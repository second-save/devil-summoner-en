#!/usr/bin/env python3
"""Boot a disc in Ymir 0.4.1 with a private profile (build/ymir-profile/, never the user's), wait,
screenshot the Ymir window into build/smoke/<name>.png, kill Ymir by PID.
usage: smoke.py CUE [NAME] [--wait S] [--keys "20:f,24:k,30:w*1.5"]   (--keys: at T seconds press key; *S holds it S seconds)
Pad 1 in the default profile: Start = F/G/H, A/B/C = J/K/L, X/Y/Z = U/I/O, D-pad = W/A/S/D, L/R = Q/E.
Keys are sent with System Events (needs Accessibility permission for the terminal app);
screencapture -l needs Screen Recording permission."""
import os, re, sys, time, subprocess, signal, argparse
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
YMIR = os.path.expanduser('~/Downloads/ymir-macos-arm64-v0.4.1/ymir-sdl3.app/Contents/MacOS/ymir-sdl3')
BIOS = os.path.expanduser('~/Downloads/Sega Saturn BIOS (J) (1.00).bin')
PROFILE = os.path.join(ROOT, 'build', 'ymir-profile')

def window_id(pid):
    """Id of the largest layer-0 window of `pid`, on any Space (CGWindowList via JXA; no pyobjc needed)."""
    js = ('ObjC.import("CoreGraphics"); var l = ObjC.deepUnwrap(ObjC.castRefToObject('
          '$.CGWindowListCopyWindowInfo(0, 0)));'
          f'var w = l.filter(w => w.kCGWindowOwnerPID == {pid} && w.kCGWindowLayer == 0)'
          '.sort((a, b) => b.kCGWindowBounds.Width * b.kCGWindowBounds.Height - a.kCGWindowBounds.Width * a.kCGWindowBounds.Height);'
          'w.length ? String(w[0].kCGWindowNumber) : ""')
    r = subprocess.run(['osascript', '-l', 'JavaScript', '-e', js], capture_output=True, text=True)
    return r.stdout.strip()

WINGRAB = os.path.join(ROOT, 'build', 'wingrab')
def grab(wid, png):
    """ScreenCaptureKit window grab (tools/wingrab.swift): screencapture -l fails on this macOS and the
    window usually sits on another Space."""
    if not os.path.exists(WINGRAB):
        subprocess.run(['swiftc', '-O', os.path.join(ROOT, 'tools', 'wingrab.swift'), '-o', WINGRAB], check=True)
    for _ in range(4):  # SCK sometimes fails right after a focus change
        r = subprocess.run([WINGRAB, wid, png], capture_output=True, text=True)
        if r.returncode == 0: return
        time.sleep(0.3)
    print(f'grab failed: {r.stderr.strip()}', file=sys.stderr)

def configure():
    """Generate the private profile on first use, then point it at the BIOS and mute audio."""
    toml = os.path.join(PROFILE, 'Ymir.toml')
    if not os.path.exists(toml):
        os.makedirs(PROFILE, exist_ok=True)
        p = subprocess.Popen([YMIR, '-p', PROFILE, '-P'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            time.sleep(0.2)
            if os.path.exists(toml): break
        time.sleep(1); p.terminate(); p.wait(10)
    os.makedirs(os.path.join(PROFILE, 'state', 'updates'), exist_ok=True)  # marker: skip the update-check popup
    open(os.path.join(PROFILE, 'state', 'updates', '.onboarded'), 'a').close()
    smpc = os.path.join(PROFILE, 'state', 'smpc-none.bin')  # Ymir names it "none" for an override IPL path
    if not os.path.exists(smpc) or open(smpc, 'rb').read()[7] == 0:
        # SMPC SMEM of a set-up console (language/clock set): skips the BIOS date-setting screen
        open(smpc, 'wb').write(bytes.fromhex('010000000000000501d8ffffffffffffff804c242d00000000'))
    s = open(toml).read()
    s2 = re.sub(r"Mute = \w+", "Mute = true", s, count=1)
    # a paired gamepad's stick (drift) held the pad's vertical axis and swallowed W/S: keyboard D-pad only
    s2 = s2.replace("DPad = [ 'GamepadDPad@0', 'GamepadLeftStick@0' ]", "DPad = [ ]")
    # W/A/S (not D) are often swallowed (macOS press-and-hold?): pad-1 D-pad also on the arrows, taken from pad 2
    def binds(sec, f):
        nonlocal s2
        i = s2.find(f'[{sec}]'); j = s2.find('\n[', i + 1); j = len(s2) if j < 0 else j
        if i >= 0: s2 = s2[:i] + f(s2[i:j]) + s2[j:]
    binds('Input.Port2.ControlPad.Binds', lambda t: re.sub(r"'(Up|Down|Left|Right)', ", '', t))
    binds('Input.Port1.ControlPad.Binds', lambda t: re.sub(r"\n(\s*)(Up|Down|Left|Right) = \[ '(\w)' \]",
                                                         r"\n\1\2 = [ '\3', '\2' ]", t))
    s2 = re.sub(r"(\[System\.IPL\]\s*Override = )\w+(\s*Path = )'[^']*'", lambda m: f"{m[1]}true{m[2]}'{BIOS}'", s2)
    if s2 != s:
        open(toml, 'w').write(s2)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cue'); ap.add_argument('name', nargs='?', default='smoke')
    ap.add_argument('--wait', type=float, default=25); ap.add_argument('--keys', default='')
    ap.add_argument('--shots', default='', help='extra screenshots at these seconds: "60,70" -> NAME_60.png ...')
    a = ap.parse_args()
    configure(); os.makedirs(os.path.join(ROOT, 'build', 'smoke'), exist_ok=True)
    png = os.path.join(ROOT, 'build', 'smoke', a.name + '.png')
    p = subprocess.Popen([YMIR, '-p', PROFILE, '-d', os.path.abspath(a.cue)],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        t0 = time.time()
        events = [(float(t), k) for t, k in (x.split(':') for x in a.keys.split(',') if x)]
        events += [(float(t), None) for t in a.shots.split(',') if t]
        for at, key in sorted(events, key=lambda e: (e[0], e[1] is None)):
            time.sleep(max(0, at - (time.time() - t0)))
            if key:  # "w*1.5" holds W for 1.5 s
                k, _, hold = key.partition('*')
                press(p.pid, k, float(hold or 0.15))
            else:
                shot = os.path.join(ROOT, 'build', 'smoke', f'{a.name}_{int(at)}.png')
                grab(window_id(p.pid), shot)
        time.sleep(max(0, a.wait - (time.time() - t0)))
        wid = window_id(p.pid)
        if not wid:
            sys.exit('no Ymir window found')
        grab(wid, png)
        print(png)
    finally:
        p.send_signal(signal.SIGTERM)
        try: p.wait(5)
        except subprocess.TimeoutExpired: p.kill(); p.wait()

# macOS virtual key codes (ANSI layout) for Ymir's default pad-1 binds
KEYCODES = {'a': 0, 's': 1, 'd': 2, 'f': 3, 'h': 4, 'g': 5, 'q': 12, 'w': 13, 'e': 14, 'o': 31, 'u': 32,
            'i': 34, 'l': 37, 'j': 38, 'k': 40, 'return': 36, 'space': 49, 'escape': 53,
            'f2': 120, 'f3': 99, 'f12': 111,
            'left': 123, 'right': 124, 'down': 125, 'up': 126}  # F2 quicksave, F3 quickload (Ymir defaults)

def press(pid, key, hold=0.15):
    """Bring Ymir (by PID) to the front, then hold a key for `hold` s with CGEvents (a zero-length
    System Events keystroke falls between two emulated frames and is not seen by the game)."""
    # CGEventPostToPid is ignored by SDL: Ymir must be frontmost. One JXA call (NSRunningApplication, no
    # System Events round-trip, which took seconds a press and made key timings drift).
    js = ('ObjC.import("AppKit"); ObjC.import("CoreGraphics");'
          f'var a = $.NSRunningApplication.runningApplicationWithProcessIdentifier({pid});'
          'if (!a.active) { a.activateWithOptions(2); delay(0.25); }'
          f'var k = {KEYCODES[key]};'
          '$.CGEventPost($.kCGHIDEventTap, $.CGEventCreateKeyboardEvent(null, k, true));'
          f'delay({hold});'
          '$.CGEventPost($.kCGHIDEventTap, $.CGEventCreateKeyboardEvent(null, k, false));')
    r = subprocess.run(['osascript', '-l', 'JavaScript', '-e', js], capture_output=True, text=True)
    if r.returncode:
        print(f'key {key!r} not sent: {r.stderr.strip()}', file=sys.stderr)

if __name__ == '__main__':
    main()
