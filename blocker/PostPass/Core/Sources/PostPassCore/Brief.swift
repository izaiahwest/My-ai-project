import Foundation

/// The daily Trend Brief: finite on purpose.
public struct Brief: Codable, Equatable, Sendable {
    public struct Item: Codable, Equatable, Identifiable, Sendable {
        public var id: String
        /// Who, how many views, when. No link on purpose: links open the feed.
        public var source: String
        public var product: String
        public var hook: String
        public var whyItWorks: String
        public var filmThis: String
    }
    public static let maxItems = 10
    public var date: String
    public var items: [Item]

    public static func load(_ data: Data) throws -> Brief {
        var brief = try JSONDecoder().decode(Brief.self, from: data)
        brief.items = Array(brief.items.prefix(maxItems))
        return brief
    }
}
