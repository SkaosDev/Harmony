// E3 (TODO 7.12): Apple's English sentence embedding of each line of a text file.
// Usage: swift ml/embed_songs.swift <texts.txt> <vectors.f32>
// Writes one row of 512 little-endian Float32 per line, in order; a line the model cannot embed
// gives a row of zeros, and the number of such lines goes to stderr.
import Foundation
import NaturalLanguage

let arguments = CommandLine.arguments
guard arguments.count == 3, let model = NLEmbedding.sentenceEmbedding(for: .english) else {
    FileHandle.standardError.write("usage: embed_songs.swift <texts.txt> <vectors.f32> (needs the English sentence embedding)\n".data(using: .utf8)!)
    exit(1)
}
let lines = try String(contentsOfFile: arguments[1], encoding: .utf8).split(separator: "\n", omittingEmptySubsequences: false)
let texts = lines.last == "" ? lines.dropLast() : lines[...]
var output = Data(capacity: texts.count * model.dimension * 4)
var missing = 0
for text in texts {
    var row = (model.vector(for: String(text)) ?? []).map(Float.init)
    if row.count != model.dimension {
        missing += 1
        row = Array(repeating: 0, count: model.dimension)
    }
    row.withUnsafeBufferPointer { output.append(Data(buffer: $0)) }
}
try output.write(to: URL(fileURLWithPath: arguments[2]))
FileHandle.standardError.write("embedded \(texts.count) lines, dimension \(model.dimension), missing \(missing)\n".data(using: .utf8)!)
