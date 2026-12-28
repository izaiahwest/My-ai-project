import DeviceActivity
import Foundation
import PostPassCore

/// Runs in the background, even when Post Pass is closed, and locks TikTok again.
final class PassMonitor: DeviceActivityMonitor {
    override func intervalWillEndWarning(for activity: DeviceActivityName) {
        super.intervalWillEndWarning(for: activity)
        lockIfOver()
    }
    override func intervalDidEnd(for activity: DeviceActivityName) {
        super.intervalDidEnd(for: activity)
        lockIfOver()
    }
    private func lockIfOver() {
        if Shared.engine.shouldLock(now: .now) { Lock.close() }
    }
}
