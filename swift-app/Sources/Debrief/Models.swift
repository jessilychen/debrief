import Foundation

/// Someone on the attendee list who might be the person in your notes.
struct AttendeeMatch: Codable, Hashable {
    var name = ""
    var title = ""
    var office = ""
    var email = ""

    var label: String {
        let details = [title, office].filter { !$0.isEmpty }.joined(separator: ", ")
        return details.isEmpty ? name : "\(name) (\(details))"
    }
}

/// One person you met.
struct Contact: Codable, Identifiable {
    var id = UUID()
    var name = ""
    var firstName = ""
    var lastName = ""
    var title = ""
    var office = ""
    var firm = ""
    var email = ""
    var topics: [String] = []
    var personalDetails: [String] = []
    var followUp = ""
    var needsConfirmation = false
    var possibleMatches: [AttendeeMatch] = []
    var emailStatus = ""
    var guessedEmail = ""

    // Only these come from Claude. The rest are filled in by the app.
    enum CodingKeys: String, CodingKey {
        case name, firstName, lastName, title, office, firm, email, topics
        case personalDetails, followUp, needsConfirmation, possibleMatches
    }

    var needsAsking: Bool { needsConfirmation && !possibleMatches.isEmpty }
    var emailIsUnverified: Bool { emailStatus.hasPrefix("UNVERIFIED") }
    var subtitle: String { [title, office].filter { !$0.isEmpty }.joined(separator: " · ") }
}

struct NotesResult: Codable {
    var contacts: [Contact]
    var firm: String
    var emailPattern: String
}

struct Draft: Codable {
    var contactNumber: Int  // 1 = the first contact we sent
    var subject: String
    var body: String
    var detailsUsed: [String]
    var linkedinNote: String
}

struct DraftsResult: Codable { var drafts: [Draft] }
struct CleanTranscript: Codable { var text: String }

struct LinkedInOption: Codable {
    var url: String
    var name: String
    var headline: String
    var confidence: Int
    var reason: String
    var seenInSearch = false

    enum CodingKeys: String, CodingKey { case url, name, headline, confidence, reason }
}

struct EmailOption: Codable {
    var email: String
    var confidence: Int
    var reason: String
}

struct ProfileSearch: Codable {
    var linkedin: [LinkedInOption]
    var emails: [EmailOption]
}

/// "Mike Chen" -> ("Mike", "Chen"). "Mike" -> ("Mike", "").
func splitName(_ fullName: String) -> (first: String, last: String) {
    let parts = fullName.split(separator: " ").map(String.init)
    guard let first = parts.first else { return ("", "") }
    return (first, parts.count > 1 ? parts.last! : "")
}

/// Fill in a pattern: "first.last@firm.com" -> "sarah.lee@firm.com".
/// Pattern words: first, last, f (first initial), l (last initial). "" = can't guess.
func guessEmail(pattern: String, first: String, last: String) -> String {
    let parts = pattern.trimmed.lowercased().split(separator: "@", maxSplits: 1).map(String.init)
    let first = first.lowercased(), last = last.lowercased()
    guard parts.count == 2, !first.isEmpty, !last.isEmpty else { return "" }

    // Longer words are checked first, so "flast" = f + last.
    let words = [("first", first), ("last", last), ("f", String(first.prefix(1))),
                 ("l", String(last.prefix(1))), (".", "."), ("_", "_"), ("-", "-")]
    var rest = Substring(parts[0])
    var result = ""
    while !rest.isEmpty {
        guard let (word, value) = words.first(where: { rest.hasPrefix($0.0) }) else { return "" }
        result += value
        rest = rest.dropFirst(word.count)
    }
    return "\(result)@\(parts[1])"
}

let linkedInLimit = 200  // LinkedIn's limit for a connection request note

/// Make sure a LinkedIn note is never over the limit: cut at a sentence, or else a word.
func fitLinkedIn(_ note: String) -> String {
    let note = note.split(whereSeparator: \.isWhitespace).joined(separator: " ")
    if note.count <= linkedInLimit { return note }
    let cut = String(note.prefix(linkedInLimit))
    if let last = cut.last, ".!?".contains(last) { return cut }

    let letters = Array(cut)
    if let end = letters.indices.dropLast().last(where: { ".!?".contains(letters[$0]) && letters[$0 + 1] == " " }),
       end >= 60 {
        return String(letters[...end])
    }
    let words = String(cut.prefix(linkedInLimit - 1))
    let wholeWords = words.lastIndex(of: " ").map { String(words[..<$0]) } ?? words
    return wholeWords.trimmingCharacters(in: CharacterSet(charactersIn: ",;: ")) + "."
}

extension String {
    var trimmed: String { trimmingCharacters(in: .whitespacesAndNewlines) }
}
