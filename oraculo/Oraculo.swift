// Oraculo — the one who keeps the house.
// What is this thing? Oraculo is the caretaker of the studio: she holds the keys (every permission
// the OS asks for: Dropbox, the microphone, the camera), keeps every tool running, and listens for
// Edson. The menu bar is her face.
//
// One app, three parts (2026-10-22, from iPadTools + OracleEars + the menu prototype):
//   runner   supervisor.py (beside this app, in Application Support) starts every entry of
//            tools.json, pages and services, and serves the wall on :8888. She restarts it if it dies.
//   ears     AirPods press → record (the Mac's mic) → mlx-whisper → the oracle session's socket.
//            Double press plays/pauses the music, triple press skips (as OracleEars did).
//            Tuned by ears.json beside tools.json (no rebuild): what counts as a press, the quiet stops.
//            Since 2026-10-24 16:30 the AirPods are off by default (airpods=false): the button on her page
//            (bottom right, her sigil) and the menu start and stop the ears, through the runner and SIGUSR2.
//   menu     one sigil, tinted by the most urgent hue in the house; one line per tool with its hue
//            and a › of quick acts; her own line with her last advice; the strays at the bottom.
//
// The hue code (jeitinho): plain = nothing needs him · busy = hands off · ok = done, come and get it ·
// warn = wants a look, not now · bad = stop and look. A tool decides its own hue by answering
// /oraculo.json on its port; the runner carries it; the menu only reads it.
//
// She reads nothing from Dropbox herself except tools.json (through the runner). Her files
// (supervisor.py, ears_transcribe.py, the sigils) are copies in ~/Library/Application Support/Oraculo,
// put there by install.sh, so a rebuild never depends on Dropbox being readable.
import AppKit
import AVFoundation
import Foundation
import MediaPlayer

let home = NSHomeDirectory()
let support = home + "/Library/Application Support/Oraculo"
let logDir = home + "/Library/Logs/oraculo"
let logPath = logDir + "/oraculo.log"
let runnerLog = logDir + "/runner.log"
let hubPort = 8888
let toolsPath = ProcessInfo.processInfo.environment["ORACULO_TOOLS"]
    ?? "/Users/edsonpavoni/Library/CloudStorage/Dropbox/0000 AI/studio/oraculo/tools.json"
// Her last advice in plain English: the one thing Edson should be working on now. Written by the
// oracle session (speak_hook.py keeps the last 🧭 line); the menu only reads it.
let advicePath = home + "/.cache/oraculo_advice.txt"
let inboxPath = home + "/.cache/oracle_inbox.txt"       // what the ears heard, append-only (the oracle session reads it)
let earsLog = home + "/.cache/oracle_ears.log"          // ears_transcribe.py writes there
let sayLock = home + "/.cache/oracle_say.lock"          // oracle_say.py holds it while she talks
let earsPython = home + "/.local/share/oracle-ears/venv/bin/python"
let transcribe = support + "/ears_transcribe.py"
let micName = "MacBook Pro Microphone"

try? FileManager.default.createDirectory(atPath: logDir, withIntermediateDirectories: true)

func log(_ s: String) {
    let f = DateFormatter(); f.dateFormat = "yyyy-MM-dd HH:mm:ss"
    let line = "\(f.string(from: Date())) \(s)\n"
    if let h = FileHandle(forWritingAtPath: logPath) { h.seekToEndOfFile(); h.write(line.data(using: .utf8)!); h.closeFile() }
    else { FileManager.default.createFile(atPath: logPath, contents: line.data(using: .utf8)) }
}

// Dropbox evicts synced files to online-only; a launchd-started process cannot fetch them back
// unless this policy is on (supervisor.py explains). On for her and everything she starts.
let dataless = setiopolicy_np(3 /* IOPOL_TYPE_VFS_MATERIALIZE_DATALESS_FILES */, 0 /* process */, 2 /* on */)

// ---------------------------------------------------------------- the runner
final class Runner {
    var proc: Process?
    var stopping = false
    func start() {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        p.arguments = ["python3", support + "/supervisor.py", toolsPath]
        var env = ProcessInfo.processInfo.environment
        env["PATH"] = "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
        env["PYTHONUNBUFFERED"] = "1"
        env["ORACULO_TOOLS"] = toolsPath
        p.environment = env
        p.currentDirectoryURL = URL(fileURLWithPath: support)
        if !FileManager.default.fileExists(atPath: runnerLog) { FileManager.default.createFile(atPath: runnerLog, contents: nil) }
        let out = FileHandle(forWritingAtPath: runnerLog) ?? FileHandle.standardError
        out.seekToEndOfFile()
        p.standardOutput = out; p.standardError = out
        p.terminationHandler = { t in
            log("runner exited (\(t.terminationStatus))")
            if !self.stopping { DispatchQueue.main.asyncAfter(deadline: .now() + 3) { self.start() } }
        }
        do { try p.run(); proc = p; log("runner started pid \(p.processIdentifier)") }
        catch { log("could not start the runner: \(error)"); DispatchQueue.main.asyncAfter(deadline: .now() + 10) { self.start() } }
    }
    func restart() { log("runner restart asked"); proc?.terminate() }   // the termination handler starts it again
    func stop() { stopping = true; proc?.terminate(); proc?.waitUntilExit() }
}
let runner = Runner()

