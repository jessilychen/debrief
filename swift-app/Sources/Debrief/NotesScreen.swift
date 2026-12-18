import SwiftUI
import UniformTypeIdentifiers

/// Step 1: four short questions, one at a time.
struct NotesScreen: View {
    @EnvironmentObject var app: AppState
    @State private var picking: Picking?
    @State private var showPicker = false

    enum Picking { case photos, attendeePhotos, attendeeFile }

    private let short = ["Event and your name", "How you'll add notes", "Your notes", "Attendee list (optional)"]

    var body: some View {
        ForEach(0..<4, id: \.self) { number in
            if number == app.question {
                VStack(alignment: .leading, spacing: 16) {
                    Text("Question \(number + 1) of 4").font(.inter(13, .medium)).foregroundStyle(Color.link)
                    switch number {
                    case 0: eventQuestion
                    case 1: methodQuestion
                    case 2: notesQuestion
                    default: attendeeQuestion
                    }
                }
                .card(selected: true)
            } else { foldedLine(number) }
        }
        .fileImporter(isPresented: $showPicker, allowedContentTypes: pickerTypes,
                      allowsMultipleSelection: picking != .attendeeFile, onCompletion: picked)
    }

    private func heading(_ text: String) -> some View { Text(text).font(.grotesk(26)).tracking(-0.6) }

    private func foldedLine(_ number: Int) -> some View {
        let done = number < app.question
        return HStack(spacing: 12) {
            ZStack {
                Circle().fill(done ? Color.sky : .clear)
                if done { Image(systemName: "checkmark").font(.caption.bold()).foregroundStyle(Color.page) } else {
                    Circle().stroke(Color.white.opacity(0.25), style: StrokeStyle(lineWidth: 1, dash: [3, 3]))
                    Text("\(number + 1)").font(.inter(13)).foregroundStyle(Color.muted)
                }
            }
            .frame(width: 30, height: 30)
            Text(short[number]).fontWeight(done ? .semibold : .regular).foregroundStyle(done ? Color.ink : .muted)
            if done {
                Text("· " + summary(number)).foregroundStyle(Color.muted).lineLimit(1)
                Spacer()
                Button("Edit") { app.question = number }.buttonStyle(TextLink())
            }
        }
        .opacity(done ? 1 : 0.6)
    }

    private func summary(_ number: Int) -> String {
        switch number {
        case 0:
            let parts = [app.event, app.studentName].filter { !$0.isEmpty }
            return parts.isEmpty ? "Skipped" : parts.joined(separator: " · ")
        case 1: return app.method?.title ?? "Not picked"
        default: return app.notesSummary
        }
    }

    // MARK: The questions

    @ViewBuilder private var eventQuestion: some View {
        heading("Which event was it?")
        Field(label: "Event (goes in every subject line)", text: $app.event, hint: "Jefferies info session at UNC")
        Field(label: "Your name, for the sign-off", text: $app.studentName)
        Field(label: "About you, one line (optional)", text: $app.blurb, hint: "UNC sophomore, interested in IB")
        HStack {
            Button("Try it with sample notes (fake people)") { app.useSample() }.buttonStyle(TextLink())
            Spacer()
            Button("Next") { app.question = 1 }.buttonStyle(MainButton()).keyboardShortcut(.defaultAction)
        }
    }

    @ViewBuilder private var methodQuestion: some View {
        heading("How do you want to add your notes?")
        Text("Pick one. You can add notes another way after.").foregroundStyle(Color.muted)
        LazyVGrid(columns: [GridItem(.adaptive(minimum: 280), spacing: 12)], spacing: 12) {
            ForEach(Method.allCases) { method in
                Button { app.method = method; app.question = 2 } label: {
                    VStack(alignment: .leading, spacing: 6) {
                        Image(systemName: method.icon).font(.system(size: 24)).foregroundStyle(Color.link).frame(height: 30)
                        Text(method.title).font(.grotesk(18)).foregroundStyle(Color.ink)
                        Text(method.detail).font(.inter(14)).foregroundStyle(Color.muted).multilineTextAlignment(.leading)
                    }
                    .frame(minHeight: 92, alignment: .topLeading).card(selected: app.method == method).contentShape(.rect)
                }
                .buttonStyle(.plain)
            }
        }
    }

