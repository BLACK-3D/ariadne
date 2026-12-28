# Ariadne Commerce Lab — v0.1.0
**Paper-only wholesale resale research.** Standalone Python 3.10+ standard-library module; no network, credentials, purchases, seller registration, listing publication, or Ariadne runtime changes. It consumes operator-reviewed snapshots, not an automated feed or verified sales history. Status REVIEW_CANDIDATE means eligible for *manual research*, never a recommendation to purchase. Synthetic examples are explicitly labeled.

## Run
```
python make_examples.py
python -m unittest -v
python commerce.py examples.json --as-of 2026-12-28
```
Use the supplied JSON records as a schema template. Use real, current, lawful evidence for observed rows, preserving source URLs and observation dates. Replace all synthetic template values, including identifiers, with verified inputs. Dates are explicit; no system clock dependence. GTIN check-digit validation and zero-padding do not prove that a seller's claim is authentic. Product size/unit, condition, variant, and pack count must also agree. Record the final rounded shipping weight (including packing) rather than the net ounces of the contents.

## Decision model
1. Match canonical GTIN-14, brand, variant, size, unit, condition and pack quantity.
2. Require fresh supplier and marketplace offers, a confirmed landed freight estimate, supplier minimum and available quantity, product eligibility and resale documentation. The input is a human assertion, not a verification API. Freshness windows are an intentionally conservative local policy, not Walmart rules.
3. Require at least three recent consecutive calendar days of observed first-party stockout for the same GTIN and scope (e.g., same ZIP and fulfillment channel), no conflicts. Duplicate observations never count as additional days. This is **a lead indicator, not proof of demand**. Require separately evidenced conservative sales volume for the exact product/scope/horizon.
4. Include quantity × purchase and prep costs, total inbound freight, fixed costs and storage for **every purchased unit**. Deduct referral fees, WFS, ads and modeled net return losses for each sale. Price and units sold are stressed; unsold salvage net of liquidation costs is separately entered (use zero absent evidence). Assumes no revenue from returned units except as already captured in net return-loss reserve. Include sales tax not recoverable, insurance and other cash outlays in costs as applicable. Income taxes, opportunity costs and payment delays are not explicitly modeled; add them separately before any live decision.
5. Hold if eligibility/evidence/capital checks fail. Reject a mismatched product or nonpositive modeled base/stress lot profit. No output grants purchasing permission. No portfolio allocation or price automation in v0.1.

For lot quantity N and sold quantity S (capped by the independently evidenced conservative sales estimate):
```
net receipt per sale = price – referral – WFS – ads – return reserve
lot cost             = N * (unit cost + prep + storage) + freight + fixed
lot profit           = S * net receipt + (N - S) * net salvage - lot cost
lot ROI              = lot profit / lot cost
```
Capital limit includes all modeled lot costs, including storage. The stress scenario lowers price and sell-through simultaneously; this is a deterministic sensitivity, not a forecast or probability distribution. Separate each listing/location scope. A conservative scenario does not guarantee an actual result.

## Fee scope
Only **Beauty, Health & Personal Care** standard WFS, final rounded shipping weights 1–3 lb, no additional oversized or unusual fees. Snapshot checked 2026-12-28:
- [Walmart Marketplace pricing](https://marketplace.walmart.com/pricing/) — referral 8% at <=$10, 15% above $10; standard fulfillment $3.45/$4.95/$5.45 for 1/2/3 lb; $0.50 hazardous material surcharge if applicable and $1 surcharge under $10.
- [Marketplace qualifications](https://marketplace.walmart.com/about-walmart-marketplace/) — business verification, prior selling history, valid IDs, compliant catalog, returns-capable fulfillment.
- [NexDeal product](https://nexdeal.com/shop/amazon-fba-customers/b0cgrybb1j/) — public observed 1 oz AXE Black Vanilla travel spray, $3.99, MOQ 504, shipping excluded, all sales final, no manufacturer authorization letters. Seller eligibility and actual freight unverified.
- [Walmart 2.9 oz example](https://www.walmart.com/ip/18337810014) — observed $7.98; [4 oz listing](https://www.walmart.com/ip/2516562451) — different size. Neither is evidence of the 1 oz resale price. No exact GTIN match or real verified demand here.

Case receipt: 504 × $3.99 = $2,010.96 before freight. If a **hypothetical** 1 oz aerosol were sold at $7.98 via standard <=1 lb WFS, referral $0.64, fulfillment $4.95, cost $3.99, modeled loss **$1.60 per unit** before inbound freight/other costs. This is not a measured 1 oz marketplace price or proof of sale. Real AXE opportunity: **HOLD**, no purchase.

## Validation
44 offline unit and end-to-end CLI checks pass, including exact product rejection, UPC/GTIN integrity, fee discontinuities at $10, stale/future evidence, conflicting stock reports, scope/GTIN mismatches, missing sales data and paperwork, quantity/availability/capital gates, return cost, stress losses, and deterministic sample output. Four fictional examples: one research candidate, two rejects, one hold. Local run Python 3.12.16; no live feed or deployment. See sample-output.json and test-results.txt. The sample passing case is not an actual product or a profit claim.

## Next
Validate supplier catalog against authorized marketplace data or manually reviewed public offers. Add legitimate demand evidence, fee category validation, historical snapshots and a cash-flow/time-to-payment model. Use only authorized feeds and comply with access limits. Read-only research only until explicit review of seller eligibility, identity, business formation, budget and stock handling; never buy or list from this module.