// ---------------------------------------------------------------- the ears
func sound(_ name: String, volume: Float = 1) {
    guard let s = NSSound(named: NSSound.Name(name)) else { return }
    s.volume = volume; s.play()
}
func run(_ path: String, _ args: [String], done: (() -> Void)? = nil) {
    let p = Process(); p.executableURL = URL(fileURLWithPath: path); p.arguments = args
    let err = Pipe(); p.standardError = err
    p.terminationHandler = { t in
        let e = String(data: err.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
        if t.terminationStatus != 0 && !path.hasSuffix("pkill") { log("\(URL(fileURLWithPath: path).lastPathComponent) failed (\(t.terminationStatus)): \(e.suffix(300))") }
        DispatchQueue.main.async { done?() }
    }
    do { try p.run() } catch { log("could not start \(path): \(error)") }
}

// The ears' settings: ears.json beside tools.json (Dropbox), re-read when it changes, so the ears can be
// tuned without a rebuild (every rebuild asks the three grants again). Missing file or key = these defaults.
// Found 2026-10-24 reading the logs: macOS sends `pause` when an AirPod leaves the ear and `play` when it
// is back (automatic ear detection), and the same two when the AirPods switch to the iPhone. The old ears
// took all three commands as a press, so taking the AirPods out at night started a 15-minute recording of
// the room (TV, her own voice through the speakers, silence Whisper turned into "Thank you for watching").
// Only the stem press arrives as `toggle`; that is the one that counts now.
struct Ears {
    var press = ["toggle"]          // remote commands that count as a press: toggle, play, pause
    var debounceMs = 700.0          // two commands closer than this are one press
    var noVoiceCancelS = 25.0       // no voice this long after the press: cancelled quietly, audio kept (0 = off)
    var silenceStopS = 45.0         // after voice, this much continuous silence stops and sends (0 = off)
    var voiceDb = -42.0             // average power above this is voice (dBFS on the Mac's mic; the log says the peak of each take)
    var heartbeatS = 30.0           // while recording, a soft tick this often, so an open mic is never a surprise (0 = off)
    var heartbeatVolume = 0.25
    var limitS = 900.0              // the safety stop
    var hush = true                 // a press while she talks cuts her off
    var claim = true                // hold Now Playing with the silent loop (off = the press cannot reach her; for the battery test, step 6)
    var airpods = false             // listen to AirPods presses at all. Off since 2026-10-24 16:30 (Edson): the button on her page starts the ears
}
let earsPath = (toolsPath as NSString).deletingLastPathComponent + "/ears.json"
var ears = Ears()
var earsStamp: Date? = nil
func loadEars() {
    guard let a = try? FileManager.default.attributesOfItem(atPath: earsPath), let m = a[.modificationDate] as? Date, m != earsStamp else { return }
    earsStamp = m
    guard let d = FileManager.default.contents(atPath: earsPath),
          let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any] else { log("ears.json unreadable; defaults kept"); return }
    var e = Ears()
    func num(_ k: String, _ d: Double) -> Double { (j[k] as? NSNumber)?.doubleValue ?? d }
    if let v = j["press"] as? [String], !v.isEmpty { e.press = v }
    e.debounceMs = num("debounce_ms", e.debounceMs); e.noVoiceCancelS = num("no_voice_cancel_s", e.noVoiceCancelS)
    e.silenceStopS = num("silence_stop_s", e.silenceStopS); e.voiceDb = num("voice_db", e.voiceDb)
    e.heartbeatS = num("heartbeat_s", e.heartbeatS); e.heartbeatVolume = num("heartbeat_volume", e.heartbeatVolume)
    e.limitS = num("limit_s", e.limitS); e.hush = (j["hush"] as? Bool) ?? e.hush
    e.claim = (j["claim"] as? Bool) ?? e.claim
    e.airpods = (j["airpods"] as? Bool) ?? e.airpods
    if !e.airpods { e.claim = false }   // no AirPods, no Now Playing loop
    let was = ears.claim
    ears = e
    if was && !e.claim { yield(); engine.stop(); log("claim off: the silent loop is stopped, presses will not arrive (battery test)") }
    if !was && e.claim { claim(); log("claim on again") }
    log("ears.json: press=\(e.press) debounce=\(Int(e.debounceMs))ms noVoiceCancel=\(Int(e.noVoiceCancelS))s silenceStop=\(Int(e.silenceStopS))s voice>\(Int(e.voiceDb))dB heartbeat=\(Int(e.heartbeatS))s limit=\(Int(e.limitS))s hush=\(e.hush) airpods=\(e.airpods) claim=\(e.claim)")
}

