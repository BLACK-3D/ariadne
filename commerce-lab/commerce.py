"""Ariadne Commerce Lab — offline, research-only inventory underwriting."""
import argparse
import datetime as dt
import json
import re
from decimal import Decimal as D, ROUND_FLOOR, ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlparse

VERSION = "0.1.0"
CENT = D(".01")
def money(value):
    return str(value.quantize(CENT, rounding=ROUND_HALF_UP))
def dec(x):
    if isinstance(x, bool):
        raise ValueError("boolean is not numeric")
    v = D(str(x))
    if not v.is_finite() or v < 0:
        raise ValueError("non-finite or negative numeric field")
    return v
def integer(x):
    v = dec(x)
    if v != v.to_integral_value():
        raise ValueError("non-integer count")
    return int(v)
def day(x):
    return dt.date.fromisoformat(x)
def source(x):
    u = urlparse(x)
    if u.scheme != "https" or not u.hostname or u.username or u.password:
        raise ValueError("HTTPS evidence URL required")
    return x
def gtin(x):
    if not isinstance(x, str) or not re.fullmatch(r"[0-9]{8}|[0-9]{12}|[0-9]{13}|[0-9]{14}", x):
        raise ValueError("GTIN must be a string of 8, 12, 13 or 14 digits")
    if set(x) == {"0"} or sum(int(d)*(3 if i%2==0 else 1) for i,d in enumerate(reversed(x[:-1]))) % 10 != (-int(x[-1])) % 10:
        raise ValueError("invalid GTIN check digit")
    return x.zfill(14)
def identity(x):
    fields = ("brand", "variant", "size", "unit", "condition")
    labels = tuple(x[k].strip().casefold() for k in fields)
    if any(not a for a in labels) or integer(x["pack_count"]) < 1:
        raise ValueError("incomplete product identity")
    return gtin(x["gtin"]), *labels, integer(x["pack_count"])
def fees(price, hazmat, weight):
    """Walmart beauty/health/personal care standard WFS fee schedule snapshot.
    weight is FINAL rounded shipping weight supplied by operator, not product ounces."""
    if not 1 <= weight <= 3:
        raise ValueError("v0.1 supports final rounded shipping weights 1–3 lb only")
    base = {1:D("3.45"),2:D("4.95"),3:D("5.45")}[weight]
    referral = price * (D(".08") if price <= 10 else D(".15"))
    return referral.quantize(CENT, rounding=ROUND_HALF_UP), base + (D(".50") if hazmat else 0) + (D("1") if price < 10 else 0)
def evaluate(row, as_of):
    """Return audit-ready screen; REVIEW_CANDIDATE never authorizes purchasing."""
    ident = str(row.get("id","unnamed")) if isinstance(row,dict) else "invalid-row"
    try:
        return _evaluate(row, as_of)
    except (ValueError, TypeError, KeyError, AttributeError, ArithmeticError, OverflowError) as e:
        return {"id":ident,"status":"HOLD","reasons":["invalid or incomplete input: "+str(e)],"purchase_authorized":False}

