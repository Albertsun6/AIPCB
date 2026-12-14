import Foundation
import FoundationModels
let prompt = """
Editorial review of a software scorecard. Focus on strength of evidence and sensitivity to assumptions. In English, 150 words, first give the strongest justification then identify a counterexample that could affect the recommendation.
Our goal is one prompt to a printable design with no extra payment. For all but four criteria, products A and B are rated equally. Criterion weights: export completeness 10%, ease of completing work without further interaction 15%, free access 5%, supporting evidence 5%. Scores out of five. A rates 4,4,4,2. B rates 5,3,2,2. Totals with other criteria A 78, B 75. A has a free plan and vendor examples reported as finished from one prompt. Independent users describe a multi-application workflow. B has a trial and documents more file exports. B asks for confirmation before changes to existing work, but we want a new design. A third party chose to complete some work manually in B. Neither product has independent end-to-end results. Is A a reasonable first choice for a test?
"""
let model = SystemLanguageModel.default
print(model.availability)
do {
 let session = LanguageModelSession(model: model)
 let reply = try await session.respond(to: prompt, options: GenerationOptions(sampling: .greedy))
 print(reply.content)
} catch { print(error) }