// Now Playing claim (silent loop): how AirPods presses reach an app.
let fmt = AVAudioFormat(standardFormatWithSampleRate: 44100, channels: 1)!
let buf = AVAudioPCMBuffer(pcmFormat: fmt, frameCapacity: 44100)!; buf.frameLength = 44100
// Inaudible noise (~ -100 dB), not digital zero: macOS may not count pure silence as playing.
for i in 0..<Int(buf.frameLength) { buf.floatChannelData![0][i] = Float.random(in: -0.00001...0.00001) }
let engine = AVAudioEngine(); let player = AVAudioPlayerNode()
engine.attach(player); engine.connect(player, to: engine.mainMixerNode, format: fmt)
func claim() {
    if !engine.isRunning { try? engine.start() }
    player.scheduleBuffer(buf, at: nil, options: .loops); player.play()
    MPNowPlayingInfoCenter.default().nowPlayingInfo = [MPMediaItemPropertyTitle: "Oraculo is listening for your tap",
                                                       MPMediaItemPropertyArtist: "Oraculo", MPNowPlayingInfoPropertyPlaybackRate: 1.0]
    // Flip paused -> playing so macOS sees a change and makes us Now Playing again.
    MPNowPlayingInfoCenter.default().playbackState = .paused
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { MPNowPlayingInfoCenter.default().playbackState = .playing }
}
func yield() {
    player.stop()
    MPNowPlayingInfoCenter.default().playbackState = .stopped
    MPNowPlayingInfoCenter.default().nowPlayingInfo = nil
}
// Music: let go of Now Playing, press the media key for the music app, take it back.
var musicBusy = false
func musicKey(_ key: String) {
    log("music \(key)")
    musicBusy = true
    yield()
    DispatchQueue.main.asyncAfter(deadline: .now() + 0.4) {
        run("/opt/homebrew/bin/hs", ["-c", "hs.eventtap.event.newSystemKeyEvent('\(key)',true):post(); hs.eventtap.event.newSystemKeyEvent('\(key)',false):post()"])
        DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { claim(); musicBusy = false }
    }
}

var transcribing = 0
let recordingFlag = home + "/.cache/oracle_ears_recording"   // exists while the mic is open; oracle_say.py waits on it
// The ears' state for the button on her page (runner: GET /ears): one small JSON, last event wins.
// recording · transcribing · cancelled are written here; delivered · dropped by ears_transcribe.py.
let statePath = home + "/.cache/oracle_ears_state.json"
func setState(_ state: String, _ note: String = "") {
    let d: [String: Any] = ["state": state, "since": Date().timeIntervalSince1970, "note": note]
    if let j = try? JSONSerialization.data(withJSONObject: d) { try? j.write(to: URL(fileURLWithPath: statePath), options: .atomic) }
}
// The page (through the runner) asks with a word in this file and SIGUSR2: start · stop · toggle · cancel.
let cmdPath = home + "/.cache/oracle_ears_cmd"
final class Recorder: NSObject, AVCaptureFileOutputRecordingDelegate {
    let session = AVCaptureSession(); let out = AVCaptureAudioFileOutput()
    var recording = false
    var hitLimit = false
    var cancelled = false  // "Cancel, don't send" in the menu (or no voice): stop without sending
    var cancelPrefix = "cancelled_"
    var take = 0           // which recording the safety timer belongs to
    var ready = false
    var started = Date(); var lastVoice: Date? = nil; var peak: Float = -160
    var meter: Timer? = nil; var beat: Timer? = nil
    override init() { super.init() }
    func setup() {
        let devs = AVCaptureDevice.DiscoverySession(deviceTypes: [.microphone], mediaType: .audio, position: .unspecified).devices
        guard let mic = devs.first(where: { $0.localizedName == micName }) ?? AVCaptureDevice.default(for: .audio),
              let input = try? AVCaptureDeviceInput(device: mic) else { log("no microphone"); return }
        log("mic: \(mic.localizedName)")
        session.addInput(input); session.addOutput(out)  // mic stays off until a press
        ready = true
    }
    func toggle() { recording ? stop() : start() }
    func start() {
        guard ready else { log("press, but no microphone yet"); sound("Basso"); return }
        if !session.isRunning { session.startRunning() }  // mic on only while recording
        let url = URL(fileURLWithPath: NSTemporaryDirectory() + "oraculo_ears_\(Int(Date().timeIntervalSince1970)).m4a")
        out.startRecording(to: url, outputFileType: .m4a, recordingDelegate: self)
        recording = true; started = Date(); lastVoice = nil; peak = -160
        FileManager.default.createFile(atPath: recordingFlag, contents: nil)
        setState("recording")
        if ears.hush { run("/usr/bin/pkill", ["-x", "afplay"]) }   // he pressed to talk: she stops mid-sentence
        sound("Tink"); log("recording")
        take += 1; let mine = take
        DispatchQueue.main.asyncAfter(deadline: .now() + ears.limitS) { [weak self] in if self?.recording == true && self?.take == mine { self?.stop(limit: true) } }
        meter = Timer.scheduledTimer(withTimeInterval: 0.25, repeats: true) { [weak self] _ in self?.tick() }
        if ears.heartbeatS > 0 {
            beat = Timer.scheduledTimer(withTimeInterval: ears.heartbeatS, repeats: true) { _ in sound("Purr", volume: Float(ears.heartbeatVolume)) }
        }
    }
    // Four times a second while recording: the mic's level decides "no voice" and "done talking".
    func tick() {
        guard recording else { return }
        let lvl = out.connections.first?.audioChannels.map { $0.averagePowerLevel }.max() ?? -160
        if lvl > peak { peak = lvl }
        let now = Date()
        if Double(lvl) > ears.voiceDb { if lastVoice == nil { log("voice at \(Int(now.timeIntervalSince(started))) s (\(Int(lvl)) dB)") }; lastVoice = now }
        if lastVoice == nil, ears.noVoiceCancelS > 0, now.timeIntervalSince(started) > ears.noVoiceCancelS {
            log("no voice for \(Int(ears.noVoiceCancelS)) s (peak \(Int(peak)) dB): cancelled, audio kept")
            cancel(prefix: "novoice_")
        } else if let v = lastVoice, ears.silenceStopS > 0, now.timeIntervalSince(v) > ears.silenceStopS {
            log("quiet for \(Int(ears.silenceStopS)) s after the last voice: stopping and sending")
            stop()
        }
    }
    func stopTimers() {
        meter?.invalidate(); beat?.invalidate(); meter = nil; beat = nil
        try? FileManager.default.removeItem(atPath: recordingFlag)
    }
    func stop(limit: Bool = false) {
        guard recording else { return }
        hitLimit = limit; recording = false; stopTimers()
        out.stopRecording(); sound("Pop"); setState("transcribing")
        log("stopped\(limit ? " at the limit" : "") after \(Int(Date().timeIntervalSince(started))) s, peak \(Int(peak)) dB, voice \(lastVoice == nil ? "none" : "heard")")
    }
    func cancel(prefix: String = "cancelled_") {
        guard recording else { return }
        cancelled = true; cancelPrefix = prefix; recording = false; stopTimers()
        out.stopRecording(); sound("Funk"); log("cancelled (\(prefix.dropLast()))")
        setState("cancelled", prefix == "novoice_" ? "no voice heard" : "cancelled")
    }
    func fileOutput(_ o: AVCaptureFileOutput, didFinishRecordingTo url: URL, from c: [AVCaptureConnection], error: Error?) {
        session.stopRunning()  // mic off again: the orange dot disappears
        log("recorded \(url.lastPathComponent) err=\(String(describing: error))")
        if cancelled {  // never transcribed; audio kept with the rejected ones
            cancelled = false; hitLimit = false
            let dir = home + "/.cache/oracle_ears_rejected"
            try? FileManager.default.createDirectory(atPath: dir, withIntermediateDirectories: true)
            try? FileManager.default.moveItem(atPath: url.path, toPath: dir + "/" + cancelPrefix + url.lastPathComponent)
            return
        }
        // A recording stopped by the limit always reaches her (Edson, 2026-10-19).
        transcribing += 1
        run(earsPython, ["-I", transcribe, url.path] + (hitLimit ? ["--limit"] : [])) {
            transcribing -= 1
            // the transcriber writes delivered/dropped itself; if it died without a word, say so
            if let d = FileManager.default.contents(atPath: statePath), let j = try? JSONSerialization.jsonObject(with: d) as? [String: Any],
               j["state"] as? String == "transcribing" { setState("dropped", "the transcriber failed") }
        }
        hitLimit = false
    }
}
let rec = Recorder()

