import XCTest
@testable import PostPassCore

final class VideoCheckTests: XCTestCase {
    struct Dice: RandomNumberGenerator { var s: UInt64; mutating func next() -> UInt64 { s = s &* 6364136223846793005 &+ 1442695040888963407; return s ^ (s >> 29) } }
    let now = Date(timeIntervalSince1970: 1_800_000_000)
    /// Talking-like loudness that holds each level for 0.2-0.6 s.
    func talk(_ seed: UInt64, _ n: Int = 200) -> [Float] {
        var d = Dice(s: seed), out: [Float] = []
        while out.count < n { let v = Float.random(in: -2.5 ... -0.5, using: &d); out += Array(repeating: v, count: Int.random(in: 2...6, using: &d)) }
        return Array(out.prefix(n))
    }
    func pics(_ seed: UInt64, _ n: Int = 20) -> [UInt64] { var d = Dice(s: seed); return (0..<n).map { _ in d.next() } }
    func facts(_ p: VideoPrint, s: Double = 20, w: Double = 1080, h: Double = 1920, made: Date? = nil, text: [String] = []) -> VideoFacts {
        VideoFacts(seconds: s, width: w, height: h, madeAt: made, screenText: text, print: p)
    }
    func check(_ v: VideoFacts, used: [VideoPrint] = []) -> VideoProblem? {
        VideoCheck.problem(v, used: used, setUpAt: now.addingTimeInterval(-86400 * 30), now: now)
    }
    lazy var a = VideoPrint(frames: pics(1), loudness: talk(1))

    func testNewVideoPasses() { XCTAssertNil(check(facts(a, made: now.addingTimeInterval(-3600)))) }
    func testNoDateStillPasses() { XCTAssertNil(check(facts(a))) }
    func testSameVideoCaught() { XCTAssertEqual(check(facts(a), used: [a]), .alreadyUsed) }
    func testTrimmedReexportCaught() {
        var d = Dice(s: 9)
        let cut = VideoPrint(frames: a.frames.dropFirst(2).map { $0 ^ (1 << UInt64.random(in: 0..<64, using: &d)) },
                             loudness: a.loudness.dropFirst(20).map { $0 - 0.2 + Float.random(in: -0.1...0.1, using: &d) })
        XCTAssertEqual(check(facts(cut), used: [a]), .alreadyUsed)
        XCTAssertTrue(a.isCopy(of: cut))
    }
    func testSameSpotDifferentWordsPasses() {
        for seed in 2...60 { XCTAssertNil(check(facts(VideoPrint(frames: a.frames, loudness: talk(UInt64(seed) * 7919))), used: [a])) }
    }
    func testSameSoundDifferentPicturesPasses() { XCTAssertNil(check(facts(VideoPrint(frames: pics(5), loudness: a.loudness)), used: [a])) }
    func testSilentCopyCaught() {
        let s = VideoPrint(frames: pics(3), loudness: [])
        XCTAssertEqual(check(facts(s), used: [s]), .alreadyUsed)
        XCTAssertNil(check(facts(VideoPrint(frames: pics(4), loudness: [])), used: [s]))
    }
    func testBadVideos() {
        XCTAssertEqual(check(facts(a, s: 5)), .tooShort)
        XCTAssertEqual(check(facts(a, w: 1920, h: 1080)), .notVertical)
        XCTAssertEqual(check(facts(a, made: now.addingTimeInterval(-86400 * 8))), .tooOld)
        XCTAssertEqual(check(facts(a, text: ["TikTok", "@someone"])), .savedFromTikTok)
        XCTAssertNil(check(facts(a, text: ["TikTok Shop deal"])))
        XCTAssertEqual(check(facts(VideoPrint(frames: Array(repeating: 7, count: 20), loudness: []))), .notAVideo)
    }
    func testVideosFromBeforeSetupDontCount() {
        let v = facts(a, made: now.addingTimeInterval(-86400 * 3))
        XCTAssertEqual(VideoCheck.problem(v, used: [], setUpAt: now, now: now), .tooOld)
    }
}
