import CoreText
import SwiftUI

// The look: the same dark "glass" style as the landing page (landing/voice.html).
// Dark navy page with soft sky-blue glows, see-through cards, sky-blue buttons,
// Space Grotesk headings and Inter text (both fonts are in swift-app/Fonts).
extension Color {
    static let page = Color(red: 0.043, green: 0.086, blue: 0.149)      // #0B1626
    static let sidebar = Color(red: 0.039, green: 0.075, blue: 0.129)   // #0A1321
    static let sky = Color(red: 0.294, green: 0.612, blue: 0.827)       // #4B9CD3
    static let link = Color(red: 0.549, green: 0.769, blue: 0.925)      // #8CC4EC light sky
    static let ink = Color.white
    static let soft = Color(red: 0.788, green: 0.839, blue: 0.902)      // #C9D6E6
    static let muted = Color(red: 0.663, green: 0.722, blue: 0.792)     // #A9B8CA
    static let glass = Color.white.opacity(0.07)
    static let line = Color.white.opacity(0.16)
    static let field = Color.white.opacity(0.05)
    static let caution = Color(red: 0.949, green: 0.835, blue: 0.541)   // #F2D58A
}

extension Font {
    /// Headings, like the landing page.
    static func grotesk(_ size: CGFloat) -> Font { .custom("Space Grotesk", size: size).weight(.semibold) }
    /// Everything else.
    static func inter(_ size: CGFloat, _ weight: Font.Weight = .regular) -> Font { .custom("Inter", size: size).weight(weight) }

    /// Load the two font files that come inside the app. Call once at launch.
    static func registerAppFonts() {
        for name in ["SpaceGrotesk", "Inter"] {
            if let url = Bundle.main.url(forResource: name, withExtension: "ttf") {
                CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
            }
        }
    }
}

struct MainButton: ButtonStyle {
    @Environment(\.isEnabled) var isEnabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.inter(15, .semibold)).foregroundStyle(Color.page)
            .padding(.horizontal, 22).padding(.vertical, 12)
            .background(Color.sky.opacity(isEnabled ? 1 : 0.4), in: .rect(cornerRadius: 12))
            .shadow(color: .sky.opacity(isEnabled ? (configuration.isPressed ? 0.5 : 0.35) : 0), radius: 14, y: 8)
            .offset(y: configuration.isPressed ? 0 : -1).contentShape(.rect)
            .animation(.easeOut(duration: 0.2), value: configuration.isPressed)
    }
}

struct QuietButton: ButtonStyle {
    @Environment(\.isEnabled) var isEnabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.inter(14, .medium)).foregroundStyle(.white)
            .padding(.horizontal, 16).padding(.vertical, 9)
            .background(Color.white.opacity(configuration.isPressed ? 0.1 : 0.0001), in: .rect(cornerRadius: 12))
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.white.opacity(0.25)))
            .opacity(isEnabled ? 1 : 0.45).contentShape(.rect)
    }
}

struct TextLink: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.font(.inter(14, .medium)).foregroundStyle(configuration.isPressed ? Color.white : .link).contentShape(.rect)
    }
}

extension View {
    /// A see-through glass card. selected = the sky-blue edge and glow.
    func card(selected: Bool = false) -> some View {
        padding(22).frame(maxWidth: .infinity, alignment: .leading)
            .background(Color.glass, in: .rect(cornerRadius: 20))
            .overlay(RoundedRectangle(cornerRadius: 20).stroke(selected ? Color.sky.opacity(0.7) : .line))
            .shadow(color: selected ? .sky.opacity(0.18) : .black.opacity(0.28), radius: selected ? 24 : 20, y: 12)
    }

    /// The box around text fields.
    func fieldBox() -> some View {
        textFieldStyle(.plain).padding(11).background(Color.field, in: .rect(cornerRadius: 10))
            .overlay(RoundedRectangle(cornerRadius: 10).stroke(Color.white.opacity(0.12)))
    }
}