// Every remote command is logged by name; only those in ears.press count, and two within the debounce are one.
var lastPress = Date.distantPast
func command(_ name: String) {
    let now = Date(); let gap = now.timeIntervalSince(lastPress)
    guard ears.press.contains(name) else { log("\(name) command ignored (not a press: ear detection, a switch to the iPhone, another app)"); return }
    guard gap > ears.debounceMs / 1000 else { log("\(name) command \(Int(gap * 1000)) ms after the last press: the same press, ignored"); return }
    lastPress = now
    log("press (\(name))")
    rec.toggle()
}

let batteryLog = logDir + "/battery.log"
func batteryLine() {
    DispatchQueue.global(qos: .utility).async {
        let p = Process(); p.executableURL = URL(fileURLWithPath: "/usr/sbin/system_profiler"); p.arguments = ["SPBluetoothDataType", "-detailLevel", "basic"]
        let out = Pipe(); p.standardOutput = out; p.standardError = FileHandle.nullDevice
        guard (try? p.run()) != nil else { return }
        let text = String(data: out.fileHandleForReading.readDataToEndOfFile(), encoding: .utf8) ?? ""
        p.waitUntilExit()
        guard let r = text.range(of: "AirPods") else { return }
        let block = text[r.lowerBound...].prefix(1200)
        func pct(_ k: String) -> String {
            guard let a = block.range(of: k + " Battery Level: ") else { return "-" }
            return String(block[a.upperBound...].prefix(while: { $0 != "\n" }))
        }
        let f = DateFormatter(); f.dateFormat = "yyyy-MM-dd HH:mm"
        let connected = block.contains("Connected: Yes")
        let line = "\(f.string(from: Date())) loop=\(ears.claim ? "on" : "off") connected=\(connected ? "yes" : "no") left=\(pct("Left")) right=\(pct("Right")) case=\(pct("Case"))\n"
        if let h = FileHandle(forWritingAtPath: batteryLog) { h.seekToEndOfFile(); h.write(line.data(using: .utf8)!); h.closeFile() }
        else { FileManager.default.createFile(atPath: batteryLog, contents: line.data(using: .utf8)) }
    }
}

func earsCommand() {
    let word = ((try? String(contentsOfFile: cmdPath, encoding: .utf8)) ?? "toggle").trimmingCharacters(in: .whitespacesAndNewlines)
    try? FileManager.default.removeItem(atPath: cmdPath)
    log("page: \(word)")
    switch word {
    case "start": if !rec.recording { rec.start() }
    case "stop": if rec.recording { rec.stop() }
    case "cancel": rec.cancel()
    default: rec.toggle()
    }
}

