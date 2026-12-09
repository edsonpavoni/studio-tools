// OracleEars: AirPods press -> talk to MsCurator.
//   single press  -> start / stop recording (Mac's built-in mic), then transcribe and send to her inbox
//   double press  -> play/pause your music
//   triple press  -> next track
// It holds macOS "Now Playing" with silent audio, which is how AirPods presses reach an app.
import Foundation
import AVFoundation
import MediaPlayer
import AppKit

let home = NSHomeDirectory()
let logPath = home + "/.cache/oracle_ears.log"
// Bundled copy: a login service may not read files inside Dropbox (CloudStorage).
// Source of truth: studio/voice/ears_transcribe.py; install.sh copies it here.
let transcribe = Bundle.main.resourcePath! + "/ears_transcribe.py"
let micName = "MacBook Pro Microphone"

func log(_ s: String) {
    let f = DateFormatter(); f.dateFormat = "yyyy-MM-dd HH:mm:ss"
    let line = "\(f.string(from: Date())) \(s)\n"
    if let h = FileHandle(forWritingAtPath: logPath) { h.seekToEndOfFile(); h.write(line.data(using: .utf8)!); h.closeFile() }
    else { FileManager.default.createFile(atPath: logPath, contents: line.data(using: .utf8)) }
}
func sound(_ name: String) { NSSound(named: NSSound.Name(name))?.play() }
func run(_ path: String, _ args: [String], done: (() -> Void)? = nil) {
    let p = Process(); p.executableURL = URL(fileURLWithPath: path); p.arguments = args
    let err = Pipe(); p.standardError = err
    p.terminationHandler = { t in
        let e = String(data: err.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
        if t.terminationStatus != 0 { log("\(URL(fileURLWithPath: path).lastPathComponent) failed (\(t.terminationStatus)): \(e.suffix(300))") }
        DispatchQueue.main.async { done?() }
    }
    do { try p.run() } catch { log("could not start \(path): \(error)") }
}

// ---- Now Playing claim (silent loop) ----
let fmt = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 1)!
let buf = AVAudioPCMBuffer(pcmFormat: fmt, frameCapacity: 44100)!; buf.frameLength = 44100
// Inaudible noise (~ -100 dB), not digital zero: macOS may not count pure silence as playing.
for i in 0..<Int(buf.frameLength) { buf.floatChannelData![0][i] = Float.random(in: -0.00001...0.00001) }
let engine = AVAudioEngine(); let player = AVAudioPlayerNode()
engine.attach(player); engine.connect(player, to: engine.mainMixerNode, format: fmt)
func claim() {
    if !engine.isRunning { try? engine.start() }
    player.scheduleBuffer(buf, at: nil, options: .loops); player.play()
    MPNowPlayingInfoCenter.default().nowPlayingInfo = [MPMediaItemPropertyTitle: "Oracle is listening for your tap",
                                                       MPMediaItemPropertyArtist: "MsCurator", MPNowPlayingInfoPropertyPlaybackRate: 1.0]
    // Flip paused -> playing so macOS sees a change and makes us Now Playing again.
    MPNowPlayingInfoCenter.default().playbackState = .paused
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { MPNowPlayingInfoCenter.default().playbackState = .playing }
}
func yield() {
    player.stop()
    MPNowPlayingInfoCenter.default().playbackState = .stopped
    MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
}

// ---- Music: let go of Now Playing, press the media key for the music app, take it back ----
func musicKey(_ key: String) {
    log("music \(key)")
    musicBusy = true
    yield()
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {
        run("/opt/homebrew/bin/hs", ["-c", "hs.eventtap.event.newSystemKeyEvent('\(key)',true):post(); hs.eventtap.event.newSystemKeyEvent('\(key)',false):post()"])
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { claim(); musicBusy = false }
    }
}

