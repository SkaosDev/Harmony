import Foundation
#if canImport(FoundationModels)
import FoundationModels
#endif

/// A text model that runs on the phone (TODO 7.20, D1); a stub in tests.
protocol PhoneTextModel: Sendable {
    func respond(instructions: String, prompt: String) async throws -> String
}

/// What a generated text must pass before it is shown (TODO 7.20): one line, at most 140
/// characters, no digit (so no health value) except the numbers of its prompt, written as in it,
/// and no word starting like one of the TODO 3.7 list (an emotion, a state of mind, a medical
/// claim). Same list and same matching as `ExplainerTests`.
nonisolated enum TextFilter {
    static let maxLength = 140
    static let forbidden = [
        "happy", "happi", "sad", "angry", "anger", "anxious", "anxiety", "stress", "depress", "upset", "fear",
        "afraid", "scared", "nervous", "worr", "mood", "feel", "emotion", "joy", "cheer", "glad", "lonely",
        "excite", "panic", "tense", "tension", "frustrat", "irritat", "tired", "exhaust", "bored", "relax",
        "content", "pleasant", "unpleasant", "heal", "cure", "therap", "treat", "diagnos", "medic", "symptom",
        "disorder", "insomnia", "illness", "sick", "disease", "doctor", "wellness",
    ]

    /// `numbers`: the counts the text may give (the "Your week" summary); none for the reason.
    static func accepts(_ text: String, numbers: Set<Int> = []) -> Bool {
        guard !text.isEmpty, text.count <= maxLength, !text.contains(where: \.isNewline),
              text.split(whereSeparator: { !$0.isNumber }).allSatisfy({ written in
                  numbers.contains { String($0) == written }
              }) else { return false }
        let words = text.lowercased().split { !$0.isLetter }
        return !words.contains { word in forbidden.contains { word.hasPrefix($0) } }
    }
}

/// TODO 7.20 (D1): Apple Intelligence rephrases the queue reason, on the phone only. The prompt is
/// the fixed sentence of `Explainer.reason` and nothing else: facts already shown, never a raw
/// health value. The answer is kept only if `TextFilter` accepts it; otherwise, or without the
/// model, the fixed sentence stays.
nonisolated enum ReasonRewriter {
    static let instructions = """
        You rewrite one short sentence that tells a listener why their music queue was chosen. \
        Keep every fact and add none. Answer with one plain English sentence of at most 20 words, \
        friendly and simple. Never name a feeling, never give advice about health, never use numbers.
        """

    static func prompt(for reason: String) -> String {
        "Sentence to rewrite: \(reason)"
    }

    /// The rephrased reason, or nil when there is no model, it fails, or its answer is refused.
    static func rewrite(_ reason: String, model: (any PhoneTextModel)?) async -> String? {
        await answer(instructions: instructions, prompt: prompt(for: reason), model: model)
    }

    /// The model's answer without quotes or spaces around it, or nil when there is no model, it
    /// fails, or `TextFilter` refuses the answer. Also the "Your week" summary (TODO 7.20).
    static func answer(instructions: String, prompt: String, model: (any PhoneTextModel)?,
                       numbers: Set<Int> = []) async -> String? {
        guard let model, let answer = try? await model.respond(instructions: instructions, prompt: prompt) else {
            return nil
        }
        let text = answer.trimmingCharacters(in: .whitespacesAndNewlines.union(CharacterSet(charactersIn: "\"“”")))
        return TextFilter.accepts(text, numbers: numbers) ? text : nil
    }

    /// The phone's model when Apple Intelligence is ready and speaks English; nil otherwise (iOS
    /// before 26, device not eligible, turned off, still downloading).
    static func phoneModel() -> (any PhoneTextModel)? {
        #if canImport(FoundationModels)
        if #available(iOS 26.0, *), AppleTextModel.isReady { return AppleTextModel() }
        #endif
        return nil
    }
}

#if canImport(FoundationModels)
/// The on-device model only (`SystemLanguageModel`), never the server one: nothing leaves the phone.
@available(iOS 26.0, *)
nonisolated struct AppleTextModel: PhoneTextModel {
    static var isReady: Bool {
        let model = SystemLanguageModel.default
        guard case .available = model.availability else { return false }
        return model.supportsLocale(Locale(identifier: "en_US"))
    }

    func respond(instructions: String, prompt: String) async throws -> String {
        let session = LanguageModelSession(instructions: instructions)
        let options = GenerationOptions(temperature: 0.3, maximumResponseTokens: 80)
        return try await session.respond(to: prompt, options: options).content
    }
}
#endif
