import SwiftUI

@main
enum Main {
    static func main() {
        #if os(macOS)
        if CommandLine.arguments.contains(where: { $0.hasPrefix("--check") }) { Checks.run(); return }
        #endif
        DebriefApp.main()
    }
}

struct DebriefApp: App {
    @StateObject private var app = AppState()
    var body: some Scene {
        WindowGroup {
            RootView().environmentObject(app)
                #if os(macOS)
                .frame(minWidth: 860, minHeight: 600)
                #endif
        }
        #if os(macOS)
        .defaultSize(width: 1080, height: 780)
        #endif
    }
}

enum Tab: String, CaseIterable {
    case debrief = "New debrief", contacts = "My contacts", settings = "Settings"
    var icon: String { [.debrief: "square.and.pencil", .contacts: "person.2", .settings: "gearshape"][self]! }
}

struct RootView: View {
    @EnvironmentObject var app: AppState
    @State var tab = Tab.debrief

    var body: some View {
        layout
            .foregroundStyle(Color.ink).tint(.navy).preferredColorScheme(.light)
            .onAppear {
                app.hasKey = APIKey.load() != nil
                if !app.hasKey { tab = .settings }  // first launch: the key comes first
            }
            .alert("Something needs attention", isPresented: Binding(get: { app.problem != nil }, set: { if !$0 { app.problem = nil } })) {
                Button("OK") {}
            } message: { Text(app.problem ?? "") }
    }

    #if os(iOS)
    private var layout: some View {
        TabView(selection: $tab) {
            ForEach(Tab.allCases, id: \.self) { item in screen(item).tabItem { Label(item.rawValue, systemImage: item.icon) }.tag(item) }
        }
    }
    #else
    private var layout: some View {
        HStack(spacing: 0) {
            VStack(alignment: .leading, spacing: 4) {
                Text("Debrief").font(.title2.weight(.medium)).padding(.horizontal, 12).padding(.bottom, 10)
                ForEach(Tab.allCases, id: \.self) { item in
                    Button { tab = item } label: {
                        HStack {
                            Label(item.rawValue, systemImage: item.icon)
                            Spacer()
                            if item == .contacts && !app.saved.isEmpty { Text("\(app.saved.count)").monospacedDigit() }
                        }
                        .padding(.horizontal, 12).padding(.vertical, 9)
                        .foregroundStyle(tab == item ? Color.navy : .white)
                        .background(tab == item ? Color.sky : .clear, in: .rect(cornerRadius: 8)).contentShape(.rect)
                    }
                    .buttonStyle(.plain).accessibilityAddTraits(tab == item ? .isSelected : [])
                }
                Spacer()
                Button("Start over") { app.startOver(); tab = .debrief }.buttonStyle(.plain).padding(12).disabled(app.busy != nil)
            }
            .foregroundStyle(.white).padding(.horizontal, 12).padding(.vertical, 24).frame(width: 210).background(Color.navy)
            screen(tab)
        }
    }
    #endif

    @ViewBuilder private func screen(_ tab: Tab) -> some View {
        switch tab {
        case .debrief: DebriefScreen()
        case .contacts: ContactsScreen()
        case .settings: SettingsScreen()
        }
    }
}

struct DebriefScreen: View {
    @EnvironmentObject var app: AppState
    var body: some View {
        Page(title: app.step.title) {
            StepTracker(current: app.step)
            Group {
                switch app.step {
                case .notes: NotesScreen()
                case .confirm: ConfirmScreen()
                case .review: ReviewScreen()
                case .drafts: DraftsScreen()
                }
            }
            .disabled(app.busy != nil)
        }
        .id(app.step)  // start each step at the top of the page
        .overlay(alignment: .bottom) {
            if let busy = app.busy {
                HStack(spacing: 12) { ProgressView().controlSize(.small).tint(.white); Text(busy) }
                    .foregroundStyle(.white).padding(.horizontal, 20).padding(.vertical, 14)
                    .background(Color.navy, in: .rect(cornerRadius: 12)).padding(24)
                    .environment(\.colorScheme, .dark)
            }
        }
    }
}

struct SettingsScreen: View {
    @EnvironmentObject var app: AppState
    @State private var key = ""

    var body: some View {
        Page(title: "Settings") {
            VStack(alignment: .leading, spacing: 12) {
                Text("Anthropic API key").font(.title3.weight(.medium))
                Text("Debrief uses your key to reach Claude. It's kept in this device's Keychain and sent only to Anthropic.").foregroundStyle(Color.muted)
                if app.hasKey {
                    HStack {
                        Label("Key saved", systemImage: "checkmark.circle")
                        Button("Remove") { APIKey.delete(); app.hasKey = false }.buttonStyle(TextLink())
                    }
                } else {
                    HStack {
                        SecureField("API key", text: $key, prompt: Text("sk-ant-...")).fieldBox()
                        Button("Save") {
                            app.hasKey = APIKey.save(key)
                            if app.hasKey { key = "" } else { app.problem = "The Keychain wouldn't save the key. Try again." }
                        }
                        .buttonStyle(MainButton()).disabled(key.trimmed.isEmpty)
                    }
                }
            }
            .card()
            VStack(alignment: .leading, spacing: 12) {
                Text("Your totals").font(.title3.weight(.medium))
                ForEach(Counts.names, id: \.self) { name in
                    HStack { Text(name); Spacer(); Text("\(Counts.get(name))").monospacedDigit() }
                }
            }
            .card()
            Text("Your notes and photos go to Claude to be organized. Audio never leaves this device. Contacts are saved only on this device.")
                .font(.callout).foregroundStyle(Color.muted)
        }
    }
}