// ---- Recording ----
var transcribing = 0
final class Recorder: NSObject, AVCaptureFileOutputRecordingDelegate {
    let session = AVCaptureSession(); let out = AVCaptureAudioFileOutput()
    var recording = false
    var hitLimit = false
    var cancelled = false  // "Cancel recording" in the menu: stop without sending
    var take = 0  // which recording the 15-min timer belongs to
    override init() {
        super.init()
        let devs = AVCaptureDevice.DiscoverySession(deviceTypes: [.microphone], mediaType: .audio, position: .unspecified).devices
        guard let mic = devs.first(where: { $0.localizedName == micName }) ?? AVCaptureDevice.default(for: .audio),
              let input = try? AVCaptureDeviceInput(device: mic) else { log("no microphone"); return }
        log("mic: \(mic.localizedName)")
        session.addInput(input); session.addOutput(out)  // mic stays off until a press
    }
    func toggle(limit: Bool = false) {
        if recording {
            hitLimit = limit
            out.stopRecording(); recording = false; sound(limit ? "Glass" : "Pop")
        } else {
            if !session.isRunning { session.startRunning() }  // mic on only while recording
            let url = URL(fileURLWithPath: NSTemporaryDirectory() + "oracle_ears_\(Int(Date().timeIntervalSince1970)).m4a")
            out.startRecording(to: url, outputFileType: .m4a, recordingDelegate: self)
            recording = true; sound("Tink"); log("recording")
            // Safety: stop after 15 minutes if the second press never comes (2 min cut Edson off mid-message).
            take += 1; let mine = take
            DispatchQueue.main.asyncAfter(deadline: .now() + 900) { [weak self] in if self?.recording == true && self?.take == mine { self?.toggle(limit: true) } }
        }
    }
    func cancel() {
        guard recording else { return }
        cancelled = true; out.stopRecording(); recording = false; sound("Funk"); log("cancelled from menu")
    }
    func fileOutput(_ o: AVCaptureFileOutput, didFinishRecordingTo url: URL, from c: [AVCaptureConnection], error: Error?) {
        session.stopRunning()  // mic off again: the orange dot disappears
        log("recorded \(url.lastPathComponent) err=\(String(describing: error))")
        if cancelled {  // never transcribed; audio kept with the rejected ones
            cancelled = false; hitLimit = false
            let dir = NSHomeDirectory() + "/.cache/oracle_ears_rejected"
            try? FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true)
            try? FileManager.default.moveItem(atPath: url.path, toPath: dir + "/cancelled_" + url.lastPathComponent)
            return
        }
        // A recording stopped by the 15-min limit always reaches MsCurator (Edson, 2026-10-19).
        transcribing += 1
        run(NSHomeDirectory() + "/.local/share/oracle-ears/venv/bin/python", ["-I", transcribe, url.path] + (hitLimit ? ["--limit"] : [])) { transcribing -= 1 }
        hitLimit = false
    }
}

AVCaptureDevice.requestAccess(for: .audio) { ok in log("mic permission: \(ok)") }
let rec = Recorder()

let cc = MPRemoteCommandCenter.shared()
for c in [cc.togglePlayPauseCommand, cc.playCommand, cc.pauseCommand] {
    c.isEnabled = true; c.addTarget { _ in DispatchQueue.main.async { rec.toggle() }; return .success }
}
cc.nextTrackCommand.isEnabled = true
cc.nextTrackCommand.addTarget { _ in DispatchQueue.main.async { musicKey("PLAY") }; return .success }
cc.previousTrackCommand.isEnabled = true
cc.previousTrackCommand.addTarget { _ in DispatchQueue.main.async { musicKey("NEXT") }; return .success }

claim()
log("OracleEars started")

// Take "Now Playing" back every 3 s (Edson: "hijack the 1 press just for us"). When another app (Chrome, Spotify) starts audio it
// becomes Now Playing and would receive the single press; that once resumed a YouTube ad.
// Re-claiming only moves the AirPods routing back here; the other app keeps playing.
var musicBusy = false
Timer.scheduledTimer(withTimeInterval: 3, repeats: true) { _ in
    if rec.recording || musicBusy { return }
    player.stop(); claim()
}

// Hamsa with an eye in the palm, drawn on an 18x18 pt canvas (menu bar size).
func hamsaImage(size: CGFloat = 18) -> NSImage {
    let img = NSImage(size: NSSize(width: size, height: size), flipped: false) { r in
        let s = size / 18
        func rr(_ x: CGFloat, _ y: CGFloat, _ w: CGFloat, _ h: CGFloat, _ rad: CGFloat) -> NSBezierPath {
            NSBezierPath(roundedRect: NSRect(x: x*s, y: y*s, width: w*s, height: h*s), xRadius: rad*s, yRadius: rad*s) }
        NSColor.black.setFill()
        rr(7.6, 9.0, 2.8, 8.4, 1.4).fill()          // middle finger
        rr(5.0, 8.4, 2.7, 7.6, 1.35).fill()         // index
        rr(10.3, 8.4, 2.7, 7.6, 1.35).fill()        // ring
        rr(4.6, 1.0, 8.8, 9.6, 4.0).fill()          // palm
        NSBezierPath(ovalIn: NSRect(x: 2.0*s, y: 6.6*s, width: 4.4*s, height: 3.6*s)).fill()   // thumb
        NSBezierPath(ovalIn: NSRect(x: 11.6*s, y: 6.6*s, width: 4.4*s, height: 3.6*s)).fill()  // pinky
        NSGraphicsContext.current?.compositingOperation = .clear
        NSBezierPath(ovalIn: NSRect(x: 6.5*s, y: 3.3*s, width: 5.0*s, height: 5.0*s)).fill()   // eye white
        NSGraphicsContext.current?.compositingOperation = .sourceOver
        NSBezierPath(ovalIn: NSRect(x: 8.0*s, y: 4.8*s, width: 2.0*s, height: 2.0*s)).fill()   // pupil
        return true
    }
    img.isTemplate = true
    return img
}

