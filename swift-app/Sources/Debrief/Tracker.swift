import Foundation

/// One row of "My contacts". Uses the same columns as the web version's CSV,
/// so you can move contacts between the two.
struct SavedContact: Identifiable, Equatable {
    static let columns = ["Company", "Name", "Title", "Office", "Details referenced in email",
                          "Follow-up requested", "Email", "Email status", "Event", "Date met",
                          "Topics discussed", "Personal details"]
    let id = UUID()
    var values: [String: String]

    subscript(column: String) -> String { values[column] ?? "" }
    var key: String { (self["Name"].trimmed + "|" + self["Company"].trimmed).lowercased() }
    var company: String { self["Company"].trimmed.isEmpty ? "Unknown company" : self["Company"].trimmed }

    /// Short bullets worth remembering.
    var quickNotes: [String] {
        (self["Topics discussed"] + ";" + self["Personal details"])
            .split(separator: ";").map { String($0).trimmed }.filter { !$0.isEmpty }
    }

    init(values: [String: String]) { self.values = values }

    init(_ c: Contact, details: [String], event: String) {
        let today = Date.now.formatted(.iso8601.year().month().day())
        values = ["Company": c.firm, "Name": c.name, "Title": c.title, "Office": c.office,
                  "Details referenced in email": details.joined(separator: "; "),
                  "Follow-up requested": c.followUp, "Email": c.email, "Email status": c.emailStatus,
                  "Event": event, "Date met": today, "Topics discussed": c.topics.joined(separator: "; "),
                  "Personal details": c.personalDetails.joined(separator: "; ")]
    }
}

enum Tracker {
    // Most senior first. "managing director" must be checked before plain "director".
    static let seniority: [[String]] = [
        ["chairman", "ceo", "head of", "partner", "founder"], ["managing director", "md"],
        ["executive director", "senior vice president", "svp", "director", "principal"],
        ["vice president", "vp"], ["associate"], ["analyst"], ["intern", "summer"],
        ["recruit", "human resources", "hr", "talent", "campus"],
    ]

    static func rank(_ title: String) -> Int {
        let words = title.lowercased().replacingOccurrences(of: ",", with: " ").replacingOccurrences(of: "-", with: " ")
        return seniority.firstIndex { group in
            group.contains { " \(words) ".contains(" \($0) ") || ($0.count > 3 && words.contains($0)) }
        } ?? seniority.count
    }

    /// Company A to Z (blank last), then most senior first, then name.
    static func sorted(_ rows: [SavedContact]) -> [SavedContact] {
        rows.sorted { a, b in
            func order(_ r: SavedContact) -> (Int, String, Int, String) {
                let company = r["Company"].trimmed.lowercased()
                return (company.isEmpty ? 1 : 0, company, rank(r["Title"]), r["Name"].lowercased())
            }
            return order(a) < order(b)
        }
    }

    /// Add rows. Same name + company = update that person instead of adding a copy.
    static func merge(_ new: [SavedContact], into old: [SavedContact]) -> [SavedContact] {
        var rows = old
        for row in new {
            if let i = rows.firstIndex(where: { $0.key == row.key }) { rows[i] = row } else { rows.append(row) }
        }
        return sorted(rows)
    }

    // MARK: CSV

    static func toCSV(_ rows: [SavedContact]) -> String {
        func cell(_ s: String) -> String {
            s.contains(where: { ",\"\n\r\r\n".contains($0) }) ? "\"" + s.replacingOccurrences(of: "\"", with: "\"\"") + "\"" : s
        }
        let lines = sorted(rows).map { row in SavedContact.columns.map { cell(row[$0]) } }
        return ([SavedContact.columns] + lines).map { $0.joined(separator: ",") }.joined(separator: "\r\n") + "\r\n"
    }

    static func fromCSV(_ text: String) -> [SavedContact] {
        let table = parse(text)
        guard let header = table.first, header.contains("Name") else { return [] }
        return table.dropFirst().map { line in
            SavedContact(values: Dictionary(zip(header, line), uniquingKeysWith: { first, _ in first }))
        }.filter { !$0["Name"].isEmpty || !$0["Company"].isEmpty }
    }

    /// Splits CSV text into cells. Quoted cells may contain commas and line breaks.
    static func parse(_ text: String) -> [[String]] {
        var rows: [[String]] = [], row: [String] = [], cell = "", quoted = false
        var text = text.replacingOccurrences(of: "\r\n", with: "\n")
        if text.hasPrefix("\u{FEFF}") { text.removeFirst() }  // Excel adds this invisible mark
        let letters = Array(text)
        var i = 0
        while i < letters.count {
            let ch = letters[i]
            if quoted {
                if ch == "\"" {
                    if i + 1 < letters.count, letters[i + 1] == "\"" { cell.append("\""); i += 1 } else { quoted = false }
                } else { cell.append(ch) }
            } else if ch == "\"" { quoted = true
            } else if ch == "," { row.append(cell); cell = ""
            } else if ch == "\n" { row.append(cell); rows.append(row); row = []; cell = ""
            } else { cell.append(ch) }
            i += 1
        }
        if !cell.isEmpty || !row.isEmpty { row.append(cell); rows.append(row) }
        return rows
    }

    // MARK: The file on this device

    static var file: URL {
        URL.applicationSupportDirectory.appending(path: "Debrief/my_contacts.csv")
    }

    static func load(from file: URL = file) throws -> [SavedContact] {
        guard FileManager.default.fileExists(atPath: file.path) else { return [] }
        return fromCSV(try String(contentsOf: file, encoding: .utf8))
    }

    static func save(_ rows: [SavedContact], to file: URL = file) throws {
        try FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try toCSV(rows).write(to: file, atomically: true, encoding: .utf8)
    }
}