def _evaluate(r, as_of):
    reasons=[]
    supplier, listing = r["supplier"], r["marketplace"]
    source(supplier["source"]); source(listing["source"])
    supplier_id, listing_id = identity(supplier["product"]), identity(listing["product"])
    if supplier_id != listing_id:
        return {"id":r["id"],"status":"REJECT","reasons":["exact GTIN/variant/size/pack/condition mismatch"],"purchase_authorized":False}
    if listing["category"] != "beauty_health_personal_care" or listing["fulfillment"] != "WFS_STANDARD":
        raise ValueError("unsupported fee category or fulfillment method")
    if type(listing["hazmat"]) is not bool:
        raise ValueError("hazmat status must be confirmed true/false")
    if supplier_id[5] != "new":
        reasons.append("condition is not new")
    for obj in (supplier, listing):
        age=(as_of-day(obj["observed_on"])).days
        if not 0<=age<=3:
            reasons.append("stale or future-dated offer evidence")
    if listing["seller_eligibility"] != "confirmed" or supplier["resale_documents"] != "verified":
        reasons.append("seller and brand/product eligibility or resale documents unverified")
    if listing["offer_status"] != "available":
        reasons.append("no available comparable offer")
    if not r["scope"].strip():
        reasons.append("missing location scope")
    n=integer(r["order_qty"]); moq=integer(supplier["moq"]); available=integer(supplier["available_qty"])
    if not n or not moq or n<moq or n>available:
        reasons.append("order quantity outside supplier MOQ/availability")
    c=dec(supplier["unit_cost"]); p=dec(listing["price"]); freight=dec(r["inbound_freight"])
    if p.quantize(CENT)!=p:
        raise ValueError("sale price must be specified in whole cents")
    if c<=0 or p<=0 or not n:
        raise ValueError("positive unit cost, sale price and lot quantity required")
    prep=dec(r["prep_per_unit"]); fixed=dec(r["other_fixed_cost"])
    storage=dec(r["storage_per_unit"]); return_loss=dec(r["return_reserve_per_sale"]); ad=dec(r["ads_per_sale"])
    salvage=dec(r["unsold_net_salvage_per_unit"])
    stress_multiplier=dec(r["stress_price_multiplier"]); stress_sellthrough=dec(r["stress_sellthrough"])
    base_sellthrough=dec(r["base_sellthrough"]); cap=dec(r["capital_limit"])
    if not (0<stress_multiplier<=1 and 0<=stress_sellthrough<=base_sellthrough<=1 and salvage<=c):
        raise ValueError("invalid stress/quantity assumptions or salvage above cost")
    source(r["cost_evidence_source"])
    if r["freight_status"]!="confirmed" or not 0<=(as_of-day(r["cost_observed_on"])).days<=3:
        reasons.append("landed freight not confirmed")
    if r["input_basis"] not in ("synthetic","observed"):
        raise ValueError("input_basis must be synthetic or observed")
    # Scope-matched, independent dates only, no implication that stockout proves sales.
    history=r["stock_history"]
    by_day={}
    for o in history:
        source(o["source"])
        if o["scope"]!=r["scope"] or o["retailer"]!="Walmart first party" or gtin(o["gtin"]) != supplier_id[0]:
            continue
        date=day(o["date"])
        if not 0 <= (as_of-date).days <= 14:
            continue
        if o["status"] not in ("out_of_stock","in_stock"):
            raise ValueError("invalid stock status")
        by_day.setdefault(date,set()).add(o["status"])
    conflict=any(len(x)>1 for x in by_day.values())
    days=sorted(by_day)
    # Consecutive observed calendar days ending at latest observation.
    streak=0
    if days and (as_of-days[-1]).days<=1:
        pointer=days[-1]
        while by_day.get(pointer)=={"out_of_stock"}:
            streak+=1; pointer-=dt.timedelta(days=1)
    if conflict or streak<3:
        reasons.append("stockout needs three consecutive recent scope-matched dates with no conflicts")
    demand=r["demand_evidence"]; source(demand["source"])
    estimate=integer(demand["conservative_units"])
    horizon=integer(demand["horizon_days"])
    if demand["kind"]!="verified_sales_history" or gtin(demand["gtin"])!=supplier_id[0] or demand["scope"]!=r["scope"] or not 0< horizon<=90 or not 0<estimate or not 0<=(as_of-day(demand["observed_on"])).days<=14:
        reasons.append("independent recent sales velocity evidence missing")
    qty_base=min(estimate, int((D(n)*base_sellthrough).to_integral_value(rounding=ROUND_FLOOR)))
    qty_stress=min(estimate,int((D(n)*stress_sellthrough).to_integral_value(rounding=ROUND_FLOOR)))
    upfront=D(n)*(c+prep)+freight+fixed
    total=upfront+D(n)*storage
    weight=integer(listing["final_shipping_lb"])
    def scenario(price, sold):
        ref,wfs=fees(price,listing["hazmat"],weight)
        per=price-ref-wfs-ad-return_loss
        contribution=per-c-prep-storage-freight/D(n)-fixed/D(n)
        profit=D(sold)*per+D(n-sold)*salvage-total
        return {"price":money(price),"units_sold":sold,"referral_fee":money(ref),"fulfillment_fee":money(wfs),"net_receipt_per_sale":money(per),"full_sellthrough_margin_per_unit":money(contribution),"lot_profit":money(profit),"lot_roi":str((profit/total*100).quantize(D(".01"))) if total else None}, profit
    base, bp=scenario(p,qty_base)
    stress,sp=scenario((p*stress_multiplier).quantize(CENT),qty_stress)
    if total>cap:
        reasons.append("total modeled commitment exceeds capital limit")
    if bp<=0 or sp<=0:
        reasons.append("nonpositive base or stress lot profit")
    # Even an otherwise passing simulated case remains paper-only.
    status="REVIEW_CANDIDATE" if not reasons else ("REJECT" if bp<=0 or sp<=0 else "HOLD")
    return {"id":r["id"],"status":status,"input_basis":r["input_basis"],"purchase_authorized":False,
        "reasons":reasons,"gtin14":supplier_id[0],"stockout_streak_observed_days":streak,
        "lot_size":n,"upfront_commitment":money(upfront),"modeled_total_commitment":money(total),
        "base":base,"stress":stress,"sources":[supplier["source"],listing["source"],r["cost_evidence_source"],demand["source"],*sorted({o["source"] for o in history})]}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path); ap.add_argument("--as-of", required=True, type=day)
    args=ap.parse_args()
    payload=json.loads(args.input.read_text(encoding="utf-8"))
    results=[evaluate(row,args.as_of) for row in payload]
    print(json.dumps({"version":VERSION,"as_of":str(args.as_of),"paper_only":True,"results":results},indent=2))
if __name__=="__main__":
    main()
