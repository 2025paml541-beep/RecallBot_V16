// Offline time-stretch (pitch kept) with AVAudioUnitTimePitch: stretch.swift in.wav out.wav rate
import AVFoundation
let a = CommandLine.arguments
let inF = try! AVAudioFile(forReading: URL(fileURLWithPath: a[1]))
let rate = Float(a[3])!
let fmt = inF.processingFormat
let engine = AVAudioEngine(), player = AVAudioPlayerNode(), tp = AVAudioUnitTimePitch()
tp.rate = rate
tp.overlap = 16
engine.attach(player); engine.attach(tp)
engine.connect(player, to: tp, format: fmt)
engine.connect(tp, to: engine.mainMixerNode, format: fmt)
try! engine.enableManualRenderingMode(.offline, format: fmt, maximumFrameCount: 4096)
try! engine.start()
player.scheduleFile(inF, at: nil)
player.play()
let outF = try! AVAudioFile(forWriting: URL(fileURLWithPath: a[2]), settings: [AVFormatIDKey: kAudioFormatLinearPCM,
    AVSampleRateKey: fmt.sampleRate, AVNumberOfChannelsKey: 1, AVLinearPCMBitDepthKey: 16, AVLinearPCMIsFloatKey: false])
let buf = AVAudioPCMBuffer(pcmFormat: engine.manualRenderingFormat, frameCapacity: 4096)!
let total = AVAudioFramePosition(Double(inF.length) / Double(rate)) + AVAudioFramePosition(fmt.sampleRate * 0.5)
var done: AVAudioFramePosition = 0
while done < total {
    let n = AVAudioFrameCount(min(4096, total - done))
    let st = try! engine.renderOffline(n, to: buf)
    if st == .success { try! outF.write(from: buf); done += AVAudioFramePosition(buf.frameLength) } else { break }
}
outF.close()
print("in", Double(inF.length) / fmt.sampleRate, "out", Double(done) / fmt.sampleRate)
