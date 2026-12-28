import Foundation

/// The rules the creator lives by. "Looser" means more TikTok time.
public struct Rules: Codable, Equatable, Sendable {
    public var passMinutes: Int
    public var dailyMinutes: Int
    public init(passMinutes: Int = 2, dailyMinutes: Int = 30) {
        self.passMinutes = min(max(passMinutes, 1), 15)
        self.dailyMinutes = min(max(dailyMinutes, 5), 120)
    }
    public func isLooser(than other: Rules) -> Bool {
        passMinutes > other.passMinutes || dailyMinutes > other.dailyMinutes
    }
}

public enum PassError: Error, Equatable {
    case alreadyOpen, videoAlreadyUsed, dailyLimitReached, clockMovedBack
    case tooLateToGoBack, noKey, wrongKey, tooManyTries(until: Date)
    case sealed(until: Date), noEmergencies(next: Date)
}

/// All decisions live here, with no Apple frameworks, so they can be tested anywhere.
public struct Engine: Codable, Equatable, Sendable {
    public static let waitForLoosening: TimeInterval = 24 * 3600
    public static let earlyUnlockMinutes = 10
    public static let maxEmergencies = 2
    public static let emergencyRefill: TimeInterval = 30 * 24 * 3600
    static let maxTries = 5
    static let triesLockout: TimeInterval = 3600

    struct Visit: Codable, Equatable, Sendable { var start: Date; var end: Date; var isPass: Bool }

    public private(set) var rules = Rules()
    public private(set) var pendingRules: Rules?
    public private(set) var pendingRulesAt: Date?
    public private(set) var sealedUntil: Date?
    public private(set) var usedVideos: Set<String> = []
    private var visits: [Visit] = []
    private var emergencies: [Date] = []
    private var keyHash: String?
    private var wrongTries = 0
    private var lockedOutUntil: Date?
    private var lastSeen: Date?
    private var goBackUntil: Date?

    public init() {}

    // MARK: Open or locked

    public var openUntil: Date? { visits.last?.end }
    /// Full length of the latest visit, for drawing the dial.
    public var openLength: TimeInterval { visits.last.map { $0.end.timeIntervalSince($0.start) } ?? 0 }

    public func isOpen(now: Date) -> Bool { openUntil.map { now < $0 } ?? false }

    /// Used by the background extension. Allows for iOS calling a few seconds early.
    public func shouldLock(now: Date, tolerance: TimeInterval = 30) -> Bool {
        openUntil.map { $0 <= now.addingTimeInterval(tolerance) } ?? true
    }

    /// Seconds of today's TikTok limit still unused. Locking early gives the rest back.
    public func secondsLeft(now: Date, calendar: Calendar = .current) -> TimeInterval {
        let used = visits.filter { $0.isPass && calendar.isDate($0.start, inSameDayAs: now) }
            .reduce(0) { $0 + $1.end.timeIntervalSince($1.start) }
        return max(0, Double(rules.dailyMinutes) * 60 - used)
    }

    /// Call when the app opens: notes the time and applies rule changes whose wait is over.
    public mutating func tick(now: Date) throws {
        if let lastSeen, now < lastSeen.addingTimeInterval(-120) { throw PassError.clockMovedBack }
        lastSeen = max(lastSeen ?? now, now)
        if let at = pendingRulesAt, let next = pendingRules, now >= at {
            rules = next
            pendingRules = nil
            pendingRulesAt = nil
        }
    }

    /// One new video = one pass, never past the daily limit.
    public mutating func startPass(videoID: String, now: Date, calendar: Calendar = .current) throws {
        try tick(now: now)
        guard !isOpen(now: now) else { throw PassError.alreadyOpen }
        guard !usedVideos.contains(videoID) else { throw PassError.videoAlreadyUsed }
        let left = secondsLeft(now: now, calendar: calendar)
        guard left >= 60 else { throw PassError.dailyLimitReached }
        usedVideos.insert(videoID)
        goBackUntil = nil
        visits.append(Visit(start: now, end: now.addingTimeInterval(min(left, Double(rules.passMinutes) * 60)), isPass: true))
    }

    public mutating func endVisit(now: Date) {
        guard isOpen(now: now), let last = visits.indices.last else { return }
        visits[last].end = max(visits[last].start, now)
    }

