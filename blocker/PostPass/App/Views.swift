import CoreTransferable
import FamilyControls
import PhotosUI
import PostPassCore
import SwiftUI
import UniformTypeIdentifiers

struct PickedVideo: Transferable {
    let url: URL
    static var transferRepresentation: some TransferRepresentation {
        FileRepresentation(importedContentType: .movie) { received in
            let copy = FileManager.default.temporaryDirectory
                .appendingPathComponent(UUID().uuidString)
                .appendingPathExtension(received.file.pathExtension)
            try FileManager.default.copyItem(at: received.file, to: copy)
            return PickedVideo(url: copy)
        }
    }
}

struct SetupView: View {
    @EnvironmentObject var model: Model
    @State private var picking = false
    @State private var selection = Shared.selection
    @State private var pin = ""
    var body: some View {
        Page(title: "Set up Post Pass") {
            Card {
                Step(title: "Allow the lock", detail: "Post Pass uses Screen Time to lock apps.", done: model.authorized)
                if !model.authorized { Button("Allow") { Task { await model.authorize() } }.buttonStyle(MainButton()) }
            }
            Card {
                Step(title: "Choose TikTok", detail: "Add any other app you scroll.", done: model.hasApps)
                Button(model.hasApps ? "Change apps" : "Choose apps") { picking = true }
                    .buttonStyle(QuietButton()).disabled(!model.authorized)
            }
            Card {
                Step(title: "Hand over the key", detail: "Someone you trust picks 6 digits and doesn't tell you.", done: false)
                KeyField(text: $pin)
                Button("Seal it") { model.setKey(pin); pin = "" }.buttonStyle(MainButton())
                    .disabled(!model.hasApps || pin.count != 6 || !pin.allSatisfy(\.isNumber))
            }
        }
        .familyActivityPicker(isPresented: $picking, selection: $selection)
        .onChange(of: picking) { _, open in if !open { model.choose(selection) } }
    }
}

struct Step: View {
    var title: String
    var detail: String
    var done: Bool
    var body: some View {
        HStack(alignment: .top) {
            VStack(alignment: .leading, spacing: 4) {
                Text(title).font(.system(size: 20, weight: .medium))
                Text(detail).foregroundStyle(Look.soft)
            }
            Spacer()
            if done { Image(systemName: "checkmark").accessibilityLabel("Done") }
        }
    }
}

struct KeyField: View {
    @Binding var text: String
    var body: some View {
        SecureField("", text: $text, prompt: Text("6-digit key").foregroundStyle(Look.soft))
            .keyboardType(.numberPad).padding(.horizontal, 18).frame(height: 54)
            .background(Look.bg, in: .capsule).overlay(Capsule().strokeBorder(Look.line))
    }
}

struct HomeView: View {
    @State private var tab = ProcessInfo.processInfo.environment["TAB"] ?? "post"
    var body: some View {
        TabView(selection: $tab) {
            PassView().tabItem { Label("Pass", systemImage: "circle.dashed") }.tag("post")
            BriefView().tabItem { Label("Brief", systemImage: "text.alignleft") }.tag("brief")
            RulesView().tabItem { Label("Rules", systemImage: "slider.horizontal.3") }.tag("rules")
        }
    }
}

struct PassView: View {
    @EnvironmentObject var model: Model
    @State private var item: PhotosPickerItem?
    @State private var loading = false
    var body: some View {
        TimelineView(.periodic(from: .now, by: 1)) { context in
            let open = model.engine.isOpen(now: context.date)
            VStack(spacing: 0) {
                Spacer()
                Dial(open: open, left: model.engine.openUntil?.timeIntervalSince(context.date) ?? 0,
                     total: Double(model.engine.rules.passMinutes) * 60)
                Spacer()
                VStack(spacing: 8) {
                    Text(open ? "TikTok is open" : "TikTok is locked").font(.system(size: 30, weight: .light))
                    Text(open ? "Post it, then get out."
                         : "A new video opens it for \(model.engine.rules.passMinutes) minutes.\n\(model.engine.passesLeft(now: context.date)) passes left today.")
                        .foregroundStyle(Look.soft).multilineTextAlignment(.center)
                }
                Spacer()
                if open {
                    Button("I posted, lock it") { model.finishPass() }.buttonStyle(MainButton())
                } else {
                    PhotosPicker(selection: $item, matching: .videos, preferredItemEncoding: .current) {
                        Text(loading ? "Checking your video" : "Choose new video")
                    }.buttonStyle(MainButton()).disabled(loading)
                }
            }
            .padding(.horizontal, 24).padding(.bottom, 24).frame(maxWidth: .infinity)
            .foregroundStyle(Look.text).background(Look.bg.ignoresSafeArea())
        }
        .onChange(of: item) { _, picked in
            guard let picked else { return }
            loading = true
            Task {
                if let video = try? await picked.loadTransferable(type: PickedVideo.self) {
                    await model.startPass(video: video.url)
                } else { model.message = "Couldn't load that video. Try again." }
                item = nil
                loading = false
            }
        }
    }
}

