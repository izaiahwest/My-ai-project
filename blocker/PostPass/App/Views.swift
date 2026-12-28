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
        NavigationStack {
            Form {
                Section("1. Let Post Pass lock apps") {
                    Button(model.authorized ? "Done" : "Allow") { Task { await model.authorize() } }
                        .disabled(model.authorized)
                }
                Section {
                    Button(model.hasApps ? "Change apps" : "Choose TikTok") { picking = true }
                        .disabled(!model.authorized)
                } header: { Text("2. Pick what to lock") } footer: {
                    Text("Pick TikTok, plus any other app you scroll.")
                }
                Section {
                    SecureField("6-digit key", text: $pin).keyboardType(.numberPad)
                    Button("Save key") { model.setKey(pin); pin = "" }
                        .disabled(!model.hasApps || pin.count != 6 || !pin.allSatisfy(\.isNumber))
                } header: { Text("3. Hand the phone to someone you trust") } footer: {
                    Text("They choose the key and don't tell you. It opens TikTok early.")
                }
            }
            .navigationTitle("Set up Post Pass")
            .familyActivityPicker(isPresented: $picking, selection: $selection)
            .onChange(of: picking) { _, open in if !open { model.choose(selection) } }
        }
    }
}

struct HomeView: View {
    var body: some View {
        TabView {
            PassView().tabItem { Label("Post", systemImage: "paperplane.fill") }
            BriefView().tabItem { Label("Brief", systemImage: "list.bullet") }
            RulesView().tabItem { Label("Rules", systemImage: "lock.fill") }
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
            VStack(spacing: 24) {
                Spacer()
                Image(systemName: open ? "lock.open.fill" : "lock.fill").font(.system(size: 64))
                if open, let end = model.engine.openUntil {
                    Text(timerInterval: context.date...max(end, context.date), countsDown: true)
                        .font(.system(size: 56, weight: .bold)).monospacedDigit()
                    Text("Post it and get out.")
                    Button("I posted, lock it") { model.finishPass() }.buttonStyle(.borderedProminent)
                } else {
                    Text("TikTok is locked").font(.title.bold())
                    Text("\(model.engine.passesLeft(now: context.date)) passes left today").foregroundStyle(.secondary)
                    PhotosPicker(selection: $item, matching: .videos, preferredItemEncoding: .current) {
                        Text(loading ? "Checking video…" : "Pick your finished video").bold().padding(8)
                    }
                    .buttonStyle(.borderedProminent).disabled(loading)
                }
                Spacer()
            }
            .frame(maxWidth: .infinity).padding()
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
        NavigationStack {
            List {
                if let brief, !brief.items.isEmpty {
                    ForEach(brief.items) { item in
                        VStack(alignment: .leading, spacing: 6) {
                            Text(item.product).font(.headline)
                            Text("“\(item.hook)”")
                            Text(item.whyItWorks).foregroundStyle(.secondary)
                            Text("Film this: \(item.filmThis)").bold()
                        }.padding(.vertical, 4)
                    }
                    Text("That's it. Go film.").foregroundStyle(.secondary)
                } else {
                    Text("No brief yet.").foregroundStyle(.secondary)
                }
            }.navigationTitle("Trend Brief")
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
        NavigationStack {
            Form {
                Section {
                    Stepper("\(minutes) min per pass", value: $minutes, in: 1...15)
                    Stepper("\(cap) passes a day", value: $cap, in: 1...30)
                    Button("Save") { model.change(to: Rules(passMinutes: minutes, dailyCap: cap)) }
                } header: { Text("Limits") } footer: {
                    if let at = model.engine.pendingRulesAt {
                        Text("Looser limits start \(at.formatted(date: .abbreviated, time: .shortened)).")
                    } else {
                        Text("At most \(minutes * cap) min of passes a day. Stricter starts now. Looser takes 24 hours.")
                    }
                }
                Section {
                    SecureField("Key", text: $pin).keyboardType(.numberPad)
                    Button("Open for 15 min") { model.unlock(pin: pin); pin = "" }.disabled(pin.isEmpty)
                    if let ready = model.engine.unlockReadyAt {
                        Button("Use my unlock (ready \(ready.formatted(date: .abbreviated, time: .shortened)))") { model.claimSlowUnlock() }
                    } else {
                        Button("No key? Wait 24 hours") { model.requestSlowUnlock() }
                    }
                } header: { Text("Unlock early") }
                Section {
                    Button("Change locked apps") { selection = Shared.selection; picking = true }
                } footer: { Text("Adding is free. To remove one, type the key above first.") }
            }
            .navigationTitle("Rules")
            .familyActivityPicker(isPresented: $picking, selection: $selection)
            .onChange(of: picking) { _, open in if !open { model.choose(selection, pin: pin); pin = "" } }
            .onAppear { minutes = model.engine.rules.passMinutes; cap = model.engine.rules.dailyCap }
        }
    }
}
