import Foundation

/// A small fingerprint of a video. The video itself is never stored.
public struct VideoPrint: Codable, Equatable, Sendable {
    /// One picture hash per second.
    public var frames: [UInt64]
    /// Loudness every 0.1 s. Empty when there is no usable sound.
    public var loudness: [Float]
    public init(frames: [UInt64], loudness: [Float]) { self.frames = frames; self.loudness = loudness }

    /// Same video, even if it was re-exported, resized or trimmed?
    /// Many creators film in the same spot, so matching pictures alone is not enough:
    /// when both videos have sound, the sound has to match too.
    public func isCopy(of other: VideoPrint) -> Bool {
        if hasSound && other.hasSound {
            guard let shift = Self.soundShift(loudness, other.loudness) else { return false }
            return pictureMatch(other, shift: Int((Double(shift) / 10).rounded()), maxBits: 14) >= 0.6
        }
        if hasSound != other.hasSound { return false }
        return (-5...5).contains { pictureMatch(other, shift: $0, maxBits: 5) >= 0.9 }
    }

    var hasSound: Bool { loudness.count >= 30 && Self.spread(loudness[...]) > 0.05 }

    /// Share of overlapping seconds that look alike. `shift` = seconds this one starts into the other.
    func pictureMatch(_ other: VideoPrint, shift: Int, maxBits: Int) -> Double {
        var same = 0, seen = 0
        for i in frames.indices {
            let near = [i + shift - 1, i + shift, i + shift + 1].filter(other.frames.indices.contains)
            guard !near.isEmpty else { continue }
            seen += 1
            if near.contains(where: { (frames[i] ^ other.frames[$0]).nonzeroBitCount <= maxBits }) { same += 1 }
        }
        return seen * 2 >= min(frames.count, other.frames.count) && seen > 0 ? Double(same) / Double(seen) : 0
    }

    /// Slides one sound over the other and returns the offset where they line up, if they do.
    static func soundShift(_ a: [Float], _ b: [Float], needed: Float = 0.85) -> Int? {
        let minOverlap = max(30, min(a.count, b.count) * 6 / 10)
        var best: (shift: Int, score: Float)?
        for shift in (minOverlap - a.count)...(b.count - minOverlap) {
            let from = max(0, -shift), to = min(a.count, b.count - shift)
            guard to - from >= minOverlap else { continue }
            let score = correlation(a[from..<to], b[(from + shift)..<(to + shift)])
            if score > (best?.score ?? needed) { best = (shift, score) }
        }
        return best?.shift
    }

    static func spread(_ x: ArraySlice<Float>) -> Float {
        guard !x.isEmpty else { return 0 }
        let mean = x.reduce(0, +) / Float(x.count)
        return (x.reduce(0) { $0 + ($1 - mean) * ($1 - mean) } / Float(x.count)).squareRoot()
    }

    static func correlation(_ a: ArraySlice<Float>, _ b: ArraySlice<Float>) -> Float {
        let n = Float(a.count), ma = a.reduce(0, +) / n, mb = b.reduce(0, +) / n
        var ab: Float = 0, aa: Float = 0, bb: Float = 0
        for (x, y) in zip(a, b) { ab += (x - ma) * (y - mb); aa += (x - ma) * (x - ma); bb += (y - mb) * (y - mb) }
        return aa > 0 && bb > 0 ? ab / (aa * bb).squareRoot() : 0
    }
}

public struct VideoFacts: Sendable {
    public var seconds: Double
    public var width: Double
    public var height: Double
    /// When the file says it was made. Many editing apps leave this out.
    public var madeAt: Date?
    /// Words found on screen.
    public var screenText: [String]
    public var print: VideoPrint
    public init(seconds: Double, width: Double, height: Double, madeAt: Date?, screenText: [String], print: VideoPrint) {
        self.seconds = seconds; self.width = width; self.height = height
        self.madeAt = madeAt; self.screenText = screenText; self.print = print
    }
}

public enum VideoProblem: Error, Equatable, Sendable {
    case tooShort, notVertical, tooOld, savedFromTikTok, notAVideo, alreadyUsed
}

public enum VideoCheck {
    public static let minSeconds = 6.0
    public static let maxAge: TimeInterval = 7 * 24 * 3600

    /// nil means it passes.
    public static func problem(_ v: VideoFacts, used: [VideoPrint], setUpAt: Date, now: Date) -> VideoProblem? {
        if v.seconds < minSeconds { return .tooShort }
        if v.height <= v.width { return .notVertical }
        if let made = v.madeAt, made < max(setUpAt.addingTimeInterval(-24 * 3600), now.addingTimeInterval(-maxAge)) { return .tooOld }
        let text = v.screenText.map { $0.lowercased() }
        if text.contains(where: { $0.contains("tiktok") }) && text.contains(where: { $0.contains("@") }) { return .savedFromTikTok }
        if !v.print.hasSound, let first = v.print.frames.first,
           v.print.frames.allSatisfy({ ($0 ^ first).nonzeroBitCount <= 2 }) { return .notAVideo }
        if used.contains(where: { v.print.isCopy(of: $0) }) { return .alreadyUsed }
        return nil
    }
}
