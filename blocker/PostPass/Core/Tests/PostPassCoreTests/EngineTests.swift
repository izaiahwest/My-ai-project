import XCTest
@testable import PostPassCore

final class EngineTests: XCTestCase {
    var cal: Calendar { var c = Calendar(identifier: .gregorian); c.timeZone = TimeZone(identifier: "UTC")!; return c }
    let t0 = Date(timeIntervalSince1970: 1_800_000_000) // 2027-01-15 08:00 UTC
    func after(_ s: TimeInterval) -> Date { t0.addingTimeInterval(s) }
    func assertThrows(_ want: PassError, _ f: () throws -> Void, line: UInt = #line) {
        XCTAssertThrowsError(try f(), line: line) { XCTAssertEqual($0 as? PassError, want, line: line) }
    }

    func testLockedByDefault() {
        XCTAssertFalse(Engine().isOpen(now: t0)); XCTAssertTrue(Engine().shouldLock(now: t0))
    }
    func testPassOpensThenLocks() throws {
        var e = Engine(); try e.startPass(videoID: "a", now: t0, calendar: cal)
        XCTAssertTrue(e.isOpen(now: after(119))); XCTAssertFalse(e.isOpen(now: after(120)))
        XCTAssertFalse(e.shouldLock(now: after(60))); XCTAssertTrue(e.shouldLock(now: after(95)))
    }
    func testNoStackingPasses() throws {
        var e = Engine(); try e.startPass(videoID: "a", now: t0, calendar: cal)
        assertThrows(.alreadyOpen) { try e.startPass(videoID: "b", now: after(10), calendar: cal) }
        XCTAssertFalse(e.usedVideos.contains("b"))
    }
    func testSameVideoNeverWorksTwice() throws {
        var e = Engine(); try e.startPass(videoID: "a", now: t0, calendar: cal)
        assertThrows(.videoAlreadyUsed) { try e.startPass(videoID: "a", now: after(86400 * 3), calendar: cal) }
    }
    func testDailyLimitIsHard() throws {
        var e = Engine(); try e.change(to: Rules(passMinutes: 2, dailyMinutes: 5), now: t0)
        try e.startPass(videoID: "a", now: t0, calendar: cal)
        try e.startPass(videoID: "b", now: after(600), calendar: cal)
        try e.startPass(videoID: "c", now: after(1200), calendar: cal)
        XCTAssertFalse(e.isOpen(now: after(1200 + 61))) // only 1 minute was left
        assertThrows(.dailyLimitReached) { try e.startPass(videoID: "d", now: after(1800), calendar: cal) }
        try e.startPass(videoID: "d", now: after(86400), calendar: cal)
        XCTAssertEqual(e.secondsLeft(now: after(86400), calendar: cal), 180)
    }
    func testLockingEarlyGivesTimeBack() throws {
        var e = Engine(); try e.startPass(videoID: "a", now: t0, calendar: cal)
        e.endVisit(now: after(60)); XCTAssertFalse(e.isOpen(now: after(60)))
        XCTAssertEqual(e.secondsLeft(now: after(61), calendar: cal), 1740)
        e.endVisit(now: after(9999)); XCTAssertEqual(e.secondsLeft(now: after(9999), calendar: cal), 1740)
    }
    func testLeavingLocksAndAllowsOneReturn() throws {
        var e = Engine(); e.leftTikTok(now: t0); XCTAssertFalse(e.canGoBack(now: t0))
        try e.startPass(videoID: "a", now: t0, calendar: cal)
        e.leftTikTok(now: after(30)); XCTAssertFalse(e.isOpen(now: after(30)))
        XCTAssertTrue(e.canGoBack(now: after(40))); XCTAssertFalse(e.canGoBack(now: after(120)))
        try e.goBack(now: after(50), calendar: cal)
        XCTAssertTrue(e.isOpen(now: after(119))); XCTAssertFalse(e.isOpen(now: after(120))) // no extra time
        e.leftTikTok(now: after(60)); XCTAssertFalse(e.canGoBack(now: after(61)))
        assertThrows(.tooLateToGoBack) { try e.goBack(now: after(61), calendar: cal) }
        XCTAssertEqual(e.secondsLeft(now: after(61), calendar: cal), 1760)
        try e.startPass(videoID: "b", now: after(200), calendar: cal)
        e.leftTikTok(now: after(210)); XCTAssertTrue(e.canGoBack(now: after(211))) // fresh pass, fresh return
    }
    func testNoReturnAfterEmergencyOrPressingDone() throws {
        var e = Engine(); try e.useEmergency(now: t0); e.leftTikTok(now: after(10))
        XCTAssertFalse(e.canGoBack(now: after(11)))
        try e.startPass(videoID: "a", now: after(20), calendar: cal); e.endVisit(now: after(30))
        XCTAssertFalse(e.canGoBack(now: after(31)))
    }
    func testSealBlocksLoosening() throws {
        var e = Engine(); try e.change(to: Rules(passMinutes: 5), now: t0)
        try e.seal(days: 7, now: after(10)); let end = after(10 + 7 * 86400)
        try e.tick(now: after(90000)); XCTAssertEqual(e.rules.passMinutes, 2) // sealing cancels a waiting change
        assertThrows(.sealed(until: end)) { try e.change(to: Rules(dailyMinutes: 90), now: after(90001)) }
        assertThrows(.sealed(until: end)) { try e.allowRemovingApps(hash: nil, now: after(90001)) }
        try e.change(to: Rules(dailyMinutes: 20), now: after(90002)); XCTAssertEqual(e.rules.dailyMinutes, 20)
        try e.seal(days: 1, now: after(90003)); XCTAssertEqual(e.sealedUntil, end) // never shorter
        try e.allowRemovingApps(hash: nil, now: end)
    }
    func testCannotGiveYourselfAKeyLater() throws {
        var e = Engine(); try e.seal(days: 7, now: t0)
        try e.seal(days: 30, keyHash: "mine", now: after(10)); XCTAssertFalse(e.hasKey)
        assertThrows(.noKey) { try e.unlockWithKey(hash: "mine", now: after(20)) }
    }
    func testKeyLetsHolderRemoveApps() throws {
        var e = Engine(); try e.seal(days: 7, keyHash: "k", now: t0)
        try e.allowRemovingApps(hash: "k", now: after(1))
        assertThrows(.wrongKey) { try e.allowRemovingApps(hash: "x", now: after(1)) }
        assertThrows(.sealed(until: after(7 * 86400))) { try e.allowRemovingApps(hash: nil, now: after(1)) }
    }
    func testEmergenciesRunOutAndComeBack() throws {
        var e = Engine()
        for i in 0..<2 { try e.useEmergency(now: after(Double(i) * 3600)) }
        XCTAssertEqual(e.emergenciesLeft(now: after(10000)), 0)
        assertThrows(.noEmergencies(next: after(30 * 86400))) { try e.useEmergency(now: after(7200)) }
        try e.useEmergency(now: after(30 * 86400)); XCTAssertEqual(e.emergenciesLeft(now: after(30 * 86400)), 0)
        assertThrows(.noEmergencies(next: after(30 * 86400 + 3600))) { try e.useEmergency(now: after(30 * 86400 + 1000)) }
    }
    func testEmergencyLasts10MinutesAndSkipsDailyLimit() throws {
        var e = Engine(); try e.useEmergency(now: t0)
        XCTAssertTrue(e.isOpen(now: after(599))); XCTAssertFalse(e.isOpen(now: after(600)))
        XCTAssertEqual(e.secondsLeft(now: t0, calendar: cal), 1800)
        assertThrows(.alreadyOpen) { try e.useEmergency(now: after(5)) }
    }
    func testClockRollbackRefused() throws {
        var e = Engine(); try e.startPass(videoID: "a", now: t0, calendar: cal)
        assertThrows(.clockMovedBack) { try e.startPass(videoID: "b", now: after(-86400), calendar: cal) }
    }
    func testLooserWaitsStricterIsInstant() throws {
        var e = Engine()
        try e.change(to: Rules(passMinutes: 10), now: t0)
        try e.tick(now: after(86399)); XCTAssertEqual(e.rules.passMinutes, 2)
        try e.tick(now: after(86400)); XCTAssertEqual(e.rules.passMinutes, 10)
        try e.change(to: Rules(passMinutes: 1, dailyMinutes: 20), now: after(86401))
        XCTAssertEqual(e.rules, Rules(passMinutes: 1, dailyMinutes: 20))
    }
    func testMixedChangeCountsAsLooser() throws {
        var e = Engine(); try e.change(to: Rules(passMinutes: 1, dailyMinutes: 120), now: t0)
        XCTAssertEqual(e.rules, Rules())
    }
    func testKey() throws {
        var e = Engine()
        assertThrows(.noKey) { try e.unlockWithKey(hash: "k", now: t0) }
        try e.seal(days: 7, keyHash: "k", now: t0); try e.unlockWithKey(hash: "k", now: t0)
        XCTAssertTrue(e.isOpen(now: after(599))); XCTAssertFalse(e.isOpen(now: after(600)))
    }
    func testKeyGuessingLocksOut() throws {
        var e = Engine(); try e.seal(days: 7, keyHash: "k", now: t0)
        for _ in 0..<5 { assertThrows(.wrongKey) { try e.unlockWithKey(hash: "x", now: t0) } }
        assertThrows(.tooManyTries(until: after(3600))) { try e.unlockWithKey(hash: "k", now: after(10)) }
        try e.unlockWithKey(hash: "k", now: after(3600))
    }
    func testSurvivesSaving() throws {
        var e = Engine(); try e.seal(days: 7, keyHash: "k", now: t0); try e.startPass(videoID: "a", now: t0, calendar: cal)
        XCTAssertEqual(try JSONDecoder().decode(Engine.self, from: JSONEncoder().encode(e)), e)
    }
    func testBriefHasAnEnd() throws {
        let item = #"{"id":"N","source":"s","product":"p","hook":"h","whyItWorks":"w","filmThis":"f"}"#
        let json = #"{"date":"2027-01-01","items":["# + Array(repeating: item, count: 25).joined(separator: ",") + "]}"
        XCTAssertEqual(try Brief.load(Data(json.utf8)).items.count, 10)
    }
}