    /// You left TikTok, so lock it. If you left mid-post (to copy a link, say), you can go back
    /// once with the time that pass had left. Does nothing when TikTok is already locked.
    public mutating func leftTikTok(now: Date) {
        guard isOpen(now: now), let last = visits.last else { return }
        let canGoBack = last.isPass && goBackUntil == nil
        endVisit(now: now)
        goBackUntil = canGoBack ? last.end : .distantPast
    }

    public func canGoBack(now: Date) -> Bool {
        guard let goBackUntil, !isOpen(now: now) else { return false }
        return now < goBackUntil
    }

    public mutating func goBack(now: Date, calendar: Calendar = .current) throws {
        try tick(now: now)
        guard canGoBack(now: now), let end = goBackUntil else { throw PassError.tooLateToGoBack }
        let left = secondsLeft(now: now, calendar: calendar)
        guard left > 0 else { throw PassError.dailyLimitReached }
        visits.append(Visit(start: now, end: min(end, now.addingTimeInterval(left)), isPass: true))
    }

    private mutating func openEarly(now: Date) {
        endVisit(now: now)
        visits.append(Visit(start: now, end: now.addingTimeInterval(Double(Self.earlyUnlockMinutes) * 60), isPass: false))
    }

    // MARK: Seal

    public func isSealed(now: Date) -> Bool { sealedUntil.map { now < $0 } ?? false }

    /// Can be made longer, never shorter. A key can only be set here, the first time,
    /// so nobody can hand themselves one later.
    public mutating func seal(days: Int, keyHash newKey: String? = nil, now: Date) throws {
        try tick(now: now)
        if sealedUntil == nil { keyHash = newKey }
        sealedUntil = max(sealedUntil ?? now, now.addingTimeInterval(Double(days) * 24 * 3600))
        pendingRules = nil
        pendingRulesAt = nil
    }

    /// Stricter rules apply now. Looser ones are refused while sealed, and wait 24 hours after that.
    public mutating func change(to new: Rules, now: Date) throws {
        try tick(now: now)
        if new.isLooser(than: rules) {
            if isSealed(now: now), let sealedUntil { throw PassError.sealed(until: sealedUntil) }
            pendingRules = new
            pendingRulesAt = now.addingTimeInterval(Self.waitForLoosening)
        } else {
            rules = new
            pendingRules = nil
            pendingRulesAt = nil
        }
    }

    /// Removing a locked app: refused while sealed, unless the key holder says yes.
    public mutating func allowRemovingApps(hash: String?, now: Date) throws {
        try tick(now: now)
        if keyHash != nil, let hash { return try checkKey(hash: hash, now: now) }
        if isSealed(now: now), let sealedUntil { throw PassError.sealed(until: sealedUntil) }
    }

    // MARK: Emergency unlocks

    /// Two to start. A used one comes back after 30 days.
    public func emergenciesLeft(now: Date) -> Int {
        Self.maxEmergencies - emergencies.filter { now < $0.addingTimeInterval(Self.emergencyRefill) }.count
    }

    public mutating func useEmergency(now: Date) throws {
        try tick(now: now)
        guard !isOpen(now: now) else { throw PassError.alreadyOpen }
        guard emergenciesLeft(now: now) > 0 else {
            let recent = emergencies.suffix(Self.maxEmergencies)
            throw PassError.noEmergencies(next: (recent.first ?? now).addingTimeInterval(Self.emergencyRefill))
        }
        emergencies.append(now)
        openEarly(now: now)
    }

    // MARK: Outside key (optional)

    public var hasKey: Bool { keyHash != nil }

    mutating func checkKey(hash: String, now: Date) throws {
        guard let keyHash else { throw PassError.noKey }
        if let until = lockedOutUntil {
            if now < until { throw PassError.tooManyTries(until: until) }
            lockedOutUntil = nil
            wrongTries = 0
        }
        guard hash == keyHash else {
            wrongTries += 1
            if wrongTries >= Self.maxTries { lockedOutUntil = now.addingTimeInterval(Self.triesLockout) }
            throw PassError.wrongKey
        }
        wrongTries = 0
    }

    public mutating func unlockWithKey(hash: String, now: Date) throws {
        try tick(now: now)
        try checkKey(hash: hash, now: now)
        openEarly(now: now)
    }
}
