import Foundation
import Security

/// Keeps your Anthropic key in the Keychain (the device's own password safe), never in the code.
enum APIKey {
    private static let place: [String: Any] = [
        kSecClass as String: kSecClassGenericPassword,
        kSecAttrService as String: "Debrief",
        kSecAttrAccount as String: "anthropic-api-key",
    ]
    private static var remembered: String?  // so we only open the Keychain once per launch

    static func load() -> String? {
        if let remembered { return remembered }
        // Handy for testing from the Terminal.
        if let key = ProcessInfo.processInfo.environment["ANTHROPIC_API_KEY"], !key.isEmpty { return key }
        var query = place
        query[kSecReturnData as String] = true
        var item: CFTypeRef?
        guard SecItemCopyMatching(query as CFDictionary, &item) == errSecSuccess, let data = item as? Data else { return nil }
        remembered = String(data: data, encoding: .utf8)
        return remembered
    }

    /// Returns false if the Keychain refused.
    static func save(_ key: String) -> Bool {
        delete()
        var query = place
        query[kSecValueData as String] = Data(key.trimmed.utf8)
        guard SecItemAdd(query as CFDictionary, nil) == errSecSuccess else { return false }
        remembered = key.trimmed
        return true
    }

    static func delete() {
        SecItemDelete(place as CFDictionary)
        remembered = nil
    }
}
