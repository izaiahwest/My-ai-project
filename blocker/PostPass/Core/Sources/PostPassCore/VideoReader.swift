#if canImport(AVFoundation) && canImport(Vision)
import AVFoundation
import Vision

/// Reads a video on the phone and turns it into facts. Nothing is uploaded.
public enum VideoReader {
    static let maxSeconds = 90

    public static func read(_ url: URL) async throws -> VideoFacts {
        let asset = AVURLAsset(url: url)
        let seconds = try await asset.load(.duration).seconds
        guard let track = try await asset.loadTracks(withMediaType: .video).first else { throw VideoProblem.notAVideo }
        let (size, turn) = try await track.load(.naturalSize, .preferredTransform)
        let shown = CGRect(origin: .zero, size: size).applying(turn)
        let made = try await asset.load(.creationDate)?.load(.dateValue)

        async let frames = hashes(asset, seconds: seconds)
        async let text = words(asset, seconds: seconds)
        async let sound = loudness(asset)
        return try await VideoFacts(
            seconds: seconds, width: abs(shown.width), height: abs(shown.height), madeAt: made,
            screenText: text, print: VideoPrint(frames: frames, loudness: sound)
        )
    }

    private static func generator(_ asset: AVAsset, side: CGFloat) -> AVAssetImageGenerator {
        let g = AVAssetImageGenerator(asset: asset)
        g.appliesPreferredTrackTransform = true
        g.maximumSize = CGSize(width: side, height: side)
        g.requestedTimeToleranceBefore = CMTime(value: 1, timescale: 10)
        g.requestedTimeToleranceAfter = CMTime(value: 1, timescale: 10)
        return g
    }

    private static func hashes(_ asset: AVAsset, seconds: Double) async throws -> [UInt64] {
        let g = generator(asset, side: 160)
        var out: [UInt64] = []
        for s in 0..<min(maxSeconds, Int(seconds)) {
            let image = try await g.image(at: CMTime(seconds: Double(s) + 0.5, preferredTimescale: 600)).image
            out.append(hash(image))
        }
        return out
    }

    /// Difference hash: shrink to 9x8 gray, note whether each pixel is brighter than the next.
    static func hash(_ image: CGImage) -> UInt64 {
        var px = [UInt8](repeating: 0, count: 72)
        px.withUnsafeMutableBytes { raw in
            let c = CGContext(data: raw.baseAddress, width: 9, height: 8, bitsPerComponent: 8, bytesPerRow: 9,
                              space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)
            c?.interpolationQuality = .high
            c?.draw(image, in: CGRect(x: 0, y: 0, width: 9, height: 8))
        }
        var bits: UInt64 = 0
        for y in 0..<8 { for x in 0..<8 { bits = bits << 1 | (px[y * 9 + x] > px[y * 9 + x + 1] ? 1 : 0) } }
        return bits
    }

    private static func words(_ asset: AVAsset, seconds: Double) async throws -> [String] {
        let g = generator(asset, side: 1280)
        var out: [String] = []
        for part in [0.1, 0.35, 0.6, 0.85, 0.97] {
            let image = try await g.image(at: CMTime(seconds: seconds * part, preferredTimescale: 600)).image
            let request = VNRecognizeTextRequest()
            request.recognitionLevel = .accurate
            request.usesLanguageCorrection = false
            try VNImageRequestHandler(cgImage: image).perform([request])
            out += (request.results ?? []).compactMap { $0.topCandidates(1).first?.string }
        }
        return out
    }

    private static func loudness(_ asset: AVAsset) async throws -> [Float] {
        guard let track = try await asset.loadTracks(withMediaType: .audio).first else { return [] }
        let rate = 8000, step = rate / 10
        let reader = try AVAssetReader(asset: asset)
        let output = AVAssetReaderTrackOutput(track: track, outputSettings: [
            AVFormatIDKey: kAudioFormatLinearPCM, AVSampleRateKey: rate, AVNumberOfChannelsKey: 1,
            AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false,
            AVLinearPCMIsBigEndianKey: false, AVLinearPCMIsNonInterleaved: false,
        ])
        reader.add(output)
        guard reader.startReading() else { return [] }
        var out: [Float] = [], sum: Float = 0, count = 0
        while out.count < maxSeconds * 10, let buffer = output.copyNextSampleBuffer() {
            guard let block = CMSampleBufferGetDataBuffer(buffer) else { continue }
            var samples = [Int16](repeating: 0, count: CMBlockBufferGetDataLength(block) / 2)
            CMBlockBufferCopyDataBytes(block, atOffset: 0, dataLength: samples.count * 2, destination: &samples)
            for s in samples {
                let v = Float(s) / 32768
                sum += v * v
                count += 1
                if count == step {
                    out.append(log10((sum / Float(step)).squareRoot() + 0.001))
                    sum = 0
                    count = 0
                }
            }
        }
        reader.cancelReading()
        return out
    }
}
#endif
