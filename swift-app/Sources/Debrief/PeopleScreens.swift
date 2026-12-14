import SwiftUI

/// Step 2: "Is 'Mike' Mike Chen or Michael Torres?"
struct ConfirmScreen: View {
    @EnvironmentObject var app: AppState
    @State private var choices: [UUID: AttendeeMatch] = [:]
    @State private var answered: Set<UUID> = []

    private var asking: [Contact] { app.contacts.filter(\.needsAsking) }

    var body: some View {
        Text("These names could be more than one person on the attendee list. Pick the right one.").foregroundStyle(Color.muted)
        ForEach(asking) { contact in
            VStack(alignment: .leading, spacing: 10) {
                Text("Who is \"\([contact.name, contact.title, contact.office].filter { !$0.isEmpty }.joined(separator: ", "))\"?").font(.title3.weight(.medium))
                ForEach(contact.possibleMatches, id: \.self) { match in
                    option(match.label, on: choices[contact.id] == match) { choices[contact.id] = match; answered.insert(contact.id) }
                }
                option("None of these (keep what I wrote)", on: answered.contains(contact.id) && choices[contact.id] == nil) {
                    choices[contact.id] = nil; answered.insert(contact.id)
                }
            }
            .card()
        }
        Button("Confirm") { app.confirm(choices) }.buttonStyle(MainButton()).disabled(answered.count < asking.count)
    }

    private func option(_ label: String, on: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack {
                Image(systemName: on ? "largecircle.fill.circle" : "circle").foregroundStyle(on ? Color.navy : .muted)
                Text(label)
                Spacer()
            }
            .padding(.vertical, 5).contentShape(.rect)
        }
        .buttonStyle(.plain).accessibilityAddTraits(on ? .isSelected : [])
    }
}

/// Step 3: check each card and fill gaps.
struct ReviewScreen: View {
    @EnvironmentObject var app: AppState

    var body: some View {
        Text("Fix or fill in anything you remember. Leave a box blank if you don't know.").foregroundStyle(Color.muted)
        Field(label: "Firm's email pattern", text: $app.emailPattern, hint: "first.last@firm.com")
        Text(app.patternFromList ? "Copied from an email on your attendee list."
             : "Know the firm's format? Type it to get suggested emails. They're always marked unverified.")
            .font(.callout).foregroundStyle(Color.muted)

        ForEach($app.contacts) { $c in
            VStack(alignment: .leading, spacing: 12) {
                HStack {
                    Text(c.name.isEmpty ? "Unknown person" : c.name).font(.title3.weight(.medium))
                    Spacer()
                    Button("Remove") { app.contacts.removeAll { $0.id == c.id } }.buttonStyle(TextLink())
                }
                pair {
                    Field(label: "Full name", text: $c.name)
                    Field(label: "Title", text: $c.title, hint: "Did they mention it?")
                }
                pair {
                    Field(label: "Office", text: $c.office, hint: "Which city?")
                    Field(label: "Email", text: $c.email, hint: "Did they give you one?")
                }
                let guess = app.suggestedEmail(c)
                if c.email.trimmed.isEmpty && !guess.isEmpty {
                    Text("Suggested: \(guess). Unverified, double check before sending.").font(.callout).foregroundStyle(Color.caution)
                }
                Field(label: "What did they ask you to follow up about?", text: $c.followUp)
                pair {
                    BigField(label: "Topics (one per line)", text: lines($c.topics), height: 84)
                    BigField(label: "Personal details (one per line)", text: lines($c.personalDetails), height: 84)
                }
            }
            .card()
        }
        HStack {
            Button("Write emails and LinkedIn notes") { Task { await app.writeDrafts() } }
                .buttonStyle(MainButton()).disabled(app.busy != nil || app.contacts.isEmpty)
            Button("Back to notes") { app.step = .notes }.buttonStyle(QuietButton())
        }
    }

    private func lines(_ list: Binding<[String]>) -> Binding<String> {
        Binding(get: { list.wrappedValue.joined(separator: "\n") }, set: { list.wrappedValue = $0.components(separatedBy: "\n") })
    }

    /// Side by side on a Mac, stacked on a phone.
    private func pair<Content: View>(@ViewBuilder _ content: () -> Content) -> some View {
        #if os(iOS)
        VStack(spacing: 12) { content() }
        #else
        HStack(alignment: .top, spacing: 12) { content() }
        #endif
    }
}

/// Step 4: copy each email and LinkedIn note.
struct DraftsScreen: View {
    @EnvironmentObject var app: AppState

    var body: some View {
        Text("Everyone is saved in My contacts. Send these within 24 hours if you can.").foregroundStyle(Color.muted)
        ForEach(app.contacts.filter { app.drafts[$0.id] != nil }) { contact in
            DraftCard(contact: contact, draft: Binding(
                get: { app.drafts[contact.id] ?? Draft(contactNumber: 0, subject: "", body: "", detailsUsed: [], linkedinNote: "") },
                set: { app.drafts[contact.id] = $0 }))
        }
        HStack {
            Button("New debrief") { app.startOver() }.buttonStyle(MainButton())
            Button("Back to people") { app.step = .review }.buttonStyle(QuietButton())
        }
    }
}

