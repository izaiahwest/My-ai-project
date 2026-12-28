import AppIntents
import PostPassCore

/// Runs from an iPhone automation when TikTok closes, so leaving TikTok locks it.
struct LockTikTokNow: AppIntent {
    static let title: LocalizedStringResource = "Lock TikTok now"
    static let description = IntentDescription("Ends the current pass and locks TikTok.")
    static let openAppWhenRun = false

    @MainActor
    func perform() async throws -> some IntentResult {
        var engine = Shared.engine
        guard engine.sealedUntil != nil else { return .result() }
        engine.leftTikTok(now: .now)
        Shared.engine = engine
        if !engine.isOpen(now: .now) { Lock.close() }
        return .result()
    }
}