// ---- Menu bar icon: what OracleEars is doing right now ----
// The hamsa (Edson's pick), tinted by state: plain = listening for a press · orange = recording ·
// blue = transcribing · purple = the Oracle is talking · yellow = Voicebox (her voice) is down
final class StatusBar: NSObject {
    let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    let stateLine = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    let heardLine = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    var recordingItems: [NSMenuItem] = []  // shown only while recording
    var voiceUp = true
    override init() {
        super.init()
        item.autosaveName = "OracleEars"  // macOS remembers where Edson ⌘-drags it
        let m = NSMenu()
        m.addItem(stateLine); m.addItem(heardLine)
        for (t, sel) in [("Stop and send", #selector(stopAndSend)), ("Cancel recording", #selector(cancelRecording))] {
            let i = NSMenuItem(title: t, action: sel, keyEquivalent: ""); i.target = self; m.addItem(i); recordingItems.append(i)
        }
        m.addItem(.separator())
        for (t, sel) in [("Open log", #selector(openLog)), ("Open inbox", #selector(openInbox)), ("Restart OracleEars", #selector(restart))] {
            let i = NSMenuItem(title: t, action: sel, keyEquivalent: ""); i.target = self; m.addItem(i)
        }
        item.menu = m
        Timer.scheduledTimer(withTimeInterval: 0.5, repeats: true) { [weak self] _ in self?.refresh() }
        Timer.scheduledTimer(withTimeInterval: 10, repeats: true) { [weak self] _ in self?.checkVoice() }
        checkVoice(); refresh()
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { log("menu bar icon: visible=\(self.item.isVisible) window=\(String(describing: self.item.button?.window?.frame))") }
    }
    func speaking() -> Bool {  // oracle_say.py holds this lock while it talks
        let fd = open(NSHomeDirectory() + "/.cache/oracle_say.lock", O_RDONLY)
        if fd < 0 { return false }
        defer { close(fd) }
        if flock(fd, LOCK_EX | LOCK_NB) == 0 { flock(fd, LOCK_UN); return false }
        return true
    }
    func checkVoice() {
        var r = URLRequest(url: URL(string: "http://127.0.0.1:17493/health")!); r.timeoutInterval = 3
        URLSession.shared.dataTask(with: r) { d, _, _ in DispatchQueue.main.async { self.voiceUp = d != nil } }.resume()
    }
    func refresh() {
        let (color, text): (NSColor?, String) =
            rec.recording ? (.systemOrange, "Recording. Press again to send.") :
            transcribing > 0 ? (.systemBlue, "Transcribing your message…") :
            speaking() ? (.systemPurple, "The Oracle is speaking.") :
            !voiceUp ? (.systemYellow, "Voicebox is down: she can hear you but can't speak.") :
            (nil, "Listening for your AirPods press.")
        if let b = item.button {
            if b.image == nil { b.image = hamsaImage() }
            (b.cell as? NSButtonCell)?.highlightsBy = []  // keep the same hamsa when clicked
            b.contentTintColor = color
            b.toolTip = text
        }
        stateLine.title = text
        for i in recordingItems { i.isHidden = !rec.recording }
        let last = (try? String(contentsOfFile: NSHomeDirectory() + "/.cache/oracle_inbox.txt", encoding: .utf8))?
            .split(separator: "\n").last.map(String.init) ?? "nothing yet"
        heardLine.title = "Last: " + String(last.prefix(70))
    }
    @objc func stopAndSend() { log("stop from menu"); rec.toggle() }
    @objc func cancelRecording() { rec.cancel() }
    @objc func openLog() { NSWorkspace.shared.open(URL(fileURLWithPath: logPath)) }
    @objc func openInbox() { NSWorkspace.shared.open(URL(fileURLWithPath: NSHomeDirectory() + "/.cache/oracle_inbox.txt")) }
    @objc func restart() { log("restart from menu"); exit(0) }  // launchd (KeepAlive) starts it again
}

NSApplication.shared.setActivationPolicy(.accessory)
let statusBar = StatusBar()
NSApplication.shared.run()
