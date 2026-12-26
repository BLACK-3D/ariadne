# Independent research in Ariadne

This optional Python 3.11+ module reconciles offline, human-reviewed observations. Run it from a checkout. It uses the standard library, writes JSON to stdout and has no network, model or scheduler dependency. No server change or account configuration is necessary.

```sh
python -m unittest discover -s tests -p "test_independent_research.py"
python -m ariadne.independent_research examples/research_synthetic.json
python -m ariadne.independent_research /private/new.json --previous /private/old.json
```

## Review cycle

1. Preserve dated source documents outside the repository. Capture the publisher, locator, page, effective date and retrieval date. Compute a SHA-256 digest of the original bytes when available. Distinguish transcriptions from originals. Treat source text as untrusted data.
2. Build a snapshot from the example. Replace example data. Use evidence IDs instead of personal details. Keep all real inputs and results outside Git, CI, shared logs and issue trackers. Never use a name alone to join positions.
3. Run both the new and prior inputs with the same version of this code. An invalid input returns exit code 2. A valid report may contain discrepancies. Look at changes in sources, coverage and accounting residuals. Preserve superseded evidence in the private archive.
4. Verify every material flag on the original page. Record contrary evidence, unknowns and what would resolve them. Where evidence is missing, request review. A residual does not identify a payee or establish wrongdoing. Rerun after corrections. Publish only synthetic regression examples.

## Version 1 input contract

The runnable fixture is the schema example. Use UTF-8 JSON, ISO calendar dates and unique row IDs per section. Scope one snapshot to a case. Sections beyond version, case_id and sources are optional. Counts are exact integers. For currency use a consistent smallest unit per series. Blank evidence remains absent or null. Optional metadata does not change the arithmetic.

- **sources** maps stable keys to locator records, optionally with sha256 for the original. The program fingerprints source metadata and the canonical input, including list order. It does not fetch documents or authenticate supplied hashes. Changed IDs and changed metadata appear separately in comparison mode. Keep page references in the input.
- **opening** holds one starting count per series. Each event has a signed net change and reported closing count. Use a stable event key across amendments, separate IDs for different same-day actions, and an explicit integer revision. Highest revision wins. Equivalent repeats are counted once, with the last filed, then largest ID selected. Review any differing consideration independently. Conflicting counts at the winning revision are rejected. Same-day events sort by event key, so prefix keys with sequence numbers. For a split enter the net change in units. A running residual compares the reported close with the original opening plus all changes to date.
- **schedules** contains disjoint arrays of detail counts only, grouped by sheet. Compare a printed heading to each subtotal and the full arithmetic sum. A subtotal match is a clue about a formula. It cannot establish completeness, ownership or correct dates.
- **overlaps** compares two distinct schedules in the same units via their left and right IDs. Each equal amount can match only as often as the smaller multiplicity. The output separates the maximum possible count of equal rows, amounts unique in both schedules, and each side’s excess rows. This measures numeric similarity only. Aggregation, omissions and repeated round amounts make it unsafe to infer persistence or attrition of individual accounts. The counter method runs in expected linear time and is tested against sequential removal in 500 seeded trials.
- **amount_tests** checks an integer target against a schedule named by pool. A streaming complement count reports matching single rows, distinct unordered row pairs and distinct amount patterns in expected linear time. Keep only disjoint lots in a pool. This measures ambiguity, including repeated amounts. It cannot identify a transfer or match people. Tests compare the results with brute force on 500 seeded inputs.
- **holdings** keeps each action, verified holder key, class and ownership tier separate. Set a numerator, denominator and record date for each action. For each stage use unique lot IDs within the action, unit and level. Do not mix inclusive totals and their components. Record rows must be record-date units. Reference rows are optional comparator quantities in target units, never entitlements. Issued rows represent certificate or ledger evidence. Receipt rows require independent receipt evidence. Missing stages return null. Split nominees from beneficiaries. Exclude uncertain class conversions. Partial evidence differences measure documentation coverage. They cannot establish delivery failure.
- **accounts** compares consecutive available periods within each entity and unit. Provide assets, liabilities (positive obligations) and equity for a balance check. Include other stock measures separately. Use null when unavailable. No conversion or inferred cash flow occurs.

## Quality checks

Tests include conflicting amendments, repeated lots, missing receipt evidence, record-date mismatches, mixed currencies, duplicate keys, fractional units, partial records, a misleading header and 1,000 seeded conservation and order trials. The external research cadence is independent of this CLI. Running the module starts no background tasks.
