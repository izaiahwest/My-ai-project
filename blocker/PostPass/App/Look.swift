import SwiftUI

enum Look {
    static let red = Color(red: 1, green: 0.353, blue: 0.212)
    static let deep = Color(red: 0.788, green: 0.227, blue: 0.102)
    static let ink = Color(red: 0.141, green: 0.063, blue: 0.043)
    static let pale = Color(red: 1, green: 0.953, blue: 0.918)
    static let sky = Color(red: 0.663, green: 0.894, blue: 0.961)
}

struct BigButton: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.body.bold()).frame(maxWidth: .infinity, minHeight: 54)
            .foregroundStyle(Look.pale).background(Look.ink, in: .rect(cornerRadius: 14))
            .opacity(configuration.isPressed || !enabled ? 0.6 : 1)
    }
}

/// The storefront: shutter down when TikTok is locked, up while a pass is running.
struct Shop: View {
    var open: Bool
    var end: Date?
    var now: Date
    var body: some View {
        ZStack(alignment: .top) {
            Look.sky
            if open, let end {
                Text(timerInterval: now...max(end, now), countsDown: true)
                    .font(.system(size: 72, weight: .bold)).monospacedDigit()
                    .multilineTextAlignment(.center).padding(.top, 125)
            }
            VStack(spacing: 5) { ForEach(0..<16, id: \.self) { _ in Rectangle().fill(Look.pale.opacity(0.75)).frame(height: 13) } }
                .frame(maxWidth: .infinity, maxHeight: .infinity)
                .background(Color(red: 0.79, green: 0.67, blue: 0.6))
                .overlay { if !open {
                    Text("TikTok is locked").font(.title3.bold()).foregroundStyle(Look.pale)
                        .padding(.horizontal, 16).padding(.vertical, 9).background(Look.ink, in: .rect(cornerRadius: 8))
                } }
                .border(Look.ink, width: 6)
                .padding(.horizontal, 24).padding(.top, 46)
                .offset(y: open ? -205 : 0)
                .animation(.easeInOut(duration: 0.8), value: open)
            HStack(spacing: 0) { ForEach(0..<11, id: \.self) { $0.isMultiple(of: 2) ? Look.pale : Look.deep } }
                .frame(height: 46)
                .overlay(alignment: .bottom) { Look.ink.frame(height: 6) }
        }
        .frame(height: 290).clipped()
        .overlay(alignment: .bottom) { Look.ink.frame(height: 12) }
        .accessibilityElement(children: .combine)
    }
}