/// A text box with a label above it.
struct Field: View {
    let label: String
    @Binding var text: String
    var hint = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            Text(label).font(.inter(13)).foregroundStyle(Color.muted)
            TextField(label, text: $text, prompt: Text(hint).foregroundStyle(Color.muted.opacity(0.7))).labelsHidden().fieldBox()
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
        VStack(alignment: .leading, spacing: 6) {
            Text(label).font(.inter(13)).foregroundStyle(Color.muted)
            ZStack(alignment: .topLeading) {
                TextEditor(text: $text).font(.inter(14)).scrollContentBackground(.hidden).accessibilityLabel(label)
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
            Text(text).foregroundStyle(Color(red: 0.89, green: 0.918, blue: 0.953)).lineSpacing(3)
                .textSelection(.enabled).frame(maxWidth: .infinity, alignment: .leading)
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
            .buttonStyle(TextLink())
        }
        .padding(14).background(Color.field, in: .rect(cornerRadius: 12))
        .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.white.opacity(0.12)))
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
                    Circle().fill(now ? Color.sky : done ? Color.sky.opacity(0.25) : .clear)
                    if !now && !done { Circle().stroke(Color.white.opacity(0.25)) }
                    if done { Image(systemName: "checkmark").font(.caption2.bold()).foregroundStyle(Color.link) } else {
                        Text("\(step.rawValue + 1)").font(.grotesk(13)).foregroundStyle(now ? Color.page : .muted)
                    }
                }
                .frame(width: 30, height: 30).shadow(color: now ? .sky.opacity(0.5) : .clear, radius: 9)
                #if os(iOS)
                if now { Text(step.name).font(.inter(14, .semibold)).fixedSize() }  // phones: only the current name fits
                #else
                Text(step.name).font(.inter(14, now ? .semibold : .regular)).foregroundStyle(now ? Color.ink : done ? .soft : .muted).fixedSize()
                #endif
                if step != .drafts { Rectangle().fill(done ? Color.sky.opacity(0.6) : Color.white.opacity(0.14)).frame(height: 1) }
            }
        }
        .accessibilityElement().accessibilityLabel("Step \(current.rawValue + 1) of 4, \(current.name)")
    }
}

/// The dark page with two soft glows, like the landing page.
struct Glows: View {
    var body: some View {
        GeometryReader { size in
            ZStack {
                Color.page
                // Soft light that fades out to nothing at the edges.
                RadialGradient(colors: [.sky.opacity(0.22), .clear], center: .center, startRadius: 0, endRadius: 380)
                    .frame(width: 760, height: 760).position(x: size.size.width - 40, y: 80)
                RadialGradient(colors: [.sky.opacity(0.12), .clear], center: .center, startRadius: 0, endRadius: 320)
                    .frame(width: 640, height: 640).position(x: -60, y: size.size.height - 40)
            }
        }
        .ignoresSafeArea().accessibilityHidden(true)
    }
}

/// The scrolling, centered page every screen sits in.
struct Page<Content: View>: View {
    let title: String
    var badge = ""
    @ViewBuilder var content: Content
    @State private var shown = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                if !badge.isEmpty {
                    Text(badge).font(.inter(13)).foregroundStyle(Color.soft).padding(.horizontal, 14).padding(.vertical, 6)
                        .overlay(Capsule().stroke(Color.white.opacity(0.2)))
                }
                Text(title).font(.grotesk(44)).tracking(-1.2).accessibilityAddTraits(.isHeader)
                content
            }
            .frame(maxWidth: 800, alignment: .leading).padding(.horizontal, 28).padding(.vertical, 36).frame(maxWidth: .infinity)
            // One soft fade-up when a page opens. Nothing else moves on its own.
            .opacity(shown ? 1 : 0).offset(y: shown ? 0 : 14)
            .onAppear { withAnimation(.easeOut(duration: 0.6)) { shown = true } }
        }
        .scrollContentBackground(.hidden).background(Glows())
    }
}
