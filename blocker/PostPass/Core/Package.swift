// swift-tools-version:5.9
import PackageDescription
let package = Package(
    name: "PostPassCore",
    platforms: [.iOS(.v17), .macOS(.v14)],
    products: [.library(name: "PostPassCore", targets: ["PostPassCore"])],
    targets: [
        .target(name: "PostPassCore"),
        .testTarget(name: "PostPassCoreTests", dependencies: ["PostPassCore"]),
    ]
)
