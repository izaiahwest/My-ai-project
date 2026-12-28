import AVFoundation
import CryptoKit
import FamilyControls
import Foundation
import PostPassCore
import UserNotifications

/// Fingerprints of videos already used. No video is kept.
enum PrintBook {
    private static var file: URL {
        let dir = URL.applicationSupportDirectory
        try? FileManager.default.createDirectory(at: dir, withIntermediateDirectories: true)
        return dir.appendingPathComponent("prints.plist")
    }
    static func load() -> [VideoPrint] {
        (try? Data(contentsOf: file)).flatMap { try? PropertyListDecoder().decode([VideoPrint].self, from: $0) } ?? []
    }
    static func save(_ prints: [VideoPrint]) {
        let encoder = PropertyListEncoder()
        encoder.outputFormat = .binary
        try? encoder.encode(Array(prints.suffix(500))).write(to: file, options: .atomic)
    }
}

@MainActor
final class Model: ObservableObject {
    @Published private(set) var engine = Shared.engine
    @Published private(set) var authorized = AuthorizationCenter.shared.authorizationStatus == .approved
    @Published private(set) var hasApps = Model.count(Shared.selection) > 0
    @Published var message: String?
    /// The video that opened this pass, kept only until TikTok locks again.
    @Published private(set) var toPost: URL?

    /// Screenshots only: opens the main screens without locking anything.
    #if DEBUG
    static let demo = ProcessInfo.processInfo.arguments.contains("-demo")
    #else
    static let demo = false
    #endif

    var ready: Bool { Model.demo || (authorized && hasApps && engine.sealedUntil != nil) }

    static func count(_ s: FamilyActivitySelection) -> Int {
        s.applicationTokens.count + s.categoryTokens.count + s.webDomainTokens.count
    }

    func refresh() {
        engine = Shared.engine // the Shortcuts action may have changed it
        if Model.demo {
            if ProcessInfo.processInfo.environment["OPEN"] != nil { try? engine.startPass(videoID: "demo", now: .now.addingTimeInterval(-70)) }
            return
        }
        authorized = AuthorizationCenter.shared.authorizationStatus == .approved
        attempt { try $0.tick(now: .now) }
        if ready, !engine.isOpen(now: .now) { Lock.close(); if !engine.canGoBack(now: .now) { dropVideo() } }
    }

    func authorize() async {
        do {
            try await AuthorizationCenter.shared.requestAuthorization(for: .individual)
            _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
        } catch { message = "Post Pass needs Screen Time access to lock TikTok." }
        refresh()
    }

    /// Adding apps is always fine. Removing any is refused while sealed.
    func choose(_ new: FamilyActivitySelection, pin: String? = nil) {
        let old = Shared.selection
        let removes = !old.applicationTokens.isSubset(of: new.applicationTokens)
            || !old.categoryTokens.isSubset(of: new.categoryTokens)
            || !old.webDomainTokens.isSubset(of: new.webDomainTokens)
        if removes && engine.sealedUntil != nil {
            let hash = (pin ?? "").isEmpty ? nil : Shared.hash(pin!)
            guard attempt({ try $0.allowRemovingApps(hash: hash, now: .now) }) else { return }
        }
        Shared.selection = new
        hasApps = Model.count(new) > 0
        refresh()
    }

    func seal(days: Int, pin: String = "") {
        Shared.markSetUp()
        attempt { try $0.seal(days: days, keyHash: pin.isEmpty ? nil : Shared.hash(pin), now: .now) }
        refresh()
    }
    func change(to rules: Rules) { attempt { try $0.change(to: rules, now: .now) } }
    func unlock(pin: String) { open { try $0.unlockWithKey(hash: Shared.hash(pin), now: .now) } }
    func useEmergency() { open { try $0.useEmergency(now: .now) } }
    func goBack() { open { try $0.goBack(now: .now) } }
    func finishPass() { attempt { $0.endVisit(now: .now) }; Lock.close(); dropVideo() }

    private func dropVideo() {
        if let toPost { try? FileManager.default.removeItem(at: toPost) }
        toPost = nil
    }


