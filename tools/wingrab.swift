// Capture one window (by CGWindowID) to PNG with ScreenCaptureKit, even when it is on another Space.
// usage: wingrab WINDOW_ID OUT.png      (build: swiftc -O tools/wingrab.swift -o build/wingrab)
import Foundation
import AppKit
import ScreenCaptureKit
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

let args = CommandLine.arguments
guard args.count == 3, let wid = UInt32(args[1]) else { fputs("usage: wingrab WINDOW_ID OUT.png\n", stderr); exit(2) }
_ = NSApplication.shared  // initialises the CoreGraphics session
let sem = DispatchSemaphore(value: 0)
var code: Int32 = 1
Task {
    do {
        let content = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: false)
        guard let w = content.windows.first(where: { $0.windowID == wid }) else { fputs("window not found\n", stderr); sem.signal(); return }
        let cfg = SCStreamConfiguration()
        cfg.width = Int(w.frame.width) * 2; cfg.height = Int(w.frame.height) * 2
        cfg.showsCursor = false
        let img = try await SCScreenshotManager.captureImage(contentFilter: SCContentFilter(desktopIndependentWindow: w), configuration: cfg)
        let url = URL(fileURLWithPath: args[2]) as CFURL
        let dst = CGImageDestinationCreateWithURL(url, UTType.png.identifier as CFString, 1, nil)!
        CGImageDestinationAddImage(dst, img, nil)
        code = CGImageDestinationFinalize(dst) ? 0 : 1
    } catch { fputs("\(error)\n", stderr) }
    sem.signal()
}
sem.wait()
exit(code)