func startEars() {
    loadEars()
    rec.setup()
    setState("idle")
    RunLoop.main.add(Timer(timeInterval: 5, repeats: true) { _ in loadEars() }, forMode: .common)
    // Step 6 of PLAN-VOICE: is the silent loop what drains the AirPods? One line every 10 min in battery.log:
    // time, loop on/off, left/right/case %, so two hours on and two hours off can be compared.
    batteryLine(); RunLoop.main.add(Timer(timeInterval: 600, repeats: true) { _ in batteryLine() }, forMode: .common)
    guard ears.airpods else { log("ears open; AirPods presses off (ears.json airpods=false): the button on her page and the menu start them"); return }
    let cc = MPRemoteCommandCenter.shared()
    // All three stay enabled so macOS believes its pause/play were handled; the handler decides what is a press.
    cc.togglePlayPauseCommand.isEnabled = true
    cc.togglePlayPauseCommand.addTarget { _ in DispatchQueue.main.async { command("toggle") }; return .success }
    cc.playCommand.isEnabled = true
    cc.playCommand.addTarget { _ in DispatchQueue.main.async { command("play") }; return .success }
    cc.pauseCommand.isEnabled = true
    cc.pauseCommand.addTarget { _ in DispatchQueue.main.async { command("pause") }; return .success }
    cc.nextTrackCommand.isEnabled = true
    cc.nextTrackCommand.addTarget { _ in DispatchQueue.main.async { musicKey("PLAY") }; return .success }
    cc.previousTrackCommand.isEnabled = true
    cc.previousTrackCommand.addTarget { _ in DispatchQueue.main.async { musicKey("NEXT") }; return .success }
    claim()
    // Take "Now Playing" back every 3 s (Edson: "hijack the 1 press just for us"). When another app
    // starts audio it becomes Now Playing and would receive the single press; that once resumed a
    // YouTube ad. Re-claiming only moves the AirPods routing back here; the other app keeps playing.
    RunLoop.main.add(Timer(timeInterval: 3, repeats: true) { _ in
        if rec.recording || musicBusy || !ears.claim { return }
        player.stop(); claim()
    }, forMode: .common)
    log("ears open, AirPods presses on")
}

// ---------------------------------------------------------------- the menu
// A sigil from the Alchemy set (black on transparent) as a template image: the system draws it in
// the menu's ink, and the status bar tints it by state. With a hue, the glyph itself is drawn in
// that colour (the status is the sigil, not a dot beside it).
// The glyph is always drawn in its colour here (plain = the label colour of wherever it is drawn: white on
// the dark bar, ink in a light menu), never left to the template machinery: as a template the status
// bar drew it black on black (Edson, 2026-10-22 19:59: "impossible to see it before clicking").
func sigil(_ file: String, _ size: CGFloat, hue: Hue = .plain) -> NSImage? {
    guard let src = NSImage(contentsOfFile: support + "/icons/" + file) else { return nil }
    let img = NSImage(size: NSSize(width: size, height: size), flipped: false) { r in
        src.draw(in: r, from: .zero, operation: .sourceOver, fraction: 1)
        hue.color.setFill(); r.fill(using: .sourceIn)
        return true }
    img.isTemplate = false
    return img
}

// The hue code, one meaning each (vow 3). Ordered by urgency; the icon takes the highest.
// ok above busy on purpose: a finished thing waiting beats a thing still running.
enum Hue: Int, Comparable {
    case plain = 0, busy, ok, warn, bad
    static func < (a: Hue, b: Hue) -> Bool { a.rawValue < b.rawValue }
    static func named(_ s: String?) -> Hue? {
        switch s { case "plain": return .plain; case "busy": return .busy; case "ok": return .ok
        case "warn": return .warn; case "bad": return .bad; default: return nil }
    }
    var color: NSColor {
        switch self { case .plain: return .labelColor; case .ok: return .systemGreen
        case .busy: return .systemBlue; case .warn: return .systemYellow; case .bad: return .systemRed }
    }
    var tint: NSColor? { self == .plain ? nil : color }
}

struct Act { let title: String; let run: () -> Void }
struct Own { let hue: Hue; let why: String; let acts: [Act] }        // a tool's own /oraculo.json
struct Tool {
    let id, name, kind, of, path, icon, state, logPath: String; let port: Int; let up: Bool; let own: Own?
}
struct Stray { let port, pid: Int; let dir, cmd: String }

// One line of the menu: the name in sans ink, the value in mono ash at a right tab.
func line(_ name: String, _ meta: String, dim: Bool = false, color: NSColor? = nil) -> NSAttributedString {
    let p = NSMutableParagraphStyle()
    p.tabStops = [NSTextTab(textAlignment: .right, location: 172)]
    let s = NSMutableAttributedString(string: name, attributes: [
        .font: NSFont.menuFont(ofSize: 13), .foregroundColor: color ?? (dim ? NSColor.tertiaryLabelColor : NSColor.labelColor), .paragraphStyle: p])
    if !meta.isEmpty {
        s.append(NSAttributedString(string: "\t" + meta, attributes: [
            .font: NSFont.monospacedSystemFont(ofSize: 11, weight: .regular),
            .foregroundColor: NSColor.tertiaryLabelColor, .paragraphStyle: p]))
    }
    return s
}

