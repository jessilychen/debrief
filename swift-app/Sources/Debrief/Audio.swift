import AVFoundation
import Speech

/// Records from the microphone into a temporary file.
@MainActor
final class Recorder: ObservableObject {
    @Published var isRecording = false
    @Published var seconds = 0.0
    @Published var levels = [Float](repeating: 0.05, count: 48)  // for the moving bars

    private var recorder: AVAudioRecorder?
    private var timer: Timer?
    private var onFinish: ((URL) -> Void)?

    /// maxMinutes: stops by itself at this point (nil = no limit).
    func start(maxMinutes: Double?, onFinish: @escaping (URL) -> Void) async throws {
        guard await AVCaptureDevice.requestAccess(for: .audio) else {
            throw Claude.Problem(message: "Debrief needs the microphone. Turn it on in System Settings > Privacy & Security > Microphone.")
        }
        #if os(iOS)
        try AVAudioSession.sharedInstance().setCategory(.record)
        try AVAudioSession.sharedInstance().setActive(true)
        #endif
        let file = FileManager.default.temporaryDirectory.appending(path: "debrief-\(UUID().uuidString).m4a")
        let recorder = try AVAudioRecorder(url: file, settings: [
            AVFormatIDKey: kAudioFormatMPEG4AAC, AVSampleRateKey: 44100, AVNumberOfChannelsKey: 1])
        recorder.isMeteringEnabled = true
        guard recorder.record() else { throw Claude.Problem(message: "Couldn't start recording. Is a microphone connected?") }
        self.recorder = recorder
        self.onFinish = onFinish
        seconds = 0
        isRecording = true
        timer = Timer.scheduledTimer(withTimeInterval: 0.1, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated {
                guard let self, let recorder = self.recorder else { return }
                recorder.updateMeters()
                self.seconds = recorder.currentTime
                let loudness = max(0.05, min(1, (recorder.averagePower(forChannel: 0) + 50) / 45))
                self.levels = self.levels.dropFirst() + [loudness]
                if let maxMinutes, recorder.currentTime >= maxMinutes * 60 { self.stop() }
            }
        }
    }

    func stop() {
        guard let recorder else { return }
        timer?.invalidate()
        recorder.stop()
        self.recorder = nil
        isRecording = false
        levels = levels.map { _ in 0.05 }
        onFinish?(recorder.url)
        onFinish = nil
    }
}

/// Audio -> text, using Apple's speech recognition ON THIS DEVICE. The audio never leaves it.
/// Afterward Claude fixes misheard words, and only ever sees the text.
enum Transcriber {
    static let vocabulary = ["analyst", "associate", "managing director", "M&A", "ECM", "DCM", "lev fin",
                             "leveraged finance", "restructuring", "coverage group", "superday",
                             "Kenan-Flagler", "UNC", "Charlotte", "liability management"]

    static func minutes(of file: URL) async throws -> Double {
        try await AVURLAsset(url: file).load(.duration).seconds / 60
    }

    static func transcribe(_ file: URL, maxMinutes: Double? = nil) async throws -> String {
        let length = try await minutes(of: file)
        // 15 seconds of grace, so "about 5 minutes" isn't refused over a few seconds.
        if let maxMinutes, length > maxMinutes + 0.25 {
            throw Claude.Problem(message: "That recording is longer than \(Int(maxMinutes)) minutes. Try a shorter one.")
        }
        let raw = try await listen(to: file)
        if raw.isEmpty { throw Claude.Problem(message: "I couldn't hear any words in that audio.") }
        // If Claude can't tidy it, the raw text is still usable.
        return (try? await Claude.cleanTranscript(raw)) ?? raw
    }

    /// Makes sure speech recognition is allowed and installed. Called BEFORE recording,
    /// so you never talk for five minutes and then find out it can't be turned into text.
    @discardableResult
    static func getReady() async throws -> SFSpeechRecognizer {
        let permission = await withCheckedContinuation { done in
            SFSpeechRecognizer.requestAuthorization { done.resume(returning: $0) }
        }
        guard permission == .authorized else {
            throw Claude.Problem(message: "Debrief needs speech recognition. Turn it on in System Settings > Privacy & Security > Speech Recognition.")
        }
        guard let recognizer = SFSpeechRecognizer(locale: Locale(identifier: "en-US")), recognizer.supportsOnDeviceRecognition else {
            throw Claude.Problem(message: "On-device speech recognition isn't ready on this device. Turn on Dictation (English) in System Settings > Keyboard, wait a few minutes for it to download, then try again.")
        }
        return recognizer
    }

    private static func listen(to file: URL) async throws -> String {
        let recognizer = try await getReady()
        let request = SFSpeechURLRecognitionRequest(url: file)
        request.requiresOnDeviceRecognition = true  // never send audio to Apple
        request.addsPunctuation = true
        request.contextualStrings = vocabulary

        return try await withCheckedThrowingContinuation { done in
            var heard = "", finished = false
            recognizer.recognitionTask(with: request) { result, error in
                guard !finished else { return }
                // "metadata" means the recognizer is done with a stretch of speech.
                if let result, result.isFinal || result.speechRecognitionMetadata != nil {
                    heard = join(heard, result.bestTranscription.formattedString)
                }
                if let error {
                    finished = true
                    heard.isEmpty ? done.resume(throwing: error) : done.resume(returning: heard)
                } else if result?.isFinal == true {
                    finished = true
                    done.resume(returning: heard)
                }
            }
        }
    }

    /// After a pause, Apple's recognizer sometimes starts over with only the new words, and
    /// sometimes repeats everything so far. Handle both without losing or doubling text.
    static func join(_ soFar: String, _ new: String) -> String {
        func words(_ s: String) -> [String] {
            s.lowercased().split { !$0.isLetter && !$0.isNumber }.map(String.init)
        }
        let old = words(soFar), latest = words(new)
        if latest.isEmpty || (old.count >= latest.count && Array(old.suffix(latest.count)) == latest) { return soFar }
        if latest.count >= old.count && latest.starts(with: old.prefix(5)) { return new }
        return soFar.isEmpty ? new : soFar + " " + new
    }
}
