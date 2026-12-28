import CryptoKit
import DeviceActivity
import FamilyControls
import Foundation
import ManagedSettings
import PostPassCore

/// Shared by the app and the background extension.
enum Shared {
    static let group = "group.com.izaiahwest.postpass"
    static var defaults: UserDefaults { UserDefaults(suiteName: group)! }

    static var engine: Engine {
        get { read("engine") ?? Engine() }
        set { write(newValue, "engine") }
    }
    static var selection: FamilyActivitySelection {
        get { read("selection") ?? FamilyActivitySelection() }
        set { write(newValue, "selection") }
    }
    static var salt: String {
        if let s = defaults.string(forKey: "salt") { return s }
        let s = UUID().uuidString
        defaults.set(s, forKey: "salt")
        return s
    }
    /// Videos made before this don't earn passes.
    static var setUpAt: Date { defaults.object(forKey: "setUpAt") as? Date ?? .now }
    static func markSetUp() {
        if defaults.object(forKey: "setUpAt") == nil { defaults.set(Date.now, forKey: "setUpAt") }
    }
    static func hash(_ pin: String) -> String {
        SHA256.hash(data: Data((salt + pin).utf8)).map { String(format: "%02x", $0) }.joined()
    }
    private static func read<T: Decodable>(_ key: String) -> T? {
        defaults.data(forKey: key).flatMap { try? JSONDecoder().decode(T.self, from: $0) }
    }
    private static func write<T: Encodable>(_ value: T, _ key: String) {
        if let data = try? JSONEncoder().encode(value) { defaults.set(data, forKey: key) }
    }
}

enum Lock {
    static let store = ManagedSettingsStore(named: .init("postpass"))
    static let activity = DeviceActivityName("pass")

    static func close() {
        let s = Shared.selection
        store.shield.applications = s.applicationTokens.isEmpty ? nil : s.applicationTokens
        store.shield.applicationCategories = s.categoryTokens.isEmpty ? nil : .specific(s.categoryTokens)
        store.shield.webDomains = s.webDomainTokens.isEmpty ? nil : s.webDomainTokens
        store.webContent.blockedByFilter = .specific([WebDomain(domain: "tiktok.com")])
        store.application.denyAppRemoval = true
        store.dateAndTime.requireAutomaticDateAndTime = true
    }

    /// Books the re-lock FIRST. If iOS refuses, this throws and TikTok stays locked.
    static func open(until end: Date, now: Date = .now) throws {
        // iOS needs intervals of 15+ minutes, so the interval runs long and the
        // "ending soon" warning is timed to land exactly when the pass is over.
        let intervalEnd = max(end.addingTimeInterval(60), now.addingTimeInterval(16 * 60))
        let parts: Set<Calendar.Component> = [.year, .month, .day, .hour, .minute, .second]
        let schedule = DeviceActivitySchedule(
            intervalStart: Calendar.current.dateComponents(parts, from: now),
            intervalEnd: Calendar.current.dateComponents(parts, from: intervalEnd),
            repeats: false,
            warningTime: DateComponents(second: Int(intervalEnd.timeIntervalSince(end)))
        )
        try DeviceActivityCenter().startMonitoring(activity, during: schedule)
        store.shield.applications = nil
        store.shield.applicationCategories = nil
        store.shield.webDomains = nil
        store.webContent.blockedByFilter = nil
    }
}
