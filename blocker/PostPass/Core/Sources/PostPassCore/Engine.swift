import Foundation

/// The rules the creator lives by. "Looser" means more TikTok time.
public struct Rules: Codable, Equatable, Sendable {
    public var passMinutes: Int
    public var dailyCap: Int
    public init(passMinutes: Int = 4, dailyCap: Int = 15) {
        self.passMinutes = min(max(passMinutes, 1), 15)
        self.dailyCap = min(max(dailyCap, 1), 30)
    }
    public func isLooser(than other: Rules) -> Bool {
        passMinutes > other.passMinutes || dailyCap > other.dailyCap
    }
    public var maxMinutesPerDay: Int { passMinutes * dailyCap }
}

public enum PassError: Error, Equatable {
    case alreadyOpen, videoAlreadyUsed, dailyCapReached, clockMovedBack
    case noKey, wrongKey, tooManyTries(until: Date), waitNotOver(until: Date), noRequest
}

/// All decisions live here, with no Apple frameworks, so they can be tested anywhere.
public struct Engine: Codable, Equatable, Sendable {
    public static let waitForLoosening: TimeInterval = 24 * 3600
    public static let keyUnlockMinutes = 15
    static let maxTries = 5
    static let triesLockout: TimeInterval = 3600

    public private(set) var rules = Rules()
    public private(set) var pendingRules: Rules?
    public private(set) var pendingRulesAt: Date?
    public private(set) var openUntil: Date?
    public private(set) var passes: [Date] = []
    public private(set) var usedVideos: Set<String> = []
    public private(set) var unlockReadyAt: Date?
    private var keyHash: String?
    private var wrongTries = 0
    private var lockedOutUntil: Date?
    private var lastSeen: Date?

    public init() {}

    public var hasKey: Bool { keyHash != nil }

    public func isOpen(now: Date) -> Bool {
        guard let openUntil else { return false }
        return now < openUntil
    }

    /// Used by the background extension. Allows for iOS calling a few seconds early.
    public func shouldLock(now: Date, tolerance: TimeInterval = 30) -> Bool {
        guard let openUntil else { return true }
        return openUntil <= now.addingTimeInterval(tolerance)
    }

    public func passesToday(now: Date, calendar: Calendar = .current) -> Int {
        passes.filter { calendar.isDate($0, inSameDayAs: now) }.count
    }

    public func passesLeft(now: Date, calendar: Calendar = .current) -> Int {
        max(0, rules.dailyCap - passesToday(now: now, calendar: calendar))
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

    /// One finished video = one pass.
    public mutating func startPass(videoID: String, now: Date, calendar: Calendar = .current) throws {
        try tick(now: now)
        guard !isOpen(now: now) else { throw PassError.alreadyOpen }
        guard !usedVideos.contains(videoID) else { throw PassError.videoAlreadyUsed }
        guard passesLeft(now: now, calendar: calendar) > 0 else { throw PassError.dailyCapReached }
        usedVideos.insert(videoID)
        passes.append(now)
        openUntil = now.addingTimeInterval(Double(rules.passMinutes) * 60)
    }

    public mutating func endPass() { openUntil = nil }

    // MARK: Outside key

    /// The first key is free to set. Replacing it needs the old one.
    public mutating func setKey(hash: String, currentHash: String? = nil, now: Date) throws {
        if keyHash != nil { try checkKey(hash: currentHash ?? "", now: now) }
        keyHash = hash
    }

    public mutating func checkKey(hash: String, now: Date) throws {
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
        openUntil = now.addingTimeInterval(Double(Self.keyUnlockMinutes) * 60)
    }

    /// No key around: ask now, wait 24 hours, get one 15-minute unlock.
    public mutating func requestSlowUnlock(now: Date) throws {
        try tick(now: now)
        if unlockReadyAt == nil { unlockReadyAt = now.addingTimeInterval(Self.waitForLoosening) }
    }

    public mutating func claimSlowUnlock(now: Date) throws {
        try tick(now: now)
        guard let ready = unlockReadyAt else { throw PassError.noRequest }
        guard now >= ready else { throw PassError.waitNotOver(until: ready) }
        unlockReadyAt = nil
        openUntil = now.addingTimeInterval(Double(Self.keyUnlockMinutes) * 60)
    }

    /// Stricter rules apply now. Looser rules wait 24 hours.
    public mutating func change(to new: Rules, now: Date) throws {
        try tick(now: now)
        if new.isLooser(than: rules) {
            pendingRules = new
            pendingRulesAt = now.addingTimeInterval(Self.waitForLoosening)
        } else {
            rules = new
            pendingRules = nil
            pendingRulesAt = nil
        }
    }
}
