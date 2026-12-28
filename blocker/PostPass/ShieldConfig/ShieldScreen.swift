import ManagedSettings
import ManagedSettingsUI
import UIKit

/// What you see when you tap TikTok while it is locked.
final class ShieldScreen: ShieldConfigurationDataSource {
    private let ink = UIColor(red: 0.141, green: 0.063, blue: 0.043, alpha: 1)
    private var screen: ShieldConfiguration {
        ShieldConfiguration(
            backgroundBlurStyle: nil,
            backgroundColor: UIColor(red: 1, green: 0.353, blue: 0.212, alpha: 1),
            title: .init(text: "Got a video to post?", color: ink),
            subtitle: .init(text: "Open Post Pass and pick your new video. No video, no scroll.", color: ink),
            primaryButtonLabel: .init(text: "Close", color: .white),
            primaryButtonBackgroundColor: ink
        )
    }
    override func configuration(shielding application: Application) -> ShieldConfiguration { screen }
    override func configuration(shielding application: Application, in category: ActivityCategory) -> ShieldConfiguration { screen }
    override func configuration(shielding webDomain: WebDomain) -> ShieldConfiguration { screen }
    override func configuration(shielding webDomain: WebDomain, in category: ActivityCategory) -> ShieldConfiguration { screen }
}