func fetch(_ url: String, timeout: Double = 2, _ done: @escaping ([String: Any]?) -> Void) {
    var r = URLRequest(url: URL(string: url)!); r.timeoutInterval = timeout
    URLSession.shared.dataTask(with: r) { d, _, _ in
        let j = d.flatMap { try? JSONSerialization.jsonObject(with: $0) } as? [String: Any]
        DispatchQueue.main.async { done(j) }
    }.resume()
}

// Wrap at word boundaries to `width` characters, at most `lines` lines, an ellipsis if cut.
func wrap(_ text: String, width: Int, lines: Int) -> String {
    var out: [String] = [], cur = ""
    for w in text.replacingOccurrences(of: "\n", with: " ").split(separator: " ") {
        if cur.isEmpty { cur = String(w) }
        else if cur.count + 1 + w.count <= width { cur += " " + w }
        else { out.append(cur); cur = String(w); if out.count == lines { break } }
    }
    if out.count < lines && !cur.isEmpty { out.append(cur) }
    if out.count > lines || (out.count == lines && !cur.isEmpty && out.last != cur) {
        out = Array(out.prefix(lines)); out[lines - 1] = String(out[lines - 1].prefix(width - 1)) + "…" }
    return out.joined(separator: "\n")
}

func open(_ url: String) { if let u = URL(string: url) { NSWorkspace.shared.open(u) } }
func openFile(_ p: String) { NSWorkspace.shared.open(URL(fileURLWithPath: p)) }
func post(_ url: String) {
    guard let u = URL(string: url) else { return }
    var r = URLRequest(url: u); r.httpMethod = "POST"; URLSession.shared.dataTask(with: r) { _, _, _ in }.resume()
}

