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
        XCTAssertTrue(e.isOpen(now: after(239))); XCTAssertFalse(e.isOpen(now: after(240)))
        XCTAssertFalse(e.shouldLock(now: after(60))); XCTAssertTrue(e.shouldLock(now: after(215)))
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
    func testDailyCapAndReset() throws {
        var e = Engine(); try e.change(to: Rules(passMinutes: 4, dailyCap: 2), now: t0)
        try e.startPass(videoID: "a", now: t0, calendar: cal)
        try e.startPass(videoID: "b", now: after(600), calendar: cal)
        assertThrows(.dailyCapReached) { try e.startPass(videoID: "c", now: after(1200), calendar: cal) }
        try e.startPass(videoID: "c", now: after(86400), calendar: cal)
        XCTAssertEqual(e.passesLeft(now: after(86400), calendar: cal), 1)
    }
    func testClockRollbackRefused() throws {
        var e = Engine(); try e.startPass(videoID: "a", now: t0, calendar: cal)
        assertThrows(.clockMovedBack) { try e.startPass(videoID: "b", now: after(-86400), calendar: cal) }
    }
    func testLooserWaitsStricterIsInstant() throws {
        var e = Engine()
        try e.change(to: Rules(passMinutes: 10, dailyCap: 15), now: t0)
        XCTAssertEqual(e.rules.passMinutes, 4)
        try e.tick(now: after(86399)); XCTAssertEqual(e.rules.passMinutes, 4)
        try e.tick(now: after(86400)); XCTAssertEqual(e.rules.passMinutes, 10)
        try e.change(to: Rules(passMinutes: 2, dailyCap: 5), now: after(86401))
        XCTAssertEqual(e.rules, Rules(passMinutes: 2, dailyCap: 5))
    }
    func testMixedChangeCountsAsLooser() throws {
        var e = Engine(); try e.change(to: Rules(passMinutes: 1, dailyCap: 30), now: t0)
        XCTAssertEqual(e.rules, Rules())
    }
    func testKey() throws {
        var e = Engine()
        assertThrows(.noKey) { try e.unlockWithKey(hash: "k", now: t0) }
        try e.setKey(hash: "k", now: t0)
        assertThrows(.wrongKey) { try e.setKey(hash: "mine", now: t0) }
        try e.unlockWithKey(hash: "k", now: t0)
        XCTAssertTrue(e.isOpen(now: after(899))); XCTAssertFalse(e.isOpen(now: after(900)))
    }
    func testKeyGuessingLocksOut() throws {
        var e = Engine(); try e.setKey(hash: "k", now: t0)
        for _ in 0..<5 { assertThrows(.wrongKey) { try e.unlockWithKey(hash: "x", now: t0) } }
        assertThrows(.tooManyTries(until: after(3600))) { try e.unlockWithKey(hash: "k", now: after(10)) }
        try e.unlockWithKey(hash: "k", now: after(3600))
    }
    func testSlowUnlock() throws {
        var e = Engine()
        assertThrows(.noRequest) { try e.claimSlowUnlock(now: t0) }
        try e.requestSlowUnlock(now: t0)
        assertThrows(.waitNotOver(until: after(86400))) { try e.claimSlowUnlock(now: after(3600)) }
        try e.claimSlowUnlock(now: after(86400)); XCTAssertTrue(e.isOpen(now: after(86401)))
        assertThrows(.noRequest) { try e.claimSlowUnlock(now: after(90000)) }
    }
    func testSurvivesSaving() throws {
        var e = Engine(); try e.setKey(hash: "k", now: t0); try e.startPass(videoID: "a", now: t0, calendar: cal)
        XCTAssertEqual(try JSONDecoder().decode(Engine.self, from: JSONEncoder().encode(e)), e)
    }
    func testBriefHasAnEnd() throws {
        let item = #"{"id":"N","product":"p","hook":"h","whyItWorks":"w","filmThis":"f"}"#
        let json = #"{"date":"2027-01-01","items":["# + Array(repeating: item, count: 25).joined(separator: ",") + "]}"
        XCTAssertEqual(try Brief.load(Data(json.utf8)).items.count, 10)
    }
}
