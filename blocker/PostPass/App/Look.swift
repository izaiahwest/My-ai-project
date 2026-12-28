import SwiftUI

enum Look {
    static let bg = Color(red: 0.027, green: 0.027, blue: 0.031)
    static let card = Color(red: 0.075, green: 0.075, blue: 0.082)
    static let line = Color.white.opacity(0.09)
    static let text = Color(red: 0.957, green: 0.949, blue: 0.933)
    static let soft = Color(red: 0.62, green: 0.61, blue: 0.6)
    static let platinum = LinearGradient(
        colors: [Color(red: 0.98, green: 0.97, blue: 0.95), Color(red: 0.76, green: 0.75, blue: 0.73)],
        startPoint: .top, endPoint: .bottom)
    static let rim = AngularGradient(
        colors: [0.85, 0.25, 0.6, 0.18, 0.9, 0.3, 0.55, 0.2, 0.85].map { Color(white: $0) }, center: .center)
}

struct MainButton: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 17, weight: .semibold))
            .frame(maxWidth: .infinity, minHeight: 58)
            .foregroundStyle(Look.bg).background(Look.platinum, in: .capsule)
            .scaleEffect(configuration.isPressed ? 0.98 : 1)
            .opacity(enabled ? 1 : 0.35)
            .animation(.easeOut(duration: 0.15), value: configuration.isPressed)
    }
}

struct QuietButton: ButtonStyle {
    @Environment(\.isEnabled) private var enabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.system(size: 16, weight: .medium))
            .frame(maxWidth: .infinity, minHeight: 52)
            .foregroundStyle(Look.text).overlay(Capsule().strokeBorder(Look.line))
            .contentShape(.capsule).opacity(!enabled ? 0.35 : configuration.isPressed ? 0.6 : 1)
    }
}

struct Card<Content: View>: View {
    @ViewBuilder var content: Content
    var body: some View {
        VStack(alignment: .leading, spacing: 16) { content }
            .padding(20).frame(maxWidth: .infinity, alignment: .leading)
            .background(Look.card, in: .rect(cornerRadius: 24))
            .overlay(RoundedRectangle(cornerRadius: 24).strokeBorder(Look.line))
    }
}

/// A scrolling page with a large quiet title.
struct Page<Content: View>: View {
    var title: String
    @ViewBuilder var content: Content
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 16) {
                Text(title).font(.system(size: 36, weight: .light)).padding(.top, 24).padding(.bottom, 8)
                content
            }.padding(.horizontal, 20).padding(.bottom, 32)
        }
        .foregroundStyle(Look.text).background(Look.bg.ignoresSafeArea())
    }
}

/// The centerpiece. Sealed when locked; the lit ticks run down while a pass is open.
struct Dial: View {
    var open: Bool
    var left: TimeInterval
    var total: TimeInterval
    private let ticks = 72
    var body: some View {
        let share = open && total > 0 ? min(1, max(0, left / total)) : 0
        ZStack {
            Circle().fill(RadialGradient(colors: [Color(white: open ? 0.17 : 0.11), Look.bg], center: .top, startRadius: 0, endRadius: 280))
            Circle().strokeBorder(Look.rim, lineWidth: 2)
            Circle().strokeBorder(.black, lineWidth: 10).padding(2)
            Circle().strokeBorder(Look.line, lineWidth: 1).padding(12)
            ForEach(0..<ticks, id: \.self) { i in
                Capsule().fill(Look.text)
                    .opacity(open && Double(i) < share * Double(ticks) ? 1 : 0.16)
                    .frame(width: 2, height: i.isMultiple(of: 6) ? 16 : 10)
                    .frame(maxHeight: .infinity, alignment: .top).padding(.top, 24)
                    .rotationEffect(.degrees(Double(i) / Double(ticks) * 360))
            }
            if open {
                Text(Duration.seconds(max(0, left.rounded(.up))).formatted(.time(pattern: .minuteSecond)))
                    .font(.system(size: 68, weight: .thin)).monospacedDigit().foregroundStyle(Look.platinum)
            } else {
                VStack(spacing: 14) {
                    Image(systemName: "lock").font(.system(size: 46, weight: .ultraLight)).foregroundStyle(Look.platinum)
                    Text("Locked").font(.system(size: 20, weight: .light))
                }
            }
        }
        .aspectRatio(1, contentMode: .fit).frame(maxWidth: 310)
        .shadow(color: .white.opacity(open ? 0.13 : 0), radius: 50)
        .animation(.easeInOut(duration: 0.6), value: open)
        .accessibilityElement(children: .combine)
    }
}