struct BriefView: View {
    private let brief: Brief? = Bundle.main.url(forResource: "brief", withExtension: "json")
        .flatMap { try? Data(contentsOf: $0) }.flatMap { try? Brief.load($0) }
    var body: some View {
        Page(title: "Trend Brief") {
            if let brief, !brief.items.isEmpty {
                ForEach(brief.items) { item in
                    Card {
                        Text(item.product).foregroundStyle(Look.soft)
                        Text("“\(item.hook)”").font(.system(size: 24, weight: .light))
                        Text(item.whyItWorks).foregroundStyle(Look.soft)
                        Text("Film this: \(item.filmThis)")
                    }
                }
                Text("That's it. Go film.").foregroundStyle(Look.soft)
            } else {
                Card {
                    Text("No brief yet").font(.system(size: 20, weight: .medium))
                    Text("Today's hooks and products will show up here. Ten at most, then you're done.").foregroundStyle(Look.soft)
                }
            }
        }
    }
}

struct RulesView: View {
    @EnvironmentObject var model: Model
    @State private var minutes = 4
    @State private var cap = 15
    @State private var pin = ""
    @State private var picking = false
    @State private var selection = Shared.selection
    var body: some View {
        Page(title: "Rules") {
            Card {
                Dialer(label: "Minutes per pass", value: $minutes, range: 1...15)
                Look.line.frame(height: 1)
                Dialer(label: "Passes a day", value: $cap, range: 1...30)
                Group {
                    if let at = model.engine.pendingRulesAt {
                        Text("Looser limits start \(at.formatted(date: .abbreviated, time: .shortened)).")
                    } else { Text("Up to \(minutes * cap) minutes a day. Stricter starts now. Looser takes 24 hours.") }
                }.font(.subheadline).foregroundStyle(Look.soft)
                if Rules(passMinutes: minutes, dailyCap: cap) != model.engine.rules {
                    Button("Save limits") { model.change(to: Rules(passMinutes: minutes, dailyCap: cap)) }.buttonStyle(MainButton())
                }
            }
            Card {
                Text("Unlock early").font(.system(size: 20, weight: .medium))
                KeyField(text: $pin)
                Button("Open for 15 minutes") { model.unlock(pin: pin); pin = "" }.buttonStyle(QuietButton()).disabled(pin.isEmpty)
                if let ready = model.engine.unlockReadyAt {
                    Button("Use my unlock, ready \(ready.formatted(date: .omitted, time: .shortened))") { model.claimSlowUnlock() }.buttonStyle(QuietButton())
                } else {
                    Button("No key? Wait 24 hours") { model.requestSlowUnlock() }.buttonStyle(QuietButton())
                }
            }
            Card {
                Text("Locked apps").font(.system(size: 20, weight: .medium))
                Text("Add any time. To remove one, type the key above first.").foregroundStyle(Look.soft)
                Button("Change apps") { selection = Shared.selection; picking = true }.buttonStyle(QuietButton())
            }
        }
        .familyActivityPicker(isPresented: $picking, selection: $selection)
        .onChange(of: picking) { _, open in if !open { model.choose(selection, pin: pin); pin = "" } }
        .onAppear { minutes = model.engine.rules.passMinutes; cap = model.engine.rules.dailyCap }
    }
}

struct Dialer: View {
    var label: String
    @Binding var value: Int
    var range: ClosedRange<Int>
    var body: some View {
        HStack(spacing: 14) {
            Text(label)
            Spacer()
            step("minus", -1)
            Text("\(value)").font(.system(size: 30, weight: .light)).monospacedDigit().frame(minWidth: 40)
            step("plus", 1)
        }
    }
    private func step(_ icon: String, _ by: Int) -> some View {
        Button { value = min(max(value + by, range.lowerBound), range.upperBound) } label: {
            Image(systemName: icon).font(.system(size: 15, weight: .medium)).frame(width: 44, height: 44)
                .overlay(Circle().strokeBorder(Look.line)).contentShape(.circle)
        }.accessibilityLabel("\(label) \(icon)")
    }
}
