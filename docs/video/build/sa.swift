import Speech
import AVFoundation
import Foundation
// SpeechAnalyzer transcription with word time ranges -> words.tsv (start, duration, text)
@available(macOS 26.0, *)
func run() async throws {
    let url = URL(fileURLWithPath: CommandLine.arguments[1])
    let t = SpeechTranscriber(locale: Locale(identifier: "en-IN"), transcriptionOptions: [], reportingOptions: [],
                              attributeOptions: [.audioTimeRange])
    print("status", await AssetInventory.status(forModules: [t]))
    let analyzer = SpeechAnalyzer(modules: [t])
    let file = try AVAudioFile(forReading: url)
    var out = ""
    let collector = Task {
        for try await r in t.results {
            for run in r.text.runs {
                if let tr = run.audioTimeRange {
                    let s = String(r.text[run.range].characters)
                    out += String(format: "%.2f\t%.2f\t%@\n", tr.start.seconds, tr.duration.seconds, s)
                }
            }
        }
    }
    if let last = try await analyzer.analyzeSequence(from: file) {
        try await analyzer.finalizeAndFinish(through: last)
    } else { await analyzer.cancelAndFinishNow() }
    try await collector.value
    try out.write(toFile: CommandLine.arguments[2], atomically: true, encoding: .utf8)
    print("words", out.split(separator: "\n").count)
}
let sem = DispatchSemaphore(value: 0)
Task { do { if #available(macOS 26.0, *) { try await run() } } catch { print("error", error) }; sem.signal() }
sem.wait()