    @ViewBuilder private var notesQuestion: some View {
        switch app.method ?? .type {
        case .talk:
            heading("Talk it out")
            Text("Who did you meet? Say names, titles, offices, what you talked about, and anything they asked you to do.")
                .foregroundStyle(Color.muted)
            AudioInput(method: .talk, maxMinutes: 5)
            BigField(label: "Your debrief as text (fix any mistakes)", text: $app.spokenNotes,
                     hint: "Talked to Sarah, VP in Charlotte, UNC alum, likes golf...")
        case .type:
            heading("Type your notes")
            BigField(label: "Everything you remember, in any order", text: $app.typedNotes,
                     hint: "Sarah, VP Charlotte, UNC alum, golf, email her re: summer program. Mike, NY analyst, M&A...", height: 220)
        case .photos:
            heading("Add photos of your notes")
            Text("Handwritten notes, business cards or name tags.").foregroundStyle(Color.muted)
            photoRow($app.photos, pick: .photos)
        case .transcript:
            heading("Add a conversation transcript")
            Text("Paste the text of a coffee chat or event conversation, or turn a recording into text.").foregroundStyle(Color.muted)
            Text("Only capture conversations you're part of. On calls with people in other states, or at firms that don't allow recording, ask first.")
                .font(.inter(13)).foregroundStyle(Color.muted)
            Toggle("I'm part of this conversation, or everyone agreed.", isOn: $app.consent)
            AudioInput(method: .transcript, maxMinutes: nil).disabled(!app.consent)
            BigField(label: "Transcript (delete any parts you don't want used)", text: $app.transcript, height: 200)
        }
        Text("Added so far: \(app.notesSummary)").font(.inter(13)).foregroundStyle(Color.muted)
        HStack {
            Button("Add notes another way too") { app.question = 1 }.buttonStyle(TextLink())
            Spacer()
            Button("Next") { app.question = 3 }.buttonStyle(MainButton())
        }
    }

    @ViewBuilder private var attendeeQuestion: some View {
        heading("Who was there? (optional)")
        Text("The event's attendee list helps match names you half remember. You can skip this.").foregroundStyle(Color.muted)
        BigField(label: "Paste the list", text: $app.attendees, height: 120)
        Button("Open a CSV or text file", systemImage: "doc") { pick(.attendeeFile) }.buttonStyle(QuietButton())
        photoRow($app.attendeePhotos, pick: .attendeePhotos, label: "Add screenshots of the list")
        HStack {
            Spacer()
            Button("Organize my notes") { Task { await app.organize() } }.buttonStyle(MainButton()).disabled(app.busy != nil)
        }
    }

    // MARK: Picking files

    private func pick(_ what: Picking) { picking = what; showPicker = true }

    private var pickerTypes: [UTType] {
        picking == .attendeeFile ? [.commaSeparatedText, .plainText] : [.image]
    }

    private func picked(_ result: Result<[URL], Error>) {
        switch picking {
        case .photos: app.photos += app.loadPhotos(result)
        case .attendeePhotos: app.attendeePhotos += app.loadPhotos(result)
        case .attendeeFile:
            do {
                for url in try result.get() {
                    app.attendees = (app.attendees + "\n" + String(decoding: try AppState.read(url), as: UTF8.self)).trimmed
                }
            } catch { app.problem = error.localizedDescription }
        case nil: break
        }
    }

    private func photoRow(_ photos: Binding<[Photo]>, pick what: Picking, label: String = "Add photos") -> some View {
        VStack(alignment: .leading, spacing: 10) {
            Button(label, systemImage: "photo") { pick(what) }.buttonStyle(QuietButton())
            if !photos.wrappedValue.isEmpty {
                HStack {
                    Text("\(photos.wrappedValue.count) added").foregroundStyle(Color.muted)
                    Button("Remove") { photos.wrappedValue = [] }.buttonStyle(TextLink())
                }
            }
        }
    }
}

