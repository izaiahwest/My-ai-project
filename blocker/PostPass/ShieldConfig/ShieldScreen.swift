import ManagedSettings
import ManagedSettingsUI
import UIKit

/// What you see when you tap TikTok while it is locked.
final class ShieldScreen: ShieldConfigurationDataSource {
    private let ink = UIColor(red: 0.957, green: 0.949, blue: 0.933, alpha: 1)
    private var screen: ShieldConfiguration {
        ShieldConfiguration(
            backgroundBlurStyle: nil,
            backgroundColor: UIColor(white: 0.03, alpha: 1),
            title: .init(text: "Got a video to post?", color: ink),
            subtitle: .init(text: "Open Post Pass and pick your new video. No video, no scroll.", color: .lightGray),
            primaryButtonLabel: .init(text: "Close", color: .black),
            primaryButtonBackgroundColor: ink
        )
    }
    override func configuration(shielding application: Application) -> ShieldConfiguration { screen }
    override func configuration(shielding application: Application, in category: ActivityCategory) -> ShieldConfiguration { screen }
    override func configuration(shielding webDomain: WebDomain) -> ShieldConfiguration { screen }
    override func configuration(shielding webDomain: WebDomain, in category: ActivityCategory) -> ShieldConfiguration { screen }
}
