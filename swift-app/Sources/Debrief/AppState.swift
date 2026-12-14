import Foundation
import ImageIO
import UniformTypeIdentifiers

enum Step: Int, CaseIterable {
    case notes, confirm, review, drafts
    var name: String { ["Add notes", "Match names", "Review people", "Copy follow-ups"][rawValue] }
    var title: String { ["Add your notes", "Match names", "Review people", "Copy your follow-ups"][rawValue] }
}

enum Method: String, CaseIterable, Identifiable {
    case talk, type, photos, transcript
    var id: String { rawValue }
    var title: String {
        switch self {
        case .talk: "Talk it out"
        case .type: "Type them"
        case .photos: "Photos"
        case .transcript: "Transcript"
        }
    }
    var detail: String {
        switch self {
        case .talk: "Speak for 1 to 5 minutes right after the event."
        case .type: "Fastest if you jotted notes on your phone."
        case .photos: "Handwritten notes, business cards, name tags."
        case .transcript: "Paste or record a conversation you were part of."
        }
    }
    var icon: String {
        switch self {
        case .talk: "mic"
        case .type: "keyboard"
        case .photos: "camera"
        case .transcript: "text.quote"
        }
    }
}

struct Photo: Identifiable {
    let id = UUID()
    let jpeg: Data
}

/// Everything the app knows right now. The screens read from here and change it.
@MainActor
final class AppState: ObservableObject {
    // The debrief you're working on
    @Published var step = Step.notes
    @Published var question = 0
    @Published var event = ""
    @Published var method: Method?
    @Published var typedNotes = ""
    @Published var spokenNotes = ""
    @Published var transcript = ""
    @Published var consent = false
    @Published var photos: [Photo] = []
    @Published var attendees = ""
    @Published var attendeePhotos: [Photo] = []

    @Published var contacts: [Contact] = []
    @Published var emailPattern = ""
    @Published var patternFromList = false
    @Published var drafts: [UUID: Draft] = [:]          // by contact id
    @Published var lookups: [UUID: ProfileSearch] = [:]  // by contact id
    @Published var searching: Set<UUID> = []

    // Saved on this device
    @Published private(set) var saved: [SavedContact] = []
    @Published var studentName = UserDefaults.standard.string(forKey: "studentName") ?? "" {
        didSet { UserDefaults.standard.set(studentName, forKey: "studentName") }
    }
    @Published var blurb = UserDefaults.standard.string(forKey: "blurb") ?? "" {
        didSet { UserDefaults.standard.set(blurb, forKey: "blurb") }
    }

    // Messages
    @Published var busy: String?
    @Published var problem: String?
    @Published var hasKey = false
    private var firm = ""
    private let file: URL
    private var canSave = true

    init(file: URL = Tracker.file) {
        self.file = file
        do { saved = Tracker.sorted(try Tracker.load(from: file)) } catch {
            canSave = false  // don't write over a file we couldn't read
            problem = "Couldn't open your saved contacts, so new ones won't be saved. (\(error.localizedDescription))"
        }
    }

    // MARK: My contacts

    func setSaved(_ rows: [SavedContact]) {
        saved = Tracker.sorted(rows)
        guard canSave else { return }
        do { try Tracker.save(saved, to: file) } catch { problem = "Couldn't save your contacts: \(error.localizedDescription)" }
    }

    static func sample(_ name: String) -> String {
        guard let url = Bundle.main.url(forResource: name, withExtension: nil) else { return "" }
        return (try? String(contentsOf: url, encoding: .utf8)) ?? ""
    }

    // MARK: The debrief

    var notesSummary: String {
        var parts: [String] = []
        if !spokenNotes.trimmed.isEmpty { parts.append("spoken debrief") }
        if !typedNotes.trimmed.isEmpty { parts.append("typed notes") }
        if !transcript.trimmed.isEmpty { parts.append("transcript") }
        if !photos.isEmpty { parts.append("\(photos.count) photo\(photos.count == 1 ? "" : "s")") }
        return parts.isEmpty ? "Nothing added yet" : parts.joined(separator: ", ")
    }
    var hasNotes: Bool { notesSummary != "Nothing added yet" }

