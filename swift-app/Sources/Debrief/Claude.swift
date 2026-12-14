import Foundation

/// Everything that talks to Claude lives in this file.
enum Claude {
    static let model = "claude-opus-5-5"

    struct Problem: LocalizedError {
        let message: String
        var errorDescription: String? { message }
    }

    // MARK: The four jobs

    /// Messy notes in, contact cards out.
    static func organize(notes: String, transcript: String, photos: [Data],
                         attendees: String, attendeePhotos: [Data]) async throws -> NotesResult {
        var content: [[String: Any]] = []
        if !notes.trimmed.isEmpty { content.append(text("MY NOTES:\n" + notes)) }
        if !transcript.trimmed.isEmpty {
            content.append(text("RECORDED CONVERSATION TRANSCRIPT:\n" + transcript))
        }
        for photo in photos {
            content.append(text("PHOTO OF MY NOTES / A BUSINESS CARD / A NAME TAG:"))
            content.append(image(photo))
        }
        if !attendees.trimmed.isEmpty { content.append(text("ATTENDEE LIST:\n" + attendees)) }
        for photo in attendeePhotos {
            content.append(text("SCREENSHOT OF THE ATTENDEE LIST:"))
            content.append(image(photo))
        }
        if attendees.trimmed.isEmpty && attendeePhotos.isEmpty {
            content.append(text("(No attendee list was provided.)"))
        }
        return try await ask(content, Prompts.organize, Schemas.notes)
    }

    /// Fix words the speech-to-text misheard.
    static func cleanTranscript(_ raw: String) async throws -> String {
        let result: CleanTranscript = try await ask([text(raw)], Prompts.clean, Schemas.transcript)
        return result.text.trimmed.isEmpty ? raw : result.text.trimmed
    }

    /// Contact cards in, one email + LinkedIn note per person out.
    static func draft(contacts: [Contact], studentName: String, blurb: String, event: String) async throws -> [Draft] {
        var lines = ["Student's name: \(studentName.isEmpty ? "not given (sign off as [Your name])" : studentName)",
                     "About the student: \(blurb.isEmpty ? "not given" : blurb)",
                     "Event: \(event.isEmpty ? "not given" : event)", "", "CONTACTS:"]
        func or(_ value: String, _ fallback: String) -> String { value.isEmpty ? fallback : value }
        for (i, c) in contacts.enumerated() {
            lines += ["\nContact \(i + 1):",
                      "  Name: \(c.name) (first name: \(or(c.firstName, "unknown")))",
                      "  Title: \(or(c.title, "unknown"))",
                      "  Office: \(or(c.office, "unknown"))",
                      "  Topics discussed: \(or(c.topics.joined(separator: "; "), "none noted"))",
                      "  Personal details: \(or(c.personalDetails.joined(separator: "; "), "none noted"))",
                      "  Asked me to follow up about: \(or(c.followUp, "nothing specific"))"]
        }
        let result: DraftsResult = try await ask([text(lines.joined(separator: "\n"))], Prompts.draft, Schemas.drafts)
        return result.drafts.map { draft in
            var draft = draft
            draft.linkedinNote = fitLinkedIn(draft.linkedinNote)  // never over 200 characters
            return draft
        }
    }

    /// Search the public web for one person's LinkedIn profile and work email.
    static func findProfiles(_ c: Contact, event: String, pattern: String) async throws -> ProfileSearch {
        let facts = [("Name", c.name), ("Title", c.title), ("Office", c.office), ("Firm", c.firm),
                     ("Met at", event), ("Talked about", c.topics.joined(separator: "; ")),
                     ("Other details", c.personalDetails.joined(separator: "; ")),
                     ("Email pattern from the student's attendee list", pattern)]
            .filter { !$0.1.isEmpty }.map { "\($0.0): \($0.1)" }.joined(separator: "\n")
        var messages: [[String: Any]] = [["role": "user", "content": "The person the student met:\n" + facts]]
        var seen = Set<String>()  // LinkedIn links that really showed up in search results

        for _ in 0..<4 {  // a long search can pause; let it continue a few times
            let reply = try await send(body(messages, Prompts.find, Schemas.profiles, maxTokens: 8000,
                                            tools: [["type": "web_search_20250305", "name": "web_search", "max_uses": 6]]))
            let blocks = reply["content"] as? [[String: Any]] ?? []
            for block in blocks where block["type"] as? String == "web_search_tool_result" {
                for result in block["content"] as? [[String: Any]] ?? [] {
                    if let slug = linkedInSlug(result["url"] as? String ?? "") { seen.insert(slug) }
                }
            }
            if reply["stop_reason"] as? String == "pause_turn" {
                messages.append(["role": "assistant", "content": blocks])
                continue
            }
            return checked(try decode(reply), seen: seen)
        }
        throw Problem(message: "The search didn't finish. Try again.")
    }

    // MARK: Safety checks on search results (plain Swift, not left to the AI)

