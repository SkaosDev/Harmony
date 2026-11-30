import Accelerate
import CryptoKit
import Foundation
import NaturalLanguage

/// E3 (TODO 7.12, PROJECT.md §7): energy and positivity guessed from the MuSe songs whose
/// sentence vector is nearest to the song's "title — artists — genre". The app averages this guess
/// with the LLM's (origin `blend`), the variant adopted on the `llm_check.py` test set.
/// Vectors: `Resources/muse_vectors.f16` (unit rows, Float16, `match_key` order) and
/// `muse_vectors.json`, written by `python ml/phase7_embed.py --export-app`; without them the LLM
/// score stays alone. Same computation as `knn_predict` in `ml/phase7_embed.py`, checked against
/// `ml/fixtures/embed_cases.json`.
nonisolated struct MuseNeighbours: Sendable {
    struct Guess: Equatable, Sendable {
        let energy: Double
        let positivity: Double
    }

    enum LoadError: Error { case mismatch }

    private struct Info: Decodable {
        let count: Int
        let dimension: Int
        let k: [String: Int]
        let keysSha256: String
    }

    /// Unit rows, Float16, `count × dimension`.
    let rows: Data
    let dimension: Int
    let energy: [Double]
    let positivity: [Double]
    /// Neighbours per dimension, chosen on the dev songs (PROJECT.md §7).
    let kEnergy: Int
    let kPositivity: Int
    /// Artist key (`SongKey.artist`) → the artist's most frequent MuSe genre.
    let genres: [String: String]
    /// Sentence vectors of texts, nil for each one the model cannot embed; nil without a model.
    var embed: @Sendable ([String]) -> [[Double]?]? = MuseNeighbours.sentenceVectors

    /// Apple's English sentence model (`NLEmbedding`, 512 dimensions), the one of the evaluation;
    /// nil when its asset is missing (the simulator has none).
    @Sendable static func sentenceVectors(_ texts: [String]) -> [[Double]?]? {
        guard let model = NLEmbedding.sentenceEmbedding(for: .english) else { return nil }
        return texts.map { model.vector(for: $0) }
    }

    /// The bundled vectors, read once at first use; nil when they are missing or do not match
    /// the bundled MuSe table.
    static let bundled: MuseNeighbours? = {
        guard let info = Bundle.main.url(forResource: "muse_vectors", withExtension: "json"),
              let vectors = Bundle.main.url(forResource: "muse_vectors", withExtension: "f16"),
              let muse = try? MuseCatalog.bundled() else { return nil }
        return try? load(info: info, vectors: vectors, songs: muse.allSongs())
    }()

    static func load(info infoURL: URL, vectors: URL,
                     songs: [(matchKey: String, genre: String, energy: Double, positivity: Double)]) throws -> MuseNeighbours {
        let decoder = JSONDecoder()
        decoder.keyDecodingStrategy = .convertFromSnakeCase
        let info = try decoder.decode(Info.self, from: Data(contentsOf: infoURL))
        let rows = try Data(contentsOf: vectors, options: .alwaysMapped)
        let keys = SHA256.hash(data: Data(songs.map(\.matchKey).joined(separator: "\n").utf8))
        guard songs.count == info.count, rows.count == info.count * info.dimension * 2,
              keys.map({ String(format: "%02x", $0) }).joined() == info.keysSha256,
              let kEnergy = info.k["energy"], let kPositivity = info.k["positivity"] else { throw LoadError.mismatch }
        return MuseNeighbours(rows: rows, dimension: info.dimension, energy: songs.map(\.energy),
                              positivity: songs.map(\.positivity), kEnergy: kEnergy, kPositivity: kPositivity,
                              genres: genres(songs.map { ($0.matchKey, $0.genre) }))
    }

    /// Most frequent non-empty genre of each artist; ties in alphabetical order (`artist_genres`).
    static func genres(_ songs: [(matchKey: String, genre: String)]) -> [String: String] {
        var counts: [String: [String: Int]] = [:]
        for song in songs {
            guard let tab = song.matchKey.firstIndex(of: "\t") else { continue }
            let artist = String(song.matchKey[song.matchKey.index(after: tab)...])
            let genre = song.genre.trimmingCharacters(in: .whitespacesAndNewlines)
            if !artist.isEmpty && !genre.isEmpty { counts[artist, default: [:]][genre, default: 0] += 1 }
        }
        return counts.compactMapValues { byGenre in
            byGenre.min { $0.value != $1.value ? $0.value > $1.value : $0.key < $1.key }?.key
        }
    }

    /// "title — artists — genre" (`song_text`): spaces collapsed, the genre left out when unknown.
    func text(title: String, artists: [String]) -> String {
        let genre = genres[SongKey.artist(artists.first ?? "")] ?? ""
        return [title, artists.joined(separator: ", "), genre]
            .map { $0.split(whereSeparator: \.isWhitespace).joined(separator: " ") }
            .filter { !$0.isEmpty }
            .joined(separator: " — ")
    }

    /// Guesses for songs, worked out off the main thread; nil for a song the sentence model
    /// cannot embed, and all nil without the model.
    func guesses(for songs: [(title: String, artists: [String])]) async -> [Guess?] {
        let texts = songs.map { text(title: $0.title, artists: $0.artists) }
        let neighbours = self
        return await Task.detached(priority: .utility) {
            guard let embedded = neighbours.embed(texts) else { return texts.map { _ in nil } }
            let vectors = embedded.map { vector in
                vector.flatMap { $0.count == neighbours.dimension ? $0.map(Float.init) : nil }
            }
            var found = neighbours.guesses(vectors.compactMap { $0 }).makeIterator()
            return vectors.map { $0 == nil ? nil : found.next() }
        }.value
    }

    /// For each query, made unit length: the rows with the highest cosine (ties: the lower row
    /// first), then the mean of their values weighted by max(cos, 0), a plain mean when every
    /// weight is 0.
    func guesses(_ queries: [[Float]]) -> [Guess] {
        let n = queries.count, d = dimension, count = energy.count
        let kmax = min(max(kEnergy, kPositivity), count)
        guard n > 0, kmax > 0 else { return queries.map { _ in Guess(energy: 0.5, positivity: 0.5) } }
        // Queries as columns (d × n), so a block of rows (m × d) times them gives m × n cosines.
        var columns = [Float](repeating: 0, count: d * n)
        for (i, query) in queries.enumerated() {
            let norm = query.reduce(0) { $0 + $1 * $1 }.squareRoot()
            guard norm > 0 else { continue }
            for j in 0..<d { columns[j * n + i] = query[j] / norm }
        }
        var top = Array(repeating: [(cosine: Float, row: Int)](), count: n)
        let block = 4096
        var values = [Float](repeating: 0, count: block * d)
        var cosines = [Float](repeating: 0, count: block * n)
        rows.withUnsafeBytes { raw in
            for start in stride(from: 0, to: count, by: block) {
                let m = min(block, count - start)
                var source = vImage_Buffer(data: UnsafeMutableRawPointer(mutating: raw.baseAddress! + start * d * 2),
                                           height: 1, width: vImagePixelCount(m * d), rowBytes: m * d * 2)
                values.withUnsafeMutableBytes { target in
                    var output = vImage_Buffer(data: target.baseAddress, height: 1, width: vImagePixelCount(m * d), rowBytes: m * d * 4)
                    _ = vImageConvert_Planar16FtoPlanarF(&source, &output, vImage_Flags(kvImageNoFlags))
                }
                vDSP_mmul(values, 1, columns, 1, &cosines, 1, vDSP_Length(m), vDSP_Length(n), vDSP_Length(d))
                for row in 0..<m {
                    for i in 0..<n { Self.keep(cosines[row * n + i], start + row, in: &top[i], kmax) }
                }
            }
        }
        return top.map { Guess(energy: Self.weighted($0, energy, kEnergy), positivity: Self.weighted($0, positivity, kPositivity)) }
    }

    /// Keeps the `kmax` best, most similar first; an equal cosine never passes an earlier row.
    private static func keep(_ cosine: Float, _ row: Int, in list: inout [(cosine: Float, row: Int)], _ kmax: Int) {
        if list.count == kmax {
            guard cosine > list[kmax - 1].cosine else { return }
            list.removeLast()
        }
        var at = list.count
        while at > 0 && list[at - 1].cosine < cosine { at -= 1 }
        list.insert((cosine, row), at: at)
    }

    private static func weighted(_ list: [(cosine: Float, row: Int)], _ values: [Double], _ k: Int) -> Double {
        let near = list.prefix(k)
        var total = 0.0, sum = 0.0
        for item in near {
            let weight = max(Double(item.cosine), 0)
            total += weight
            sum += weight * values[item.row]
        }
        return total > 0 ? sum / total : near.reduce(0) { $0 + values[$1.row] } / Double(near.count)
    }
}
