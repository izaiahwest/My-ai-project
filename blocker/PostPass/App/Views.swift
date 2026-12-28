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
    @State private var days = 30
    @State private var confirming = false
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
                Step(title: "Seal it", detail: "Until this ends, nothing can be loosened. You get \(Engine.maxEmergencies) emergency unlocks.", done: false)
                DaysPicker(days: $days)
                KeyField(text: $pin)
                Text("Optional. Someone you trust types 6 digits and doesn't tell you. Skip it to go without a key.")
                    .font(.subheadline).foregroundStyle(Look.soft)
                Button("Seal for \(days) days") { confirming = true }.buttonStyle(MainButton())
                    .disabled(!model.hasApps || !(pin.isEmpty || (pin.count == 6 && pin.allSatisfy(\.isNumber))))
                    .confirmationDialog("Seal for \(days) days? You can't undo this.", isPresented: $confirming, titleVisibility: .visible) {
                        Button("Seal it", role: .destructive) { model.seal(days: days, pin: pin); pin = "" }
                    }
            }
        }
        .familyActivityPicker(isPresented: $picking, selection: $selection)
        .onChange(of: picking) { _, open in if !open { model.choose(selection) } }
    }
}

struct DaysPicker: View {
    @Binding var days: Int
    var body: some View {
        Picker("Days", selection: $days) { ForEach([7, 30, 90], id: \.self) { Text("\($0) days") } }.pickerStyle(.segmented)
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
                     total: model.engine.openLength)
                Spacer()
                VStack(spacing: 8) {
                    Text(open ? "TikTok is open" : "TikTok is locked").font(.system(size: 30, weight: .light))
                    Text(open ? "Post it, then get out. Locking early saves your minutes."
                         : "A new video opens it for \(model.engine.rules.passMinutes) minutes.\n\(Int(model.engine.secondsLeft(now: context.date) / 60)) minutes left today.")
                        .foregroundStyle(Look.soft).multilineTextAlignment(.center)
                }
                Spacer()
                if open {
                    if let video = model.toPost {
                        // Goes through the share sheet, so TikTok should open on the post screen, not the feed.
                        ShareLink(item: video) { Text("Send to TikTok") }.buttonStyle(MainButton()).padding(.bottom, 12)
                    }
                    Button("I posted, lock it") { model.finishPass() }.buttonStyle(QuietButton())
                } else {
                    if model.engine.canGoBack(now: context.date) {
                        Button("Not done? Go back once") { model.goBack() }.buttonStyle(QuietButton()).padding(.bottom, 12)
                    }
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
                        Text(item.source).font(.subheadline).foregroundStyle(Look.soft)
                        Text("“\(item.hook)”").font(.system(size: 24, weight: .light))
                        Text("\(item.product). \(item.whyItWorks)").foregroundStyle(Look.soft)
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
    @State private var minutes = 2
    @State private var daily = 30
    @State private var days = 30
    @State private var pin = ""
    @State private var picking = false
    @State private var confirmingEmergency = false
    @State private var confirmingSeal = false
    @State private var selection = Shared.selection
    var body: some View {
        let sealed = model.engine.isSealed(now: .now)
        Page(title: "Rules") {
            Card {
                Dialer(label: "Minutes a day", value: $daily, range: 5...120, by: 5)
                Look.line.frame(height: 1)
                Dialer(label: "Minutes a video", value: $minutes, range: 1...15, by: 1)
                Group {
                    if let at = model.engine.pendingRulesAt {
                        Text("Looser limits start \(at.formatted(date: .abbreviated, time: .shortened)).")
                    } else { Text(sealed ? "Sealed. You can only make these stricter." : "Stricter starts now. Looser takes 24 hours.") }
                }.font(.subheadline).foregroundStyle(Look.soft)
                if Rules(passMinutes: minutes, dailyMinutes: daily) != model.engine.rules {
                    Button("Save limits") { model.change(to: Rules(passMinutes: minutes, dailyMinutes: daily)); show() }.buttonStyle(MainButton())
                }
            }
            Card {
                let left = model.engine.emergenciesLeft(now: .now)
                HStack {
                    Text("Emergency unlocks").font(.system(size: 20, weight: .medium))
                    Spacer()
                    ForEach(0..<Engine.maxEmergencies, id: \.self) { i in
                        Circle().fill(i < left ? Look.text : .clear).overlay(Circle().strokeBorder(Look.soft)).frame(width: 12, height: 12)
                    }
                }.accessibilityElement(children: .ignore).accessibilityLabel("\(left) emergency unlocks left")
                Text("Opens TikTok for \(Engine.earlyUnlockMinutes) minutes. A used one takes 30 days to come back.").foregroundStyle(Look.soft)
                Button("Use an emergency unlock") { confirmingEmergency = true }.buttonStyle(QuietButton()).disabled(left == 0)
                    .confirmationDialog("Is this a real emergency? You have \(left) left.", isPresented: $confirmingEmergency, titleVisibility: .visible) {
                        Button("Use one", role: .destructive) { model.useEmergency() }
                    }
            }
            Card {
                Text("Seal").font(.system(size: 20, weight: .medium))
                if let end = model.engine.sealedUntil {
                    Text(sealed ? "Sealed until \(end.formatted(date: .long, time: .shortened))." : "Your seal ended.").foregroundStyle(Look.soft)
                }
                DaysPicker(days: $days)
                Button("Seal for \(days) days from now") { confirmingSeal = true }.buttonStyle(QuietButton())
                    .confirmationDialog("A seal can get longer, never shorter.", isPresented: $confirmingSeal, titleVisibility: .visible) {
                        Button("Seal for \(days) days", role: .destructive) { model.seal(days: days) }
                    }
            }
            if model.engine.hasKey {
                Card {
                    Text("Key holder").font(.system(size: 20, weight: .medium))
                    KeyField(text: $pin)
                    Button("Open for \(Engine.earlyUnlockMinutes) minutes") { model.unlock(pin: pin); pin = "" }.buttonStyle(QuietButton()).disabled(pin.isEmpty)
                }
            }
            Card {
                Text("Lock when I leave").font(.system(size: 20, weight: .medium))
                Text("In Shortcuts: Automation, App, TikTok, Is Closed, Run Immediately. Then add the action “Lock TikTok now”.").foregroundStyle(Look.soft)
            }
            Card {
                Text("Locked apps").font(.system(size: 20, weight: .medium))
                Text(model.engine.hasKey ? "Add any time. Removing one needs the key, typed above." : "Add any time. You can't remove one while sealed.").foregroundStyle(Look.soft)
                Button("Change apps") { selection = Shared.selection; picking = true }.buttonStyle(QuietButton())
            }
        }
        .familyActivityPicker(isPresented: $picking, selection: $selection)
        .onChange(of: picking) { _, open in if !open { model.choose(selection, pin: pin); pin = "" } }
        .onAppear(perform: show)
    }
    private func show() { minutes = model.engine.rules.passMinutes; daily = model.engine.rules.dailyMinutes }
}

struct Dialer: View {
    var label: String
    @Binding var value: Int
    var range: ClosedRange<Int>
    var by: Int
    var body: some View {
        HStack(spacing: 14) {
            Text(label)
            Spacer()
            step("minus", -by)
            Text("\(value)").font(.system(size: 30, weight: .light)).monospacedDigit().frame(minWidth: 40)
            step("plus", by)
        }
    }
    private func step(_ icon: String, _ change: Int) -> some View {
        Button { value = min(max(value + change, range.lowerBound), range.upperBound) } label: {
            Image(systemName: icon).font(.system(size: 15, weight: .medium)).frame(width: 44, height: 44)
                .overlay(Circle().strokeBorder(Look.line)).contentShape(.circle)
        }.accessibilityLabel("\(label) \(icon)")
    }
}
