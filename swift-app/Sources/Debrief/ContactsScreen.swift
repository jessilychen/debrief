import SwiftUI
import UniformTypeIdentifiers

/// Lets the system "Save as..." window write our CSV.
struct CSVFile: FileDocument {
    static let readableContentTypes = [UTType.commaSeparatedText]
    var text: String
    init(text: String) { self.text = text }
    init(configuration: ReadConfiguration) throws { text = String(decoding: configuration.file.regularFileContents ?? Data(), as: UTF8.self) }
    func fileWrapper(configuration: WriteConfiguration) throws -> FileWrapper { FileWrapper(regularFileWithContents: Data(text.utf8)) }
}

struct ContactsScreen: View {
    @EnvironmentObject var app: AppState
    @State private var search = ""
    @State private var importing = false
    @State private var exporting = false
    @State private var deleting: SavedContact?

    private var shown: [SavedContact] {
        search.isEmpty ? app.saved : app.saved.filter { row in row.values.values.contains { $0.localizedCaseInsensitiveContains(search) } }
    }
    private var sample: [SavedContact] { Tracker.fromCSV(AppState.sample("my_contacts_sample.csv")) }

    var body: some View {
        Page(title: "My contacts") {
            Text("Sorted by company, then most senior first. Saved on this device.").foregroundStyle(Color.muted)
            HStack {
                TextField("Search", text: $search, prompt: Text("Search names, companies, topics")).fieldBox()
                Button("Import CSV") { importing = true }.buttonStyle(QuietButton())
                Button("Export CSV") { exporting = true }.buttonStyle(QuietButton()).disabled(app.saved.isEmpty)
            }
            sampleButton
            if app.saved.isEmpty {
                Text("No contacts yet. Finish a debrief and everyone you met shows up here.").card()
            } else if shown.isEmpty { Text("Nobody matches \"\(search)\".").foregroundStyle(Color.muted) }

            let companies = Dictionary(grouping: shown, by: { $0.company.lowercased() })
            ForEach(orderedCompanies, id: \.self) { key in
                Text(companies[key]?.first?.company ?? "").font(.title3.weight(.medium)).padding(.top, 8)
                VStack(spacing: 0) {
                    ForEach(companies[key] ?? []) { row in
                        person(row)
                        if row.id != companies[key]?.last?.id { Divider() }
                    }
                }
                .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.line))
            }
        }
        .fileImporter(isPresented: $importing, allowedContentTypes: [.commaSeparatedText, .plainText]) { result in
            do {
                let rows = Tracker.fromCSV(String(decoding: try AppState.read(result.get()), as: UTF8.self))
                if rows.isEmpty { app.problem = "That file doesn't look like a My contacts CSV." }
                // What's already here wins over the file's copy of the same person.
                else { app.setSaved(Tracker.merge(app.saved, into: Tracker.merge(rows, into: []))) }
            } catch { app.problem = error.localizedDescription }
        }
        .fileExporter(isPresented: $exporting, document: CSVFile(text: Tracker.toCSV(app.saved)),
                      contentType: .commaSeparatedText, defaultFilename: "my_contacts") { result in
            if case .failure(let error) = result { app.problem = error.localizedDescription }
        }
        .confirmationDialog("Delete \(deleting?["Name"] ?? "this contact")?", isPresented: Binding(
            get: { deleting != nil }, set: { if !$0 { deleting = nil } }), presenting: deleting) { row in
            Button("Delete", role: .destructive) { app.setSaved(app.saved.filter { $0.id != row.id }) }
        }
    }

    /// Companies in the order they already appear (A to Z).
    private var orderedCompanies: [String] {
        var seen = Set<String>()
        return shown.map { $0.company.lowercased() }.filter { seen.insert($0).inserted }
    }

    @ViewBuilder private var sampleButton: some View {
        let keys = Set(sample.map(\.key))
        if app.saved.contains(where: { keys.contains($0.key) }) {
            Button("Remove sample contacts") { app.setSaved(app.saved.filter { !keys.contains($0.key) }) }.buttonStyle(TextLink())
        } else if app.saved.isEmpty {
            Button("Show sample contacts (fake people)") { app.setSaved(sample) }.buttonStyle(TextLink())
        }
    }

    private func person(_ row: SavedContact) -> some View {
        HStack(alignment: .top, spacing: 16) {
            VStack(alignment: .leading, spacing: 3) {
                Text(row["Name"].isEmpty ? "Unknown" : row["Name"]).fontWeight(.medium)
                Text([row["Title"], row["Office"]].filter { !$0.isEmpty }.joined(separator: " · ")).font(.callout).foregroundStyle(Color.muted)
                if !row["Email"].isEmpty {
                    Text(row["Email"]).font(.callout).textSelection(.enabled)
                    if row["Email status"].hasPrefix("UNVERIFIED") { Text("Unverified, double check").font(.caption).foregroundStyle(Color.caution) }
                }
                Text([row["Event"], row["Date met"]].filter { !$0.isEmpty }.joined(separator: ", ")).font(.caption).foregroundStyle(Color.muted)
            }
            .frame(maxWidth: 260, alignment: .leading)
            VStack(alignment: .leading, spacing: 3) {
                ForEach(Array(row.quickNotes.enumerated()), id: \.offset) { Text($0.element) }
                if !row["Follow-up requested"].isEmpty { Text("Follow up: \(row["Follow-up requested"])").fontWeight(.medium) }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            Button { deleting = row } label: { Image(systemName: "trash").foregroundStyle(Color.muted) }
                .buttonStyle(.plain).accessibilityLabel("Delete \(row["Name"])")
        }
        .padding(16)
    }
}
