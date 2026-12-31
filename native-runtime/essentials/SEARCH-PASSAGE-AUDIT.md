# Search passage relevance audit (v0.3.2, no promotion)

This is a separate evaluation of the already-staged compact candidate, **not** a fix or revised score for the earlier 2/12 fresh exact-title test. The v0.3.1 installation remains untouched. Exact-title scoring is retained; an article may contain the correct answer despite a title mismatch. The reverse is also possible for semantically nearby results.

## Method

The exact ZIP extraction supplied the compact September 2026 Simple English Wikipedia ZIM. Verified SHA-256 `a6a56861f8dedca2e2434d921c61c74e552c80310623173b1ec31e80ce1a692e`. Replayed the title-first Kiwix 4.0.0 retrieval with the same limits: select at most five ranked candidates; body fallback only on zero title hits. No retrieval from the internet. The second replay disabled HTTP redirects and reproduced all 72 ranked candidates, local page-response hashes and selected passages exactly.

Fixed expected titles and content criteria before retrieving. The existing solid-to-gas phrase was explicitly a development control; its converse was a fresh paired control. The other three prior examples are development-only. Fourteen fresh positive descriptive queries and one new absent-phrase control. Shuffled article excerpts with rank hidden. Single reviewer inspected the first 550 plain-text characters plus up to two high-overlap sentences, with criteria visible, and assigned one label before joining results to their ranks. This is conservative rank-blind **passage** grading, not independent multi-reviewer grading nor exhaustive whole-document judgments. No model, reranking, reindexing or training.

- **D**: direct answer in the article's principal subject.
- **B**: broader article that explicitly contains the correct general answer.
- **S**: an accurate, scope-limited example/contrast only.
- **R**: related but insufficient inspected passage.
- **W**: explicit reverse direction or opposite subject, not a false statement by the encyclopedia.
- **U**: unrelated.

## Results

| Fresh positive queries (14) | Top 1 | Top 5 |
|---|---:|---:|
| Exact expected title | 2/14 | 6/14 |
| Direct or explicit broader answer (D/B) | 7/14 | 8/14 |
| Also accept scope-limited examples (D/B/S) | 7/14 | 8/14 |
| Wrong-direction candidate (W) present | 0/14 | 3/14 |

Three fresh positives had zero results; one absent-phrase control correctly returned zero. On the earlier development solid→gas query, "Phase change" at #1 explicitly describes sublimation. "Desublimation" at #3 is the reverse direction despite mentioning sublimation in contrast. On the fresh gas→solid converse, the same broad first article explicitly gives deposition and Desublimation is a relevant direct answer. For liquid→solid, solid→liquid and gas→liquid queries, a broad phase-change article gives the correct answer first, but reverse-topic candidates occur further down. This tests direction instead of granting credit merely for shared terms.

**Development examples verified in the actual abbreviated ZIM:**
- "Mass versus weight" #3 explicitly defines mass as amount of matter and contrasts gravitational weight. Density and Weight alone did not meet the inspected-passage criterion.
- "Alternator" #2 explicitly describes mechanical→electrical AC conversion; correct but scope-limited, so not credited as general generator definition. The Wind turbine result is an application example, not the general definition.
- The temperature-device query finds a broader Sensor article with an explicit thermometer example, but not first.

**Retrieval misses remain:** "break down rocks over time" returned only music catalogue articles; heat transfer through contact, water loss through leaves and catalyst description returned no hits. For circle radius, the inspected Circle passage describes constant center-to-edge distance and mentions radius, but does not provide a complete explicit connection, so it remains uncredited. "Gas most of the atmosphere" mostly retrieves greenhouse-gas or other gas topics, not nitrogen composition.

## Decision

The compact archive's useful content is less poor than the strict title metric alone implies, but phrase reliability is still insufficient for autonomous answers. Fix the retrieval/route ambiguity before paying for model or archive expansion. A future experiment should separate subject words from direction-bearing relations, test negation and inverse concepts, and use a frozen disjoint set. Keep title regression separate from passage relevance and from source trust. Do not promote the candidate, change installed software, or claim robust semantic lookup from this small test.

Reproduce against the exact compact extracted package using [audit_search_passages.py](audit_search_passages.py) with its installation folder as the argument. The local script outputs bounded passage excerpts and ranks; the [receipt](receipts/search-passage-audit-20261231.json) includes article paths, hashes, grades and paraphrased reasons rather than redistributing article text. The final decision to treat earlier solid→gas as development only does not change retrieval or grades.
