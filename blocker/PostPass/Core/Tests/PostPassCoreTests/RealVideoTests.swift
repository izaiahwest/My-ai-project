#if canImport(AVFoundation) && canImport(Vision)
import XCTest
@testable import PostPassCore

/// Uses real video files made by Core/make-test-videos.sh.
final class RealVideoTests: XCTestCase {
    func read(_ name: String) async throws -> VideoFacts {
        guard let dir = ProcessInfo.processInfo.environment["TEST_VIDEOS"] else { throw XCTSkip("no test videos") }
        return try await VideoReader.read(URL(fileURLWithPath: dir).appendingPathComponent(name + ".mp4"))
    }
    func check(_ v: VideoFacts, used: [VideoPrint] = []) -> VideoProblem? {
        VideoCheck.problem(v, used: used, setUpAt: .distantPast, now: .now)
    }
    func testRealFiles() async throws {
        let a = try await read("a")
        XCTAssertGreaterThan(a.print.frames.count, 6)
        XCTAssertTrue(a.print.hasSound)
        XCTAssertNil(check(a), "new video")
        let copy = try await read("a-trimmed-reexport")
        XCTAssertEqual(check(copy, used: [a.print]), .alreadyUsed, "trimmed re-export")
        let same = try await read("same-spot-new-words")
        XCTAssertNil(check(same, used: [a.print]), "same background, new words")
        let mark = try await read("watermark")
        XCTAssertEqual(check(mark), .savedFromTikTok, "text: \(mark.screenText)")
        let still = try await read("still")
        XCTAssertEqual(check(still), .notAVideo)
        let old = try await read("old")
        XCTAssertEqual(check(old), .tooOld, "date: \(String(describing: old.madeAt))")
        let wide = try await read("wide")
        XCTAssertEqual(check(wide), .notVertical)
    }
}
#endif