struct DraftCard: View {
    @EnvironmentObject var app: AppState
    @Environment(\.openURL) private var openURL
    let contact: Contact
    @Binding var draft: Draft
    @State private var editing = false

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(alignment: .firstTextBaseline) {
                Text(contact.name.isEmpty ? "Unknown person" : contact.name).font(.title3.weight(.medium))
                Text(contact.subtitle).foregroundStyle(Color.muted)
                Spacer()
                Button(editing ? "Done" : "Edit") { editing.toggle() }.buttonStyle(TextLink())
            }
            if contact.email.isEmpty { Text("No email yet. Search below, or check the event email.").foregroundStyle(Color.muted) } else {
                Text("To: \(contact.email)").textSelection(.enabled)
                if contact.emailIsUnverified {
                    Label("Unverified guess, double check", systemImage: "exclamationmark.triangle").font(.callout).foregroundStyle(Color.caution)
                }
            }

            if editing {
                Field(label: "Subject", text: $draft.subject)
                BigField(label: "Email", text: $draft.body, height: 220)
                BigField(label: "LinkedIn note (\(draft.linkedinNote.count) / \(linkedInLimit))", text: Binding(
                    get: { draft.linkedinNote }, set: { draft.linkedinNote = String($0.prefix(linkedInLimit)) }), height: 80)
            } else {
                Text("Email · \(draft.body.split(whereSeparator: \.isWhitespace).count) words").font(.callout.weight(.medium))
                CopyBox(text: draft.subject)
                CopyBox(text: draft.body)
                if !contact.email.isEmpty { Button("Open in my email app", systemImage: "envelope") { openEmail() }.buttonStyle(QuietButton()) }
                Text("LinkedIn note · \(draft.linkedinNote.count) / \(linkedInLimit) characters").font(.callout.weight(.medium)).padding(.top, 6)
                CopyBox(text: draft.linkedinNote)
            }
            Divider()
            lookup
        }
        .card()
    }

    @ViewBuilder private var lookup: some View {
        if app.searching.contains(contact.id) {
            HStack { ProgressView().controlSize(.small); Text("Searching the web, about 10 to 30 seconds...").foregroundStyle(Color.muted) }
        } else if let found = app.lookups[contact.id] {
            Text("Percentages are Claude's estimate, not a guarantee. Open the profile before you connect.").font(.callout).foregroundStyle(Color.muted)
            Text("LinkedIn").font(.callout.weight(.medium))
            if found.linkedin.isEmpty { Text("No profile found.").foregroundStyle(Color.muted) }
            ForEach(found.linkedin, id: \.url) { option in
                VStack(alignment: .leading, spacing: 2) {
                    // Rebuild the link ourselves so it can only ever go to linkedin.com.
                    if let slug = Claude.linkedInSlug(option.url),
                       let url = URL(string: "https://www.linkedin.com")?.appending(path: "in").appending(path: slug) {
                        Link("\(option.confidence)% · \(option.name)\(option.headline.isEmpty ? "" : " · " + option.headline)", destination: url)
                            .foregroundStyle(Color.link)
                    }
                    Text(verbatim: option.reason + (option.seenInSearch ? "" : " Not seen directly in search results, so check it."))
                        .font(.callout).foregroundStyle(Color.muted)
                }
            }
            Text("Work email guesses (unverified)").font(.callout.weight(.medium)).padding(.top, 4)
            if found.emails.isEmpty { Text("No email format found.").foregroundStyle(Color.muted) }
            ForEach(found.emails, id: \.email) { option in
                HStack {
                    VStack(alignment: .leading, spacing: 2) {
                        Text(verbatim: "\(option.confidence)% · \(option.email)").textSelection(.enabled)
                        Text(verbatim: option.reason).font(.callout).foregroundStyle(Color.muted)
                    }
                    Spacer()
                    Button("Use this email") { app.useEmail(option.email, for: contact) }.buttonStyle(TextLink())
                }
            }
            Button("Search again") { Task { await app.lookUp(contact) } }.buttonStyle(TextLink())
        } else {
            Button("Find their LinkedIn and work email", systemImage: "magnifyingglass") { Task { await app.lookUp(contact) } }.buttonStyle(QuietButton())
        }
    }

    private func openEmail() {
        var link = URLComponents()
        link.scheme = "mailto"
        link.path = contact.email
        link.queryItems = [URLQueryItem(name: "subject", value: draft.subject), URLQueryItem(name: "body", value: draft.body)]
        // Email apps read "+" as a plus sign or a space, so spell it out.
        link.percentEncodedQuery = link.percentEncodedQuery?.replacingOccurrences(of: "+", with: "%2B")
        if let url = link.url { openURL(url) }
    }
}
