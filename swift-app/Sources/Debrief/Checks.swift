#if os(macOS)
import SwiftUI

/// Quick self-tests, run from the Terminal (see build.sh):
///   --check                 tests the plain Swift parts (free)
///   --check-live            also runs the fake sample notes through Claude (costs a few cents)
///   --check-audio FILE      turns an audio file into text
///   --check-screens FOLDER  saves a picture of each screen
@MainActor
enum Checks {
    private static var failures = 0

    private static func expect(_ name: String, _ ok: Bool) {
        print(ok ? "ok    \(name)" : "FAIL  \(name)")
        if !ok { failures += 1 }
    }

    static func run() {
        let args = CommandLine.arguments
        Task {
            if let i = args.firstIndex(of: "--check-audio") {
                do { print(try await Transcriber.transcribe(URL(filePath: args[i + 1]))) } catch { print("FAIL  \(error.localizedDescription)"); exit(1) }
            } else {
                basics()
                if let i = args.firstIndex(of: "--check-screens") { await screens(URL(filePath: args[i + 1])) }
                if args.contains("--check-live") { await live() }
            }
            exit(failures == 0 ? 0 : 1)
        }
        NSApplication.shared.setActivationPolicy(.accessory)
        NSApplication.shared.run()
    }

    private static func testState() -> AppState {
        AppState(file: FileManager.default.temporaryDirectory.appending(path: "debrief-check-\(UUID().uuidString).csv"))
    }

    private static func basics() {
        expect("email first.last", guessEmail(pattern: "first.last@firm.com", first: "Sarah", last: "Lee") == "sarah.lee@firm.com")
        expect("email flast", guessEmail(pattern: "flast@firm.com", first: "Sarah", last: "Lee") == "slee@firm.com")
        expect("email needs last name", guessEmail(pattern: "first.last@firm.com", first: "Sarah", last: "") == "")
        expect("email unknown pattern", guessEmail(pattern: "x9@firm.com", first: "Sarah", last: "Lee") == "")

        let long = fitLinkedIn(String(repeating: "word ", count: 80))
        expect("LinkedIn note fits", long.count <= 200 && long.hasSuffix("."))
        let sentence = String(repeating: "a", count: 90) + ". "
        expect("LinkedIn cut at sentence", fitLinkedIn(sentence + sentence + sentence).count == 183)

        expect("seniority", Tracker.rank("Managing Director") < Tracker.rank("Director")
               && Tracker.rank("VP, Lev Fin") < Tracker.rank("Associate") && Tracker.rank("") == Tracker.seniority.count)
        let sample = Tracker.fromCSV(AppState.sample("my_contacts_sample.csv"))
        expect("sample CSV has 20 people", sample.count == 20)
        let again = Tracker.fromCSV(Tracker.toCSV(sample))
        expect("CSV survives a round trip", again.map(\.values) == Tracker.sorted(sample).map(\.values))
        var tricky = sample[0]; tricky.values["Topics discussed"] = "He said \"hi, there\"\nthen left"
        expect("CSV quotes and line breaks", Tracker.fromCSV(Tracker.toCSV([tricky])).first?.values == tricky.values)
        expect("same person updates", Tracker.merge([tricky], into: sample).count == 20)

        let app = testState()
        app.setSaved(sample)
        expect("bad link rejected", Claude.linkedInSlug("https://evil.com/linkedin.com/in/x") == nil
               && Claude.linkedInSlug("https://www.linkedin.com/in/Sarah-Lee?x=1") == "sarah-lee")
        let found = Claude.checked(ProfileSearch(
            linkedin: [LinkedInOption(url: "linkedin.com/in/a", name: "", headline: "", confidence: 99, reason: ""),
                       LinkedInOption(url: "linkedin.com/in/b", name: "", headline: "", confidence: 99, reason: "")],
            emails: [EmailOption(email: "A@b.com", confidence: 100, reason: ""), EmailOption(email: "nope", confidence: 9, reason: "")]), seen: ["a"])
        expect("confidence caps", found.linkedin.map(\.confidence) == [95, 50] && found.emails.map(\.confidence) == [85])

        expect("speech: new stretch added", Transcriber.join("I met Sarah.", "Then Mike.") == "I met Sarah. Then Mike.")
        expect("speech: repeat replaced", Transcriber.join("I met Sarah", "I met Sarah. Then Mike.") == "I met Sarah. Then Mike.")
        expect("speech: no doubles", Transcriber.join("I met Sarah. Then Mike.", "then Mike") == "I met Sarah. Then Mike.")
    }