    static func linkedInSlug(_ url: String) -> String? {
        guard let match = url.firstMatch(of: #/(?i)^(?:https?:\/\/)?(?:[a-z0-9-]+\.)?linkedin\.com\/in\/([^\/?#\s]+)/#) else { return nil }
        let slug = String(match.1)
        return (slug.removingPercentEncoding ?? slug).lowercased()
    }

    /// Links seen directly in search keep their score (max 95%). Links Claude only read on
    /// another page could be wrong, so they're capped at 50%. Emails are capped at 85%.
    static func checked(_ found: ProfileSearch, seen: Set<String>) -> ProfileSearch {
        let linkedin = found.linkedin.compactMap { option -> LinkedInOption? in
            guard let slug = linkedInSlug(option.url) else { return nil }
            var option = option
            option.seenInSearch = seen.contains(slug)
            option.confidence = max(0, min(option.confidence, option.seenInSearch ? 95 : 50))
            return option
        }
        let emails = found.emails.compactMap { option -> EmailOption? in
            var option = option
            option.email = option.email.trimmed.lowercased()
            guard option.email.wholeMatch(of: #/[^@\s]+@[^@\s]+\.[a-z]{2,}/#) != nil else { return nil }
            option.confidence = max(0, min(option.confidence, 85))
            return option
        }
        return ProfileSearch(linkedin: Array(linkedin.sorted { $0.confidence > $1.confidence }.prefix(3)),
                             emails: Array(emails.sorted { $0.confidence > $1.confidence }.prefix(3)))
    }

    // MARK: Sending a request

    private static func text(_ string: String) -> [String: Any] { ["type": "text", "text": string] }

    private static func image(_ jpeg: Data) -> [String: Any] {
        ["type": "image", "source": ["type": "base64", "media_type": "image/jpeg", "data": jpeg.base64EncodedString()]]
    }

    private static func body(_ messages: [[String: Any]], _ system: String, _ schema: String,
                             maxTokens: Int, tools: [[String: Any]] = []) throws -> [String: Any] {
        let shape = try JSONSerialization.jsonObject(with: Data(schema.utf8))
        var body: [String: Any] = [
            "model": model, "max_tokens": maxTokens, "system": system, "messages": messages,
            "output_config": ["effort": "medium", "format": ["type": "json_schema", "schema": shape]],
            // If Claude's safety filter declines by mistake, the API retries on another model.
            "fallbacks": "default",
        ]
        if !tools.isEmpty { body["tools"] = tools }
        return body
    }

    private static func ask<Answer: Decodable>(_ content: [[String: Any]], _ system: String, _ schema: String) async throws -> Answer {
        try decode(await send(body([["role": "user", "content": content]], system, schema, maxTokens: 16000)))
    }

    private static func send(_ body: [String: Any]) async throws -> [String: Any] {
        guard let key = APIKey.load() else {
            throw Problem(message: "Add your Anthropic API key in Settings first.")
        }
        var request = URLRequest(url: URL(string: "https://api.anthropic.com/v1/messages")!, timeoutInterval: 600)
        request.httpMethod = "POST"
        request.setValue(key, forHTTPHeaderField: "x-api-key")
        request.setValue("2026-10-21", forHTTPHeaderField: "anthropic-version")
        request.setValue("server-side-fallback-2026-07-01", forHTTPHeaderField: "anthropic-beta")
        request.setValue("application/json", forHTTPHeaderField: "content-type")
        request.httpBody = try JSONSerialization.data(withJSONObject: body)

        let (data, response) = try await URLSession.shared.data(for: request)
        let reply = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any] ?? [:]
        let status = (response as? HTTPURLResponse)?.statusCode ?? 0
        switch status {
        case 200: return reply
        case 401: throw Problem(message: "That API key didn't work. Check it in Settings.")
        case 429, 529: throw Problem(message: "Claude is busy right now. Wait a minute and try again.")
        default:
            let details = (reply["error"] as? [String: Any])?["message"] as? String
            throw Problem(message: details ?? "Claude had a problem (error \(status)). Try again.")
        }
    }

    private static func decode<Answer: Decodable>(_ reply: [String: Any]) throws -> Answer {
        switch reply["stop_reason"] as? String {
        case "refusal": throw Problem(message: "Claude declined this request. Try rewording your notes.")
        case "max_tokens": throw Problem(message: "The answer got cut off. Try fewer notes at once.")
        default: break
        }
        let blocks = reply["content"] as? [[String: Any]] ?? []
        let texts = blocks.filter { $0["type"] as? String == "text" }.compactMap { $0["text"] as? String }
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        // The answer is normally the last text block; try all of them joined as a backup.
        for candidate in [texts.last ?? "", texts.joined()] {
            if let answer = try? decoder.decode(Answer.self, from: Data(candidate.utf8)) { return answer }
        }
        throw Problem(message: "Claude's answer came back in an unexpected form. Try again.")
    }
}
