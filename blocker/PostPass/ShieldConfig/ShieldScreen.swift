import ManagedSettings
import ManagedSettingsUI
import UIKit

/// What you see when you tap TikTok while it is locked.
final class ShieldScreen: ShieldConfigurationDataSource {
    private var screen: ShieldConfiguration {
        ShieldConfiguration(
            backgroundColor: .black,
            title: .init(text: "Got a video to post?", color: .white),
            subtitle: .init(text: "Open Post Pass and pick your finished video. No video, no scroll.", color: .lightGray),
            primaryButtonLabel: .init(text: "Close", color: .black),
            primaryButtonBackgroundColor: .white
        )
    }
    override func configuration(shielding application: Application) -> ShieldConfiguration { screen }
    override func configuration(shielding application: Application, in category: ActivityCategory) -> ShieldConfiguration { screen }
    override func configuration(shielding webDomain: WebDomain) -> ShieldConfiguration { screen }
    override func configuration(shielding webDomain: WebDomain, in category: ActivityCategory) -> ShieldConfiguration { screen }
}
