import SwiftUI

// The look: navy + sky blue on white, same colors as the web version.
extension Color {
    static let navy = Color(red: 0.075, green: 0.161, blue: 0.294)
    static let sky = Color(red: 0.294, green: 0.612, blue: 0.827)
    static let ink = Color(red: 0.133, green: 0.133, blue: 0.133)
    static let muted = Color(red: 0.373, green: 0.4, blue: 0.439)
    static let line = Color(red: 0.855, green: 0.867, blue: 0.882)
    static let field = Color(red: 0.957, green: 0.961, blue: 0.969)
    static let link = Color(red: 0.169, green: 0.424, blue: 0.69)
    static let caution = Color(red: 0.55, green: 0.36, blue: 0.0)
}

struct MainButton: ButtonStyle {
    @Environment(\.isEnabled) var isEnabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.body.weight(.medium)).foregroundStyle(.white)
            .padding(.horizontal, 20).padding(.vertical, 10)
            .background(Color.navy.opacity(isEnabled ? (configuration.isPressed ? 0.8 : 1) : 0.35), in: .rect(cornerRadius: 8))
            .contentShape(.rect)
    }
}

struct QuietButton: ButtonStyle {
    @Environment(\.isEnabled) var isEnabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.body.weight(.medium)).foregroundStyle(Color.navy)
            .padding(.horizontal, 14).padding(.vertical, 8)
            .background(configuration.isPressed ? Color.field : .white, in: .rect(cornerRadius: 8))
            .overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.line))
            .opacity(isEnabled ? 1 : 0.45).contentShape(.rect)
    }
}

struct TextLink: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.foregroundStyle(configuration.isPressed ? Color.navy : .link).underline().contentShape(.rect)
    }
}

extension View {
    func card(selected: Bool = false) -> some View {
        padding(20).frame(maxWidth: .infinity, alignment: .leading)
            .background(.white, in: .rect(cornerRadius: 12))
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(selected ? Color.navy : .line, lineWidth: selected ? 2 : 1))
    }

    /// The gray box around text fields.
    func fieldBox() -> some View {
        textFieldStyle(.plain).padding(10).background(Color.field, in: .rect(cornerRadius: 8))
            .overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.line))
    }
}

/// A text box with a label above it.
struct Field: View {
    let label: String
    @Binding var text: String
    var hint = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(label).font(.callout).foregroundStyle(Color.muted)
            TextField(label, text: $text, prompt: Text(hint)).labelsHidden().fieldBox()
        }
    }
}

/// A box for longer text.
struct BigField: View {
    let label: String
    @Binding var text: String
    var hint = ""
    var height: CGFloat = 160

    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            Text(label).font(.callout).foregroundStyle(Color.muted)
            ZStack(alignment: .topLeading) {
                TextEditor(text: $text).font(.body).scrollContentBackground(.hidden).accessibilityLabel(label)
                if text.isEmpty {
                    Text(hint).foregroundStyle(Color.muted.opacity(0.7)).padding(.leading, 5).allowsHitTesting(false)
                }
            }
            .frame(height: height).fieldBox()
        }
    }
}

/// Finished text with a Copy button.
struct CopyBox: View {
    let text: String
    @State private var copied = false

    var body: some View {
        HStack(alignment: .top) {
            Text(text).textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading)
            Button(copied ? "Copied" : "Copy", systemImage: copied ? "checkmark" : "doc.on.doc") {
                #if os(iOS)
                UIPasteboard.general.string = text
                #else
                NSPasteboard.general.clearContents()
                NSPasteboard.general.setString(text, forType: .string)
                #endif
                copied = true
                Task { try? await Task.sleep(for: .seconds(1.5)); copied = false }
            }
            .buttonStyle(.plain).font(.callout).foregroundStyle(Color.link)
        }
        .padding(12).overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.line))
    }
}

/// 1 Add notes > 2 Match names > 3 Review people > 4 Copy follow-ups
struct StepTracker: View {
    let current: Step
    var body: some View {
        HStack(spacing: 10) {
            ForEach(Step.allCases, id: \.self) { step in
                let done = step.rawValue < current.rawValue, now = step == current
                ZStack {
                    Circle().fill(done ? Color.navy : .white)
                    Circle().stroke(done ? Color.navy : now ? .ink : .line, lineWidth: 1.5)
                    if done { Image(systemName: "checkmark").font(.caption2.bold()).foregroundStyle(.white) } else {
                        Text("\(step.rawValue + 1)").font(.caption.weight(.medium)).foregroundStyle(now ? Color.ink : .muted)
                    }
                }
                .frame(width: 24, height: 24)
                #if os(iOS)
                if now { Text(step.name).font(.callout.weight(.medium)).fixedSize() }  // phones: only the current name fits
                #else
                Text(step.name).font(.callout.weight(now ? .medium : .regular)).foregroundStyle(done || now ? Color.ink : .muted).fixedSize()
                #endif
                if step != .drafts { Rectangle().fill(done ? Color.navy : .line).frame(height: 1) }
            }
        }
        .accessibilityElement().accessibilityLabel("Step \(current.rawValue + 1) of 4, \(current.name)")
    }
}

/// The scrolling, centered page every screen sits in.
struct Page<Content: View>: View {
    let title: String
    @ViewBuilder var content: Content
    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Text(title).font(.system(size: 30, weight: .medium)).accessibilityAddTraits(.isHeader)
                content
            }
            .frame(maxWidth: 800, alignment: .leading).padding(.horizontal, 28).padding(.vertical, 32).frame(maxWidth: .infinity)
        }
        .background(.white)
    }
}