    func startPass(video url: URL) async {
        dropVideo()
        defer { if toPost != url { try? FileManager.default.removeItem(at: url) } }
        do {
            let used = PrintBook.load()
            let setUpAt = Shared.setUpAt
            let (id, facts, problem) = try await Task.detached {
                let facts = try await VideoReader.read(url)
                let problem = VideoCheck.problem(facts, used: used, setUpAt: setUpAt, now: .now)
                return (try Model.fingerprint(url), facts, problem)
            }.value
            if let problem { message = Model.explain(problem); return }
            open { try $0.startPass(videoID: id, now: .now) }
            if engine.isOpen(now: .now) { PrintBook.save(used + [facts.print]); toPost = url }
        } catch {
            message = error is VideoProblem ? Model.explain(error) : "Couldn't read that video. Try again."
        }
    }

    nonisolated static func fingerprint(_ url: URL) throws -> String {
        let file = try FileHandle(forReadingFrom: url)
        defer { try? file.close() }
        var sha = SHA256()
        while let chunk = try file.read(upToCount: 1 << 20), !chunk.isEmpty { sha.update(data: chunk) }
        return sha.finalize().map { String(format: "%02x", $0) }.joined()
    }

    /// Saves the new state first, because the extension reads it. Undoes it if iOS can't book the re-lock.
    private func open(_ step: (inout Engine) throws -> Void) {
        let before = engine
        guard attempt(step), let end = engine.openUntil else { return }
        do {
            try Lock.open(until: end)
            remind(at: end.addingTimeInterval(-60))
        } catch {
            engine = before
            Shared.engine = before
            Lock.close()
            message = "iPhone couldn't set the timer, so TikTok stays locked. Try again."
        }
    }

    private func remind(at date: Date) {
        let left = date.timeIntervalSinceNow
        guard left > 0 else { return }
        let note = UNMutableNotificationContent()
        note.title = "1 minute left"
        note.body = "Finish your post. TikTok is about to lock."
        note.sound = .default
        let trigger = UNTimeIntervalNotificationTrigger(timeInterval: left, repeats: false)
        UNUserNotificationCenter.current().add(.init(identifier: "ending", content: note, trigger: trigger))
    }

    @discardableResult
    private func attempt(_ step: (inout Engine) throws -> Void) -> Bool {
        var next = engine
        do {
            try step(&next)
            engine = next
            Shared.engine = next
            return true
        } catch {
            // Wrong key guesses must still be counted.
            engine = next
            Shared.engine = next
            message = Model.explain(error)
            return false
        }
    }

    private static func explain(_ error: Error) -> String {
        func time(_ d: Date) -> String { d.formatted(date: .abbreviated, time: .shortened) }
        if let problem = error as? VideoProblem {
            switch problem {
            case .tooShort: return "That clip is too short. Pick your finished video."
            case .notVertical: return "That one isn't vertical. Pick your finished video."
            case .tooOld: return "That's an old video. Passes are for new ones."
            case .savedFromTikTok: return "That one came from TikTok. Make a new one."
            case .notAVideo: return "Nothing happens in that video. Pick your finished one."
            case .alreadyUsed: return "You already used that video. Trimming it doesn't count."
            }
        }
        switch error as? PassError {
        case .alreadyOpen: return "TikTok is already open."
        case .videoAlreadyUsed: return "You already used that video. Pick a new one."
        case .dailyLimitReached: return "That's your TikTok time for today. Back tomorrow."
        case .clockMovedBack: return "The phone's clock went backwards. Set it back to automatic."
        case .tooLateToGoBack: return "That pass is over. Pick a new video."
        case .noKey: return "No key is set."
        case .wrongKey: return "Wrong key."
        case .tooManyTries(let d): return "Too many tries. Try again \(time(d))."
        case .sealed(let d): return "Sealed until \(time(d)). No changes before then."
        case .noEmergencies(let d): return "No emergency unlocks left. The next one comes back \(time(d))."
        case nil: return "Something went wrong."
        }
    }
}
