import AVFoundation
import CryptoKit
import FamilyControls
import Foundation
import PostPassCore
import UserNotifications

@MainActor
final class Model: ObservableObject {
    @Published private(set) var engine = Shared.engine
    @Published private(set) var authorized = AuthorizationCenter.shared.authorizationStatus == .approved
    @Published private(set) var hasApps = Model.count(Shared.selection) > 0
    @Published var message: String?

    var ready: Bool { authorized && hasApps && engine.hasKey }

    static func count(_ s: FamilyActivitySelection) -> Int {
        s.applicationTokens.count + s.categoryTokens.count + s.webDomainTokens.count
    }

    func refresh() {
        authorized = AuthorizationCenter.shared.authorizationStatus == .approved
        attempt { try $0.tick(now: .now) }
        if ready, !engine.isOpen(now: .now) { Lock.close() }
    }

    func authorize() async {
        do {
            try await AuthorizationCenter.shared.requestAuthorization(for: .individual)
            _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert, .sound])
        } catch { message = "Post Pass needs Screen Time access to lock TikTok." }
        refresh()
    }

    /// Adding apps is always fine. Removing any needs the key.
    func choose(_ new: FamilyActivitySelection, pin: String? = nil) {
        let old = Shared.selection
        let removes = !old.applicationTokens.isSubset(of: new.applicationTokens)
            || !old.categoryTokens.isSubset(of: new.categoryTokens)
            || !old.webDomainTokens.isSubset(of: new.webDomainTokens)
        if removes && engine.hasKey {
            guard attempt({ try $0.checkKey(hash: Shared.hash(pin ?? ""), now: .now) }) else { return }
        }
        Shared.selection = new
        hasApps = Model.count(new) > 0
        refresh()
    }

    func setKey(_ pin: String) { attempt { try $0.setKey(hash: Shared.hash(pin), now: .now) }; refresh() }
    func change(to rules: Rules) { attempt { try $0.change(to: rules, now: .now) } }
    func requestSlowUnlock() { attempt { try $0.requestSlowUnlock(now: .now) } }
    func unlock(pin: String) { open { try $0.unlockWithKey(hash: Shared.hash(pin), now: .now) } }
    func claimSlowUnlock() { open { try $0.claimSlowUnlock(now: .now) } }

    func finishPass() { attempt { $0.endPass() }; Lock.close() }

    func startPass(video url: URL) async {
        defer { try? FileManager.default.removeItem(at: url) }
        do {
            let seconds = try await AVURLAsset(url: url).load(.duration).seconds
            guard seconds >= 5 else { message = "That clip is under 5 seconds. Pick your finished video."; return }
            let id = try await Task.detached { try Model.fingerprint(url) }.value
            open { try $0.startPass(videoID: id, now: .now) }
        } catch { message = "Couldn't read that video. Try again." }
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
        switch error as? PassError {
        case .alreadyOpen: return "TikTok is already open."
        case .videoAlreadyUsed: return "You already used that video. Pick a new one."
        case .dailyCapReached: return "That's every pass for today. Back tomorrow."
        case .clockMovedBack: return "The phone's clock went backwards. Set it back to automatic."
        case .noKey: return "No key is set."
        case .wrongKey: return "Wrong key."
        case .tooManyTries(let d): return "Too many tries. Try again \(time(d))."
        case .waitNotOver(let d): return "Not yet. Ready \(time(d))."
        case .noRequest: return "Ask for an unlock first."
        case nil: return "Something went wrong."
        }
    }
}
