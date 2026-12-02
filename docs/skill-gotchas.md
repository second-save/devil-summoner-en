references/emulator-qa.md: Saturn/Ymir on macOS 27: `screencapture -l` fails ("could not create image from window") and Ymir opens on another Space; grab the window with ScreenCaptureKit (tools/wingrab.swift, needs NSApplication.shared first).
references/emulator-qa.md: Ymir (SDL3) ignores CGEventPostToPid; it must be frontmost. Activating through System Events costs seconds a press and makes key timings drift; NSRunningApplication.activateWithOptions in the same JXA call is fast.
references/emulator-qa.md: Ymir 0.4.1 can abort at start in MIDIService (CoreMIDI) even with MIDI set to None; just relaunch.
references/emulator-qa.md: Ymir savestates are per disc hash folder and hold overlays/fonts in RAM: after code changes cold-boot, or the old resident font/code runs.
references/platform-ps1.md (SH-2 too): `mov.w #0x8000` from a pool sign-extends to 0xFFFF8000; compare against a zero-extended word only after extu.w.
pyghidra: a helper named tools/ghidra.py shadows the `ghidra` package (ImportError GhidraApplicationLayout); name it gh.py. SH-2 literal pools are not folded even with the block read-only: substitute pool values in the C text.
