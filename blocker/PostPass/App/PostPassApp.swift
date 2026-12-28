import FamilyControls
import SwiftUI

@main
struct PostPassApp: App {
    @StateObject private var model = Model()
    @Environment(\.scenePhase) private var phase
    var body: some Scene {
        WindowGroup {
            Group {
                if model.ready { HomeView() } else { SetupView() }
            }
            .environmentObject(model)
            .preferredColorScheme(.light)
            .tint(Look.ink)
            .alert("Post Pass", isPresented: Binding(get: { model.message != nil }, set: { if !$0 { model.message = nil } })) {
                Button("OK") {}
            } message: { Text(model.message ?? "") }
        }
        .onChange(of: phase) { _, new in if new == .active { model.refresh() } }
    }
}