    func startOver() {
        step = .notes; question = 0; event = ""; method = nil
        typedNotes = ""; spokenNotes = ""; transcript = ""; consent = false
        photos = []; attendees = ""; attendeePhotos = []
        contacts = []; emailPattern = ""; patternFromList = false; drafts = [:]; lookups = [:]; firm = ""
    }

    func useSample() {
        startOver()
        event = "Kestrel Partners info session at UNC"
        method = .talk
        spokenNotes = Self.sample("voice_note.txt")
        attendees = Self.sample("attendees.csv")
        question = 3
    }

    /// Runs something slow, showing a message while it works and a plain error if it fails.
    private func run(_ message: String, _ work: () async throws -> Void) async {
        guard busy == nil else { return }
        busy = message
        do { try await work() } catch { problem = error.localizedDescription }
        busy = nil
    }

    /// Returns true if the audio became text.
    func addAudio(_ audio: URL, to method: Method) async -> Bool {
        var worked = false
        await run("Turning audio into text on this device...") {
            let text = try await Transcriber.transcribe(audio, maxMinutes: method == .talk ? 5 : nil)
            if method == .talk { spokenNotes = (spokenNotes + "\n\n" + text).trimmed } else {
                transcript = (transcript + "\n\n" + text).trimmed
                Counts.add("Conversations", 1)
            }
            worked = true
        }
        return worked
    }

    func organize() async {
        guard hasNotes else {
            problem = "Add some notes first: talk, type, add a photo or paste a transcript."
            return
        }
        await run("Reading your notes and sorting out who's who...") {
            var notes = typedNotes.trimmed
            if !spokenNotes.trimmed.isEmpty { notes = (notes + "\n\nMY SPOKEN DEBRIEF:\n" + spokenNotes).trimmed }
            let result = try await Claude.organize(notes: notes, transcript: transcript, photos: photos.map(\.jpeg),
                                                   attendees: attendees, attendeePhotos: attendeePhotos.map(\.jpeg))
            guard !result.contacts.isEmpty else {
                throw Claude.Problem(message: "I couldn't find any people in those notes. Try adding names.")
            }
            contacts = result.contacts
            firm = result.firm
            emailPattern = result.emailPattern
            patternFromList = !result.emailPattern.isEmpty
            drafts = [:]; lookups = [:]
            Counts.add("Note sets", 1)
            Counts.add("Contacts captured", contacts.count)
            step = contacts.contains(where: \.needsAsking) ? .confirm : .review
        }
    }

    /// choices: contact id -> the person picked. Missing = "none of these".
    func confirm(_ choices: [UUID: AttendeeMatch]) {
        for i in contacts.indices where contacts[i].needsAsking {
            if let match = choices[contacts[i].id] {
                // The attendee list is the trusted source for name and title.
                contacts[i].name = match.name
                if !match.title.isEmpty { contacts[i].title = match.title }
                if contacts[i].office.isEmpty { contacts[i].office = match.office }
                if contacts[i].email.isEmpty { contacts[i].email = match.email }
            }
            contacts[i].needsConfirmation = false
        }
        step = .review
    }

    func suggestedEmail(_ c: Contact) -> String {
        let name = splitName(c.name)
        return guessEmail(pattern: emailPattern, first: name.first, last: name.last)
    }

