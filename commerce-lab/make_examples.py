import json
from copy import deepcopy
from pathlib import Path
def example():
    product={"gtin":"012345678905","brand":"Fictional Lab Brand","variant":"example","size":"4","unit":"oz","condition":"new","pack_count":1}
    # All example.com evidence is synthetic; no actual sales or availability.
    return {"id":"fictional-good","input_basis":"synthetic","scope":"ZIP 00000",
      "supplier":{"source":"https://example.com/supplier","observed_on":"2026-12-28","product":product,"unit_cost":"2.00","moq":24,"available_qty":120,"resale_documents":"verified"},
      "marketplace":{"source":"https://example.com/marketplace","observed_on":"2026-12-28","product":deepcopy(product),"price":"18.00","category":"beauty_health_personal_care","fulfillment":"WFS_STANDARD","hazmat":False,"final_shipping_lb":1,"offer_status":"available","seller_eligibility":"confirmed"},
      "order_qty":24,"inbound_freight":"12","prep_per_unit":"0.25","other_fixed_cost":"12","storage_per_unit":"0.10","return_reserve_per_sale":"0.50","ads_per_sale":"0.30","unsold_net_salvage_per_unit":"0",
      "freight_status":"confirmed","cost_observed_on":"2026-12-28","cost_evidence_source":"https://example.com/freight","base_sellthrough":"0.90","stress_sellthrough":"0.70","stress_price_multiplier":"0.8","capital_limit":"100",
      "demand_evidence":{"source":"https://example.com/demand","kind":"verified_sales_history","gtin":product["gtin"],"scope":"ZIP 00000","conservative_units":24,"horizon_days":30,"observed_on":"2026-12-28"},
      "stock_history":[{"source":"https://example.com/stock/"+str(d),"scope":"ZIP 00000","retailer":"Walmart first party","gtin":product["gtin"],"date":f"2026-12-{d}","status":"out_of_stock"} for d in (26,27,28)]}
def examples():
    a=example(); b=deepcopy(a); b["id"]="fictional-size-mismatch"; b["marketplace"]["product"]["size"]="1"
    c=deepcopy(a); c["id"]="fictional-thin-margin"; c["marketplace"]["price"]="7.98"; c["supplier"]["unit_cost"]="3.99"; c["marketplace"]["hazmat"]=True
    d=deepcopy(a); d["id"]="fictional-stockout-only"; d["demand_evidence"]["kind"]="stockout_only"
    return [a,b,c,d]
if __name__=="__main__":
    Path("examples.json").write_text(json.dumps(examples(),indent=2)+"\n")