    private static func live() async {
        let app = testState()
        app.useSample()
        await app.organize()
        if let problem = app.problem { print("FAIL  \(problem)"); failures += 1; return }
        print(app.contacts.map { "  \($0.name) | \($0.title) | \($0.office) | asks: \($0.needsAsking)" }.joined(separator: "\n"))
        expect("found 5 people", app.contacts.count == 5)
        expect("asks about Mike", app.contacts.contains { $0.name.hasPrefix("Mi") && $0.needsAsking })
        app.confirm(Dictionary(app.contacts.filter(\.needsAsking).map { ($0.id, $0.possibleMatches[0]) }, uniquingKeysWith: { a, _ in a }))
        await app.writeDrafts()
        if let problem = app.problem { print("FAIL  \(problem)"); failures += 1; return }
        expect("a draft for everyone", app.drafts.count == app.contacts.count)
        expect("emails under 120 words", app.drafts.values.allSatisfy { $0.body.split(whereSeparator: \.isWhitespace).count < 120 })
        expect("LinkedIn notes fit", app.drafts.values.allSatisfy { $0.linkedinNote.count <= 200 && !$0.linkedinNote.isEmpty })
        expect("saved to contacts", app.saved.count == 5)
        for c in app.contacts { print("  \(c.name) <\(c.email)> \(c.emailStatus)") }
        if let sarah = app.contacts.first {
            await app.lookUp(sarah)
            expect("web search works", app.lookups[sarah.id] != nil)
            if let problem = app.problem { print("      \(problem)") }
        }
        if let i = CommandLine.arguments.firstIndex(of: "--check-screens") {
            await picture(app, .debrief, "5-drafts", URL(filePath: CommandLine.arguments[i + 1]))
        }
    }

    private static func screens(_ folder: URL) async {
        let app = testState()
        await picture(app, .debrief, "1-event", folder)
        app.question = 1; await picture(app, .debrief, "2-method", folder)
        app.method = .talk; app.question = 2; await picture(app, .debrief, "3-talk", folder)
        app.contacts = [Contact(name: "Mike", title: "Analyst", office: "New York", needsConfirmation: true, possibleMatches: [
            AttendeeMatch(name: "Mike Chen", title: "Analyst", office: "New York"), AttendeeMatch(name: "Michael Torres", title: "Associate", office: "New York")])]
        app.step = .confirm; await picture(app, .debrief, "4-confirm", folder)
        app.emailPattern = "first.last@kestrel.example"; app.contacts[0].name = "Mike Chen"; app.contacts[0].topics = ["M&A hours", "Software deal"]
        app.step = .review; await picture(app, .debrief, "4b-review", folder)
        app.setSaved(Tracker.fromCSV(AppState.sample("my_contacts_sample.csv")))
        await picture(app, .contacts, "6-contacts", folder)
        await picture(app, .settings, "7-settings", folder)
    }

    private static func picture(_ app: AppState, _ tab: Tab, _ name: String, _ folder: URL) async {
        app.hasKey = true
        let view = NSHostingView(rootView: RootView(tab: tab).environmentObject(app).frame(width: 1080, height: 780))
        let window = NSWindow(contentRect: NSRect(x: 0, y: 0, width: 1080, height: 780), styleMask: [.borderless], backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        window.contentView = view
        try? await Task.sleep(for: .milliseconds(600))
        guard let image = view.bitmapImageRepForCachingDisplay(in: view.bounds) else { return }
        view.cacheDisplay(in: view.bounds, to: image)
        try? image.representation(using: .png, properties: [:])?.write(to: folder.appending(path: name + ".png"))
        window.close()
    }
}
#endif