// A menu item that runs a closure.
final class ActItem: NSMenuItem {
    var run: (() -> Void)?
    convenience init(_ a: Act) { self.init(title: a.title, action: #selector(fire), keyEquivalent: ""); target = self; run = a.run }
    @objc func fire() { run?() }
}

final class Oraculo: NSObject {
    let item = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
    let menu = NSMenu()
    let selfLine = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    let adviceLine = NSMenuItem(title: "", action: nil, keyEquivalent: "")
    let straySep = NSMenuItem.separator()
    var toolItems: [String: NSMenuItem] = [:]
    var strayItems: [Int: NSMenuItem] = [:]
    var tools: [Tool] = []
    var strays: [Stray] = []
    var wallUp = false
    var iconHue: Hue? = nil
    var lastFrame = ""

    override init() {
        super.init()
        item.autosaveName = "Oraculo"
        if let b = item.button { (b.cell as? NSButtonCell)?.highlightsBy = [] }   // the image is set in refresh(), in the house's hue
        selfLine.image = sigil("user-experience.png", 16); selfLine.submenu = NSMenu()
        menu.addItem(selfLine); menu.addItem(adviceLine)
        menu.addItem(.separator())
        // the tools fill in here (the menu is the wall now, Edson 17:38); the strays after a second separator
        item.menu = menu
        poll(); refresh()
        // .common mode: the timers keep firing while the menu is open, so an open menu stays live
        RunLoop.main.add(Timer(timeInterval: 3, repeats: true) { [weak self] _ in self?.poll() }, forMode: .common)
        RunLoop.main.add(Timer(timeInterval: 1, repeats: true) { [weak self] _ in self?.refresh() }, forMode: .common)
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { log("menu up; image=\(self.item.button?.image != nil) window=\(String(describing: self.item.button?.window?.frame))") }
    }

    func parseActs(_ raw: Any?) -> [Act] {
        ((raw as? [[String: Any]]) ?? []).compactMap { a in
            guard let t = a["title"] as? String else { return nil }
            if let u = a["url"] as? String { return Act(title: t, run: { open(u) }) }
            if let u = a["post"] as? String { return Act(title: t, run: { post(u); log("act \(t) → POST \(u)") }) }
            return nil
        }
    }

    func poll() {
        fetch("http://127.0.0.1:\(hubPort)/status") { j in
            self.wallUp = j != nil
            let raw = (j?["tools"] as? [[String: Any]]) ?? []
            self.tools = raw.compactMap { t in
                guard let id = t["id"] as? String, let port = t["port"] as? Int else { return nil }
                var own: Own? = nil
                if let o = t["oraculo"] as? [String: Any], let h = Hue.named(o["hue"] as? String) {
                    own = Own(hue: h, why: o["why"] as? String ?? "", acts: self.parseActs(o["acts"])) }
                return Tool(id: id, name: t["name"] as? String ?? id, kind: t["kind"] as? String ?? "page",
                            of: t["of"] as? String ?? "", path: t["path"] as? String ?? "/",
                            icon: (t["icon"] as? String ?? "").replacingOccurrences(of: "icons/", with: ""),
                            state: t["state"] as? String ?? "down", logPath: t["log"] as? String ?? "",
                            port: port, up: t["up"] as? Bool ?? false, own: own)
            }
            self.strays = ((j?["strays"] as? [[String: Any]]) ?? []).compactMap { s in
                guard let port = s["port"] as? Int, let pid = s["pid"] as? Int else { return nil }
                return Stray(port: port, pid: pid, dir: s["dir"] as? String ?? "?", cmd: s["cmd"] as? String ?? "") }
            self.rebuild()
        }
    }

    func services(of t: Tool) -> [Tool] { tools.filter { $0.kind == "service" && $0.of == t.id } }

    // A tool's hue and its word: how it runs, then its own /oraculo.json, then the services it owns.
    func hue(_ t: Tool) -> (Hue, String) {
        var h: Hue, why: String
        switch t.state {
        case "external": (h, why) = (.plain, "hand \(t.port)")
        case "starting": (h, why) = (.warn, "starting")
        case "up": (h, why) = (.plain, "\(t.port)")
        default: (h, why) = (.bad, t.state)
        }
        if let o = t.own, o.hue > h { (h, why) = (o.hue, o.why.isEmpty ? why : o.why) }
        for s in services(of: t) {
            let (sh, sw): (Hue, String) = s.up ? (s.own?.hue ?? .plain, s.own?.why ?? "") : (.warn, "\(s.name.lowercased()) down")
            if sh > h { (h, why) = (sh, sw) }
        }
        return (h, why)
    }

    // The quick acts under a tool's ›: open first, then the tool's own, then its services', then restart and log.
    func acts(_ t: Tool) -> [Act] {
        var a = [Act(title: "Open \(t.name)", run: { open("http://localhost:\(t.port)\(t.path)") })]
        a += t.own?.acts ?? []
        for s in services(of: t) { a += s.own?.acts ?? [] }
        a.append(Act(title: "Restart", run: { post("http://127.0.0.1:\(hubPort)/restart?id=\(t.id)"); log("restart \(t.id)") }))
        for s in services(of: t) { a.append(Act(title: "Restart \(s.name.lowercased())", run: { post("http://127.0.0.1:\(hubPort)/restart?id=\(s.id)"); log("restart \(s.id)") })) }
        a.append(Act(title: "Open log", run: { openFile(t.logPath) }))
        for s in services(of: t) { a.append(Act(title: "Open \(s.name.lowercased())'s log", run: { openFile(s.logPath) })) }
        return a
    }

    func fill(_ sub: NSMenu, _ acts: [Act]) {
        if sub.items.map({ $0.title }) == acts.map({ $0.title }) { return }   // unchanged: don't disturb an open submenu
        sub.removeAllItems(); for a in acts { sub.addItem(ActItem(a)) }
    }

    // One item per page tool, in the wall's order, kept across polls so the open menu never flickers;
    // then the strays. Services have no line: they fold into the tool they are for.
    func rebuild() {
        let anchor = menu.index(of: selfLine) + 3   // after the separator under the two lines
        var seen = Set<String>()
        let pages = tools.filter { $0.kind != "service" }
        for (n, t) in pages.enumerated() {
            seen.insert(t.id)
            let it = toolItems[t.id] ?? {
                let i = NSMenuItem(title: t.name, action: nil, keyEquivalent: "")
                i.image = sigil(t.icon, 16); i.submenu = NSMenu(); toolItems[t.id] = i; return i }()
            let (h, meta) = hue(t)
            it.attributedTitle = line(t.name, meta, dim: !t.up)
            it.image = sigil(t.icon, 16, hue: h)
            it.toolTip = t.up ? nil : "\(t.name) is down; the runner retries."
            fill(it.submenu!, acts(t))
            if it.menu == nil { menu.insertItem(it, at: anchor + n) }
        }
        for (id, it) in toolItems where !seen.contains(id) { menu.removeItem(it); toolItems[id] = nil }
        // the strays: a server a session left running. Plain, like any server that is up (Edson, 2026-10-22 23:36): nothing to do.
        if strays.isEmpty { if straySep.menu != nil { menu.removeItem(straySep) } }
        else if straySep.menu == nil { menu.addItem(straySep) }
        var seenPorts = Set<Int>()
        for s in strays {
            seenPorts.insert(s.port)
            let it = strayItems[s.port] ?? {
                let i = NSMenuItem(title: "", action: nil, keyEquivalent: ""); i.submenu = NSMenu(); strayItems[s.port] = i; return i }()
            it.attributedTitle = line(s.dir, "stray \(s.port)", color: Hue.plain.color)
            it.toolTip = "\(s.cmd), pid \(s.pid): a server a session started by hand. Open it, or stop it."
            fill(it.submenu!, [Act(title: "Open", run: { open("http://localhost:\(s.port)/") }),
                               Act(title: "Stop it", run: { post("http://127.0.0.1:\(hubPort)/stop?port=\(s.port)"); log("stop stray \(s.port)") })])
            if it.menu == nil { menu.addItem(it) }
        }
        for (port, it) in strayItems where !seenPorts.contains(port) { menu.removeItem(it); strayItems[port] = nil }
    }

    func speaking() -> Bool {  // oracle_say.py holds this lock while it talks
        let fd = Darwin.open(sayLock, O_RDONLY)
        if fd < 0 { return false }
        defer { close(fd) }
        if flock(fd, LOCK_EX | LOCK_NB) == 0 { flock(fd, LOCK_UN); return false }
        return true
    }

    func refresh() {
        // Her own line: the runner, the ears and the voice.
        let voiceDown = tools.contains { $0.kind == "service" && $0.of == "oraculo" && !$0.up }
        let (mine, text): (Hue, String) =
            !wallUp ? (.bad, "The runner is not answering.") :
            rec.recording ? (.busy, "Recording, \(Int(-rec.started.timeIntervalSinceNow)) s. Press again to send.") :
            transcribing > 0 ? (.busy, "Transcribing…") :
            speaking() ? (.ok, "Speaking.") :
            voiceDown ? (.warn, "Voicebox is down: she hears but cannot speak.") :
            !rec.ready ? (.warn, "No microphone: the ears are shut.") :
            (.plain, ears.airpods ? "Listening for your press." : "Press the button on her page to talk.")
        selfLine.attributedTitle = line("Oraculo", "")
        selfLine.image = sigil("user-experience.png", 16, hue: mine)
        var a: [Act] = []
        if rec.recording { a += [Act(title: "Stop and send", run: { log("stop and send from menu"); rec.stop() }),
                                 Act(title: "Cancel, don't send", run: { log("cancel from menu"); rec.cancel() })] }
        else if rec.ready { a += [Act(title: "Record", run: { log("record from menu"); rec.start() })] }
        a += [Act(title: "Open Next", run: { open("http://localhost:\(hubPort)/") }),   // the slip, her page (2026-10-24)
              Act(title: "Open the wall", run: { open("http://localhost:\(hubPort)/wall.html") }),
              Act(title: "Open inbox", run: { openFile(inboxPath) }),
              Act(title: "Open log", run: { openFile(logPath) }),
              Act(title: "Open the runner's log", run: { openFile(runnerLog) }),
              Act(title: "Open the ears' log", run: { openFile(earsLog) }),
              Act(title: "Restart the runner", run: { runner.restart() }),
              Act(title: "Restart Oraculo", run: { log("restart from menu"); runner.stop(); exit(0) }),   // launchd (KeepAlive) starts her again
              Act(title: "Quit Oraculo", run: { log("quit from menu"); runner.stop(); exit(0) })]
        fill(selfLine.submenu!, a)
        let advice = (try? String(contentsOfFile: advicePath, encoding: .utf8))?
            .trimmingCharacters(in: .whitespacesAndNewlines) ?? ""
        adviceLine.attributedTitle = {   // up to three lines, ash, no tab stops
            let p = NSMutableParagraphStyle(); p.tabStops = []; p.lineSpacing = 1
            return NSAttributedString(string: wrap(advice.isEmpty ? "No advice yet." : advice, width: 46, lines: 3), attributes: [
                .font: NSFont.menuFont(ofSize: 13), .foregroundColor: NSColor.secondaryLabelColor, .paragraphStyle: p]) }()
        selfLine.toolTip = text

        // The icon takes the most urgent hue in the house.
        let worst = ([mine] + tools.filter { $0.kind != "service" }.map { hue($0).0 }).max() ?? .plain   // strays are plain: they never colour the icon
        if worst != iconHue { iconHue = worst; item.button?.image = sigil("user-experience.png", 18, hue: worst) }
        let f = String(describing: item.button?.window?.frame)
        if f != lastFrame { lastFrame = f; log("icon frame \(f), hue \(worst)") }   // y < 0 = macOS hid the icon (README › Known)
        let down = tools.filter { !$0.up }.map { $0.name }
        item.button?.toolTip = !wallUp ? "The runner is not answering." :
            !down.isEmpty ? down.joined(separator: ", ") + " down" :
            !strays.isEmpty ? "\(strays.count) stray server\(strays.count == 1 ? "" : "s")" : text
    }
}

// ---------------------------------------------------------------- start
NSApplication.shared.setActivationPolicy(.accessory)
log("Oraculo starting; dataless policy \(dataless == 0 ? "on" : "failed"); tools.json = \(toolsPath)")
let oraculo = Oraculo()

// The keys, asked once each: the microphone for the ears, the camera for the eye (cam.py runs under
// the runner, so the grant given to Oraculo.app covers it). Dropbox asks by itself on the first read.
AVCaptureDevice.requestAccess(for: .audio) { ok in
    log("mic permission: \(ok)")
    DispatchQueue.main.async { startEars() }
}
AVCaptureDevice.requestAccess(for: .video) { ok in
    log("camera permission: \(ok)")
    DispatchQueue.main.async { runner.start() }
}

// launchctl bootout / kickstart send SIGTERM: take the runner down with her, so no orphan keeps a port.
signal(SIGTERM, SIG_IGN)
let term = DispatchSource.makeSignalSource(signal: SIGTERM, queue: .main)
term.setEventHandler { log("SIGTERM"); runner.stop(); exit(0) }
term.resume()
// SIGUSR2 = a word from the page (through the runner): start · stop · toggle · cancel
signal(SIGUSR2, SIG_IGN)
let usr2 = DispatchSource.makeSignalSource(signal: SIGUSR2, queue: .main)
usr2.setEventHandler { earsCommand() }
usr2.resume()
// App Nap would slow her timers to minutes while nothing is on screen (seen 2026-10-24 06:06): never nap.
let awake = ProcessInfo.processInfo.beginActivity(options: .userInitiatedAllowingIdleSystemSleep, reason: "the ears keep time")
// kill -USR1 <pid> pops the menu (to look at her without a mouse; used while building the UI)
signal(SIGUSR1, SIG_IGN)
let usr1 = DispatchSource.makeSignalSource(signal: SIGUSR1, queue: .main)
usr1.setEventHandler { oraculo.item.button?.performClick(nil) }  // stays open until a click elsewhere
usr1.resume()
NSApplication.shared.run()