    func writeDrafts() async {
        var cards = contacts
        for i in cards.indices {
            (cards[i].firstName, cards[i].lastName) = splitName(cards[i].name)
            if cards[i].firm.isEmpty { cards[i].firm = firm }
            cards[i].topics = cards[i].topics.map(\.trimmed).filter { !$0.isEmpty }
            cards[i].personalDetails = cards[i].personalDetails.map(\.trimmed).filter { !$0.isEmpty }
            cards[i].email = cards[i].email.trimmed

            let guess = suggestedEmail(cards[i])
            // Still the address we guessed last time? Then it's still only a guess.
            let untouchedGuess = !cards[i].email.isEmpty && cards[i].email == cards[i].guessedEmail
            if cards[i].email.isEmpty || (untouchedGuess && !guess.isEmpty) {
                cards[i].email = guess
                cards[i].guessedEmail = guess
                cards[i].emailStatus = guess.isEmpty ? "unknown" : "UNVERIFIED guess, double check"
            } else {
                cards[i].emailStatus = untouchedGuess ? "UNVERIFIED guess, double check" : "from notes / attendee list"
            }
        }
        await run("Writing your follow-ups...") {
            let written = try await Claude.draft(contacts: cards, studentName: studentName, blurb: blurb, event: event)
            var byContact: [UUID: Draft] = [:]
            for draft in written where cards.indices.contains(draft.contactNumber - 1) {
                byContact[cards[draft.contactNumber - 1].id] = draft
            }
            contacts = cards
            drafts = byContact
            Counts.add("Drafts written", byContact.count)
            setSaved(Tracker.merge(cards.map(row), into: saved))
            step = .drafts
        }
    }

    private func row(_ c: Contact) -> SavedContact {
        SavedContact(c, details: drafts[c.id]?.detailsUsed ?? [], event: event)
    }

    func lookUp(_ c: Contact) async {
        guard !searching.contains(c.id) else { return }
        searching.insert(c.id)
        do { lookups[c.id] = try await Claude.findProfiles(c, event: event, pattern: emailPattern) } catch {
            problem = "Couldn't search for \(c.name): \(error.localizedDescription)"
        }
        searching.remove(c.id)
    }

    func useEmail(_ address: String, for c: Contact) {
        guard let i = contacts.firstIndex(where: { $0.id == c.id }) else { return }
        contacts[i].email = address
        contacts[i].guessedEmail = address
        contacts[i].emailStatus = "UNVERIFIED (found with web search)"
        setSaved(Tracker.merge([row(contacts[i])], into: saved))
    }

    // MARK: Files you pick

    /// Phone photos are huge: shrink to what Claude needs, and fix sideways ones.
    nonisolated static func shrink(_ data: Data) -> Data? {
        let options: [CFString: Any] = [kCGImageSourceCreateThumbnailFromImageAlways: true,
                                        kCGImageSourceCreateThumbnailWithTransform: true,
                                        kCGImageSourceThumbnailMaxPixelSize: 1568]
        guard let source = CGImageSourceCreateWithData(data as CFData, nil),
              let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options as CFDictionary) else { return nil }
        let output = NSMutableData()
        guard let writer = CGImageDestinationCreateWithData(output, UTType.jpeg.identifier as CFString, 1, nil) else { return nil }
        CGImageDestinationAddImage(writer, image, [kCGImageDestinationLossyCompressionQuality: 0.85] as CFDictionary)
        return CGImageDestinationFinalize(writer) ? output as Data : nil
    }

    static func read(_ url: URL) throws -> Data {
        let allowed = url.startAccessingSecurityScopedResource()
        defer { if allowed { url.stopAccessingSecurityScopedResource() } }
        return try Data(contentsOf: url)
    }

    func loadPhotos(_ result: Result<[URL], Error>) -> [Photo] {
        do {
            return try result.get().compactMap { url in
                guard let jpeg = Self.shrink(try Self.read(url)) else {
                    problem = "Couldn't open \(url.lastPathComponent). Try a JPG or PNG."
                    return nil
                }
                return Photo(jpeg: jpeg)
            }
        } catch {
            problem = error.localizedDescription
            return []
        }
    }
}

/// Simple totals for your resume. Numbers only, kept on this device.
enum Counts {
    static let names = ["Note sets", "Contacts captured", "Drafts written", "Conversations"]
    static func get(_ name: String) -> Int { UserDefaults.standard.integer(forKey: "count " + name) }
    static func add(_ name: String, _ amount: Int) { UserDefaults.standard.set(get(name) + amount, forKey: "count " + name) }
}
