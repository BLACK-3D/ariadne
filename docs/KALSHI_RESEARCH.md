# KalshiRust review and Ariadne trading research extension

Research date: December 8, 2026. Ariadne base: `f21c0902b4f918dbf8374fb38bcc808246850aa8`.

## Outcome

The linked [Vitaegis KalshiRust dashboard](https://www.vitaegis.com/kalshirust) leads to a Rust bot for Kalshi's 15-minute Bitcoin contracts. Its useful ideas are explicit after-fee expected value, settlement-average modeling, volatility scenarios, and a record of unsuccessful hypotheses. Ariadne now has an original Python implementation of those research concepts, a stricter recorded-book entry review, a paired evaluation tool, and a conditional value check for its existing equity-options proposals.

**This is a source-level research addition.** No live service, paper-account policy, funded account, order, subscription, recurring collector, or deployment was enabled. The existing shared paper bankroll and financial rule hashes are unchanged. The inspected repository contains no SPXW research implementation; this addition does not claim to have modified the separate December SPXW work mentioned in conversation.

The changes improve calculation and validation capabilities. They do not establish a profitable strategy or a more accurate real-market forecast.

## What the upstream project actually shows

Inspected source: [`vitae/vitaegis`, commit `2d2476304d79e3a37f82c6be7969a684469420b9`](https://github.com/vitae/vitaegis/tree/2d2476304d79e3a37f82c6be7969a684469420b9/kalshiRUST). The public tree and Cargo manifest did not identify a project-wide license. No upstream implementation was copied into Ariadne or executed.

The [strategy history](https://github.com/vitae/vitaegis/blob/2d2476304d79e3a37f82c6be7969a684469420b9/kalshiRUST/STRATEGY.md) reports that an apparent chart-probability opportunity failed a subsequent historical evaluation: 201 trades, 65.2% wins, a stated 68.1% break-even rate, and a reported $25.22 loss. It also describes increasingly frequent entries into the same settlement windows. These are the author's reported results, not an independently reproduced trading record.

The public dashboard snapshot at 08:17:59 UTC on December 8 reported 35 wins in 36 displayed settled live trades and $44.12 net profit. Those displayed trades covered only **11 distinct market tickers**. Its backtest section contained no trades or execution timestamp, and reconciliation reported missing bot fills. The short displayed history is not a complete account audit, and repeated fills in one window are not independent outcome trials.

The code-level research concerns are concrete:

| Finding | Why it changes interpretation |
|---|---|
| `research/learn/backtest.js` ranks rules using both training and test results; related selection code repeatedly examines those slices. | A field called “test” is insufficient evidence of an untouched holdout. |
| The same replay builds labels from a supplied spot close relative to strike. | A spot label can disagree with the exchange's final settlement average. |
| The basic replay assumes recorded ask fills; the tuner also has a fixed extra-price stress. | Neither establishes historical depth, queue position, partial fills, or latency. |
| Its ticker parser treats embedded clock text as UTC. An inspected ticker ending in `26DEC080300-00` had explicit close time 08:00 UTC. | Reconstructing times from the ticker can shift features and split boundaries by five hours in that example. |
| The private/local CSV files described by the research README are absent from the public tree. | The headline replay profits cannot be reproduced from the published code alone. |

References: [backtest implementation](https://github.com/vitae/vitaegis/blob/2d2476304d79e3a37f82c6be7969a684469420b9/kalshiRUST/research/learn/backtest.js), [selection implementation](https://github.com/vitae/vitaegis/blob/2d2476304d79e3a37f82c6be7969a684469420b9/kalshiRUST/research/learn/learn.js), [tuning implementation](https://github.com/vitae/vitaegis/blob/2d2476304d79e3a37f82c6be7969a684469420b9/kalshiRUST/research/learn/tune.js), and [research notes](https://github.com/vitae/vitaegis/blob/2d2476304d79e3a37f82c6be7969a684469420b9/kalshiRUST/research/learn/HERMES.md).

The upstream bot already contains [settlement-aware code](https://github.com/vitae/vitaegis/blob/2d2476304d79e3a37f82c6be7969a684469420b9/kalshiRUST/src/settle.rs) and order-fee rounding. Ariadne's addition carries useful ideas into this project; it is not a claim that Vitaegis lacked those features or that Ariadne outperformed the complete bot.

## Implemented components

| Component | Purpose |
|---|---|
| [`ariadne/kalshi_probability.py`](../ariadne/kalshi_probability.py) | Conditional probability for a 60-print settlement average, including the known prefix and correlated future price levels. |
| [`ariadne/kalshi_research.py`](../ariadne/kalshi_research.py) | Exact fee arithmetic and a finite-depth, protected-price, cost-aware YES/NO entry review. |
| [`ariadne/kalshi_validation.py`](../ariadne/kalshi_validation.py) | Unique-window accounting, Brier scores, and paired day-bootstrap intervals. |
| [`ariadne/options_value.py`](../ariadne/options_value.py) | Conditional future liquidation value after existing stock/ETF option book admission. |
| [`scripts/kalshi_research.py`](../scripts/kalshi_research.py) | Offline entry, probability, comparison, and options-value commands with bounded imports and immutable receipts. |
| [`scripts/kalshi_model_probe.py`](../scripts/kalshi_model_probe.py) | Seeded synthetic target-consistency experiment; no market returns or orders. |

The existing option engine assumes standard 100-share deliverables, its own session calendar, and its frozen fees. Kalshi binary contracts have different economics. The new binary module is separate; the options-value hook consumes an existing options-liquidity buy proposal and cannot override a rejection.

### Settlement target and probability assumptions

Kalshi's [crypto-market explanation](https://help.kalshi.com/en/articles/13823838-crypto-markets) states that 15-minute contracts compare the final-minute reference-index average with the average before the opening time. The [CF Benchmarks feed specification](https://docs.kalshi.com/websockets/cfbenchmarks-value) distinguishes the trailing average from the quarter-hour settlement accumulation: the latter excludes the first boundary and includes the close tick, with counts from one through 60.

The helper models 60 equally weighted prints at close minus 59 seconds through close. An integer decision horizon determines the exact required known prefix. Missing or extra prints are rejected, and a partially known prefix must end at the supplied same-index current price. A feed adapter must establish actual timestamps, receipt timing, index identity and completeness; this mathematical helper cannot authenticate them.

Future prices follow a specified zero-drift arithmetic Brownian model. For future sample times `t_i`, the conditional average has:

```
mean = (known_print_sum + future_print_count * current_price) / 60
variance = sigma^2 * sum(min(t_i, t_j) for every future i,j) / 60^2
```

The implementation evaluates the equivalent weighted-increment formula. It does not treat the remaining price levels as independent. Cent rounding and strict versus inclusive comparisons are explicit. An exact deterministic half-cent tie remains unknown because the rounding tie-break convention is not established here.

This model omits jumps, time-varying volatility, estimated-volatility uncertainty, and cross-exchange basis error. Its output is a **conditional model probability**, not an empirically calibrated probability or confidence interval. Arithmetic Brownian motion can imply negative remote-tail prices; the approximation is intended for short-horizon research, not an unrestricted asset-price model.

### Executable cost and fee arithmetic

The [official orderbook format](https://docs.kalshi.com/getting_started/orderbook_responses) supplies YES and NO bids. Buying YES consumes the complementary NO bids, with ask `1 - NO_bid`; buying NO uses `1 - YES_bid`. The reviewer walks available levels, respects the unchanged limit, and rejects an insufficiently sized request instead of silently reducing it. It never substitutes midpoint prices for buys.

Prices and quantities remain decimal strings. [Current fixed-point documentation](https://docs.kalshi.com/getting_started/fixed_point_migration) makes the explicit `price_ranges` authoritative and allows fractional quantities where supported. The normalized input therefore requires `quantity_step` of `1` or `0.01`; this is a caller-resolved capability, not a claimed native Get Market field. Requests, depth and complementary prices must respect those declared grids.

The [fee rounding specification](https://docs.kalshi.com/getting_started/fee_rounding) describes six-decimal trade-fee rounding, balance alignment, an order-level rounding accumulator, and capped rebates. Direct-member balance precision is $0.0001; non-direct precision is $0.01. The helper implements that arithmetic for an explicit supplied coefficient and multiplier. The entry reviewer accepts a resolved standard quadratic taker schedule or an explicit zero coefficient, with effective and knowledge times. Event overrides, waivers, historical changes and membership precision must be resolved by the importer; the tool does not fetch or infer them.

For illustration, one $0.055 contract under coefficient 0.07 and multiplier 1 has model fee $0.00363825. Its six-decimal trade fee is $0.003639. With no prior rounding carry, the final fee is $0.0037 for a direct member and $0.005 for a non-direct member. These are arithmetic examples, not a current order recommendation.

Actual fragmentation is unknown. The review shows one-fill-per-price-level estimates and uses a conservative ceiling for admission: split into the declared minimum quantity and credit no rebates. This can be materially pessimistic for tiny fractional fills, especially under cent-aligned non-direct accounts. It is explicitly a bound, not a prediction of average fees. Capped rebates mean that assuming final accumulated rounding is always less than one precision unit is unsafe.

The admission inequality is:

```
quantity * conservative_side_probability
  - depth_weighted_purchase_cost
  - conservative_fee_bound
  - explicit_execution_buffer
  > 0 and >= requested_minimum_edge * quantity
```

For NO, the conservative side probability is `1 - upper_YES_probability`. The supplied probability interval represents stress scenarios, not statistical confidence. Buying at the actual ask already incorporates the spread; the implementation does not subtract it a second time. The additional buffer is a separate caller assumption.

All inputs remain unauthenticated. Quote and forecast age must be at most five seconds at the recorded decision, and availability cannot be in the future. This is a fixed engineering check, not a measured optimal threshold. Explicit market, forecast and book identities must agree. Budget and event-commitment checks use supplied numbers and do not inspect a real account. The single-entry reviewer has no persistent funds, depth or event-exposure ledger and cannot itself manage a portfolio.

### Transfer to the existing options model

The old options workflow already models fees and book admission. The addition is a separate expected-value decision layer: it combines supplied future executable-bid scenarios with the admitted purchase price, both contract fees, an execution buffer and a model-uncertainty haircut.

The bundled example uses a proposal produced by the existing strict liquidity gate: one option costing $100, with $101 in scenario-weighted future sale proceeds. At $0.65 per contract per side, net expected profit is **-$0.30**. A favorable gross expectation therefore fails the new value check. Those future bids and probabilities are fictional assumptions; passing this calculation would not establish their accuracy or eventual liquidity.

## Executed validation

**159 focused tests passed:** 76 new tests and 83 existing options regression tests. The independent fee-oracle test contains 400 seeded cases using exact `Fraction` arithmetic, without the production Decimal rounding helpers. Other tests cover correlated settlement variance, known-print prefixes, rounding boundaries, wrong market identity, stale/future information, fractional capability, price grids, fee fragmentation, event caps, duplicate windows, missing days, cohort dates, input mutation and immutable output publication.

One initial combined test invocation could not import a pre-existing test helper because the repository tests directory was not on the Python path. The recorded final command includes `PYTHONPATH=tests:.`; all 159 then passed. This was a runner-path issue, not a repaired trading engine defect.

Five offline example commands completed. A second run of the model probe produced **byte-identical JSON**. See the [validation receipt](research/kalshi_validation_2026_12_08.json) and [complete synthetic probe output](research/kalshi_model_probe_2026_12_08.json).

### Probability experiment results

The probe compares the settlement-average model with a terminal-price model using the same current index, strike, supplied volatility and horizon. Both use arithmetic Brownian assumptions so the comparison isolates the settlement target. It runs 5,760 independent synthetic windows in each of two prespecified processes, grouped into 60 fictional day blocks. There are 1,440 cases each at 10, 30, 60 and 300 seconds before close. No thresholds are fitted or selected from the outcomes.

Lower Brier score means lower average squared probability error. The paired interval resamples synthetic day blocks 2,000 times, with seed 20261208.

| Synthetic process | Terminal-price Brier | Settlement-average Brier | Relative reduction | Paired difference, candidate minus baseline, 95% interval |
|---|---:|---:|---:|---:|
| Process matches the stated Brownian assumptions | 0.132800 | 0.105946 | 20.22% | -0.026853; [-0.029739, -0.024054] |
| Actual volatility 1.5 times supplied; 15% probability of a fixed-magnitude future jump | 0.154254 | 0.137995 | 10.54% | -0.016259; [-0.019489, -0.012928] |

The aggregate improvement is **not universal**. Under the stress process at 60 seconds, the settlement model scores **0.219200**, worse than the terminal model's **0.209179**. At 300 seconds it also loses narrowly: 0.230889 versus 0.229475. Late known prints help in the aggregate, while volatility and jump misspecification can make an apparently sharper probability too confident.

The matched generator deliberately satisfies the candidate's assumptions. These results demonstrate target consistency and sensitivity, not real-market predictive superiority, Vitaegis outperformance, or trading profit. **No real market observations or P&L were included in this probe.**

## Reproduce

From the repository root with Python 3.11 or later, no new dependencies are needed:

```sh
PYTHONPATH=tests:. python -m unittest tests.test_kalshi_probability tests.test_kalshi_research tests.test_kalshi_fee_reference tests.test_kalshi_validation tests.test_options_value tests.test_kalshi_research_cli tests.test_options_liquidity tests.test_options_book_cli tests.test_options_public_engine tests.test_options_paired_review -v
python scripts/kalshi_model_probe.py
python scripts/kalshi_research.py entry --workspace examples/kalshi --input entry.synthetic.json --output reports/entry
python scripts/kalshi_research.py entry --workspace examples/kalshi --input high_win_negative_value.synthetic.json --output reports/high_win_negative_value
python scripts/kalshi_research.py probability --workspace examples/kalshi --input probability.synthetic.json --output reports/probability
python scripts/kalshi_research.py compare --workspace examples/kalshi --input comparison.synthetic.json --output reports/comparison
python scripts/kalshi_research.py options-value --workspace examples/kalshi --input options_value.synthetic.json --output reports/options_value
```

On Windows, the standalone unittest discovery commands also work; the combined legacy tests require the tests directory on `PYTHONPATH`. Each CLI command writes `review.json`, `report.html`, `attempt.json` and `completed.json` to a new output directory. Existing or partial output is preserved and cannot be overwritten. The examples are explicitly fictional and dated; they do not become current market observations when replayed.

The CLI freezes its actual registration clock. Decisions cannot be future-dated or older than twelve calendar months. New crypto comparisons use completed **UTC days**, with a declared cohort freeze before the first day. This leaves the existing stock-option session policy intact. A supplied freeze timestamp is not independent proof that a holdout was untouched. Unobserved planned days require an explicit zero-trade declaration; export gaps cannot silently become zero P&L. Source and output hashes are recorded, and network access is disabled for the offline CLI.

## What would establish a real improvement

The next useful evidence is a forward, synchronized recorded dataset containing the actual index observations and their availability times, official settlement labels, explicit market close times, executable book depth, fees effective at each decision, and all rejected/no-trade periods. The [historical-data documentation](https://docs.kalshi.com/getting_started/historical_data) exposes historical markets, candles and trades; those do not establish past queue position or full executable books. The [CF data passthrough](https://docs.kalshi.com/cfbenchmarks/rest-passthrough) requires authentication and applicable entitlement. No such account access was used here.

Freeze parameters using development data. Compare the unchanged baseline, settlement-aware model and market-probability baseline on later untouched windows. Use the midpoint only as a forecast benchmark, with actual asks/bids for trade economics. Evaluate calibration separately from after-cost returns, report all strategy variants examined, aggregate repeated entries by settlement event, and retain day or longer-block uncertainty when serial dependence warrants it. Report drawdown, exposure, fees, missing-data coverage and zero-trade periods alongside net results.

Ariadne has the new calculations and evaluation hooks needed for that study. It does not yet have the qualified synchronized history needed to conclude that either this extension or the linked bot has an investable edge.
