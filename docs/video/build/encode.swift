// Encode a manifest of (PNG path, seconds) into a 1920x1080 H.264 MP4 at 30 fps (no audio track).
import AVFoundation
import AppKit

let args = CommandLine.arguments
let manifest = try! String(contentsOfFile: args[1], encoding: .utf8)
let outURL = URL(fileURLWithPath: args[2])
try? FileManager.default.removeItem(at: outURL)
let W = 1920, H = 1080, fps: Int32 = 30

let writer = try! AVAssetWriter(outputURL: outURL, fileType: .mp4)
let settings: [String: Any] = [
    AVVideoCodecKey: AVVideoCodecType.h264, AVVideoWidthKey: W, AVVideoHeightKey: H,
    AVVideoCompressionPropertiesKey: [AVVideoAverageBitRateKey: 6_000_000, AVVideoMaxKeyFrameIntervalKey: 60,
                                      AVVideoProfileLevelKey: AVVideoProfileLevelH264HighAutoLevel]]
let input = AVAssetWriterInput(mediaType: .video, outputSettings: settings)
input.expectsMediaDataInRealTime = false
let adaptor = AVAssetWriterInputPixelBufferAdaptor(assetWriterInput: input, sourcePixelBufferAttributes: [
    kCVPixelBufferPixelFormatTypeKey as String: kCVPixelFormatType_32ARGB,
    kCVPixelBufferWidthKey as String: W, kCVPixelBufferHeightKey as String: H])
writer.add(input)
writer.startWriting()
writer.startSession(atSourceTime: .zero)

func buffer(_ path: String) -> CVPixelBuffer {
    let img = NSImage(contentsOfFile: path)!
    var rect = CGRect(x: 0, y: 0, width: W, height: H)
    let cg = img.cgImage(forProposedRect: &rect, context: nil, hints: nil)!
    var pb: CVPixelBuffer?
    CVPixelBufferCreate(nil, W, H, kCVPixelFormatType_32ARGB, nil, &pb)
    CVPixelBufferLockBaseAddress(pb!, [])
    let ctx = CGContext(data: CVPixelBufferGetBaseAddress(pb!), width: W, height: H, bitsPerComponent: 8,
                        bytesPerRow: CVPixelBufferGetBytesPerRow(pb!), space: CGColorSpaceCreateDeviceRGB(),
                        bitmapInfo: CGImageAlphaInfo.noneSkipFirst.rawValue)!
    ctx.draw(cg, in: CGRect(x: 0, y: 0, width: W, height: H))
    CVPixelBufferUnlockBaseAddress(pb!, [])
    return pb!
}

var t = 0.0
var frame: Int64 = 0
for line in manifest.split(separator: "\n") {
    let parts = line.split(separator: "\t")
    let pb = buffer(String(parts[0]))
    t += Double(parts[1])!
    let end = Int64((t * Double(fps)).rounded())
    while frame < end {
        while !input.isReadyForMoreMediaData { usleep(1000) }
        adaptor.append(pb, withPresentationTime: CMTime(value: frame, timescale: fps))
        frame += 1
    }
}
input.markAsFinished()
let sem = DispatchSemaphore(value: 0)
writer.finishWriting { sem.signal() }
sem.wait()
print("status", writer.status.rawValue, "frames", frame, "seconds", Double(frame) / Double(fps), writer.error ?? "")