/// Record or open audio. It's turned into text, then the recording is deleted.
struct AudioInput: View {
    @EnvironmentObject var app: AppState
    @StateObject private var recorder = Recorder()
    @State private var showPicker = false
    @State private var kept: URL?  // audio that couldn't be turned into text yet
    let method: Method
    let maxMinutes: Double?

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack(spacing: 16) {
                Button { toggle() } label: {
                    ZStack {
                        Circle().fill(Color.sky)
                        if recorder.isRecording { RoundedRectangle(cornerRadius: 4).fill(Color.page).frame(width: 18, height: 18) } else {
                            Image(systemName: "mic.fill").font(.title2).foregroundStyle(Color.page)
                        }
                    }
                    .frame(width: 56, height: 56).shadow(color: .sky.opacity(0.45), radius: 14, y: 8)
                }
                .buttonStyle(.plain).accessibilityLabel(recorder.isRecording ? "Stop recording" : "Start recording")
                VStack(alignment: .leading, spacing: 2) {
                    Text(recorder.isRecording ? clock(recorder.seconds) : "Press to record").font(.grotesk(19)).monospacedDigit()
                    Text(maxMinutes == nil ? "Any length" : "1 to 5 minutes. Stops by itself at 5:00").font(.inter(13)).foregroundStyle(Color.muted)
                }
                Spacer(minLength: 12)
                HStack(spacing: 3) {
                    ForEach(recorder.levels.indices, id: \.self) { i in
                        Capsule().fill(LinearGradient(colors: [.link, .sky], startPoint: .top, endPoint: .bottom))
                            .frame(width: 4, height: 6 + 40 * CGFloat(recorder.levels[i])).shadow(color: .sky.opacity(0.45), radius: 6)
                    }
                }
                .frame(height: 48).accessibilityHidden(true)
            }
            .foregroundStyle(.white).card()
            if let kept, app.busy == nil {
                HStack(spacing: 14) {
                    Text("That audio isn't text yet. It's kept until you leave this question.")
                    Button("Try again") { use(kept) }.buttonStyle(TextLink())
                    Button("Delete it") { forget() }.buttonStyle(TextLink())
                }
            }
            HStack {
                Button("Open an audio file", systemImage: "waveform") { showPicker = true }.buttonStyle(QuietButton()).disabled(recorder.isRecording)
                Text("Audio stays on this device and recordings are deleted after.").font(.inter(13)).foregroundStyle(Color.muted)
            }
        }
        .disabled(app.busy != nil)
        .fileImporter(isPresented: $showPicker, allowedContentTypes: [.audio]) { result in
            do {
                // Work on our own copy, so we never delete the original.
                let url = try result.get()
                let copy = FileManager.default.temporaryDirectory.appending(path: UUID().uuidString + "." + url.pathExtension)
                try AppState.read(url).write(to: copy)
                use(copy)
            } catch { app.problem = error.localizedDescription }
        }
        .onDisappear { recorder.stop(); forget() }
    }

    private func toggle() {
        if recorder.isRecording { recorder.stop(); return }
        Task {
            do {
                try await Transcriber.getReady()
                try await recorder.start(maxMinutes: maxMinutes, onFinish: use)
            } catch { app.problem = error.localizedDescription }
        }
    }

    private func use(_ audio: URL) {
        Task {
            if kept != audio { forget() }
            kept = audio
            if await app.addAudio(audio, to: method) { forget() }
        }
    }

    /// Deletes our temporary copy of the audio.
    private func forget() {
        if let kept { try? FileManager.default.removeItem(at: kept) }
        kept = nil
    }

    private func clock(_ seconds: Double) -> String { String(format: "%d:%02d", Int(seconds) / 60, Int(seconds) % 60) }
}
