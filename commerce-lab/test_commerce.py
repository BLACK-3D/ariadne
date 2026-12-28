import copy
import datetime as dt
import json
import subprocess
import sys
import unittest
from decimal import Decimal as D
from commerce import evaluate, fees, gtin
from make_examples import example, examples
DATE=dt.date(2026,12,28)
class CommerceTests(unittest.TestCase):
    def setUp(self): self.r=example()
    def run_row(self): return evaluate(self.r,DATE)
    def hold(self): self.assertEqual(self.run_row()["status"],"HOLD")
    def test_good(self):
        a=self.run_row(); self.assertEqual(a["status"],"REVIEW_CANDIDATE"); self.assertFalse(a["purchase_authorized"])
        self.assertEqual(a["modeled_total_commitment"],"80.40")
        self.assertEqual(a["base"]["units_sold"],21)
        self.assertEqual(a["base"]["lot_profit"],"151.65")
        self.assertEqual(a["stress"]["units_sold"],16)
        self.assertEqual(a["stress"]["lot_profit"],"47.44")
    def test_gtin_normalization(self): self.assertEqual(gtin("012345678905"),gtin("00012345678905"))
    def test_gtin_bad_check(self):
        self.r["marketplace"]["product"]["gtin"]="012345678906"; self.hold()
    def test_gtin_numeric_rejected(self):
        self.r["marketplace"]["product"]["gtin"]=12345678905; self.hold()
    def test_size_mismatch(self):
        self.r["marketplace"]["product"]["size"]="1"; self.assertEqual(self.run_row()["status"],"REJECT")
    def test_pack_mismatch(self):
        self.r["marketplace"]["product"]["pack_count"]=2; self.assertEqual(self.run_row()["status"],"REJECT")
    def test_variant_mismatch(self):
        self.r["marketplace"]["product"]["variant"]="other"; self.assertEqual(self.run_row()["status"],"REJECT")
    def test_condition_mismatch(self):
        self.r["marketplace"]["product"]["condition"]="used"; self.assertEqual(self.run_row()["status"],"REJECT")
    def test_fee_thresholds(self):
        self.assertEqual(fees(D("9.99"),True,1),(D(".80"),D("4.95")))
        self.assertEqual(fees(D("10"),True,1),(D(".80"),D("3.95")))
        self.assertEqual(fees(D("10.01"),True,1),(D("1.50"),D("3.95")))
    def test_2lb(self): self.assertEqual(fees(D("12"),False,2),(D("1.80"),D("4.95")))
    def test_out_of_scope_weight(self):
        self.r["marketplace"]["final_shipping_lb"]=4; self.hold()
    def test_unknown_hazmat(self):
        self.r["marketplace"]["hazmat"]="unknown"; self.hold()
    def test_stale(self):
        self.r["supplier"]["observed_on"]="2026-12-01"; self.hold()
    def test_future(self):
        self.r["supplier"]["observed_on"]="2026-12-29"; self.hold()
    def test_invalid_url(self):
        self.r["supplier"]["source"]="file:///etc/passwd"; self.hold()
    def test_unconfirmed_freight(self):
        self.r["freight_status"]="unknown"; self.hold()
    def test_zero_freight_estimated(self):
        self.r["inbound_freight"]="0"; self.r["freight_status"]="estimated"; self.hold()
    def test_missing_permission(self):
        self.r["marketplace"]["seller_eligibility"]="unknown"; self.hold()
    def test_missing_doc(self):
        self.r["supplier"]["resale_documents"]="unknown"; self.hold()
    def test_moq(self):
        self.r["supplier"]["moq"]=25; self.hold()
    def test_availability(self):
        self.r["supplier"]["available_qty"]=23; self.hold()
    def test_budget(self):
        self.r["capital_limit"]="79"; self.hold()
    def test_duplicate_day(self):
        self.r["stock_history"]=[self.r["stock_history"][-1]]*5; self.hold()
    def test_location_mismatch(self):
        self.r["stock_history"][0]["scope"]="ZIP 99999"; self.hold()
    def test_restock(self):
        self.r["stock_history"][-1]["status"]="in_stock"; self.hold()
    def test_conflicting_evidence(self):
        o=copy.deepcopy(self.r["stock_history"][-1]); o["status"]="in_stock"; self.r["stock_history"].append(o); self.hold()
    def test_stockout_not_demand(self):
        self.r["demand_evidence"]["kind"]="stockout_only"; self.hold()
    def test_demand_stale(self):
        self.r["demand_evidence"]["observed_on"]="2026-12-01"; self.hold()
    def test_unavailable_offer(self):
        self.r["marketplace"]["offer_status"]="out_of_stock"; self.hold()
    def test_demand_caps_sales(self):
        self.r["demand_evidence"]["conservative_units"]=4
        a=self.run_row(); self.assertEqual(a["base"]["units_sold"],4); self.assertEqual(a["status"],"REJECT")
    def test_stress_reject(self):
        self.r["stress_price_multiplier"]="0.5"
        a=self.run_row(); self.assertGreater(D(a["base"]["lot_profit"]),0); self.assertLess(D(a["stress"]["lot_profit"]),0); self.assertEqual(a["status"],"REJECT")
    def test_negative(self):
        self.r["prep_per_unit"]="-1"; self.hold()
    def test_nonfinite(self):
        self.r["supplier"]["unit_cost"]="NaN"; self.hold()
    def test_decimal_units(self):
        self.r["order_qty"]=24.5; self.hold()
    def test_explicit_missing(self):
        del self.r["return_reserve_per_sale"]; self.hold()
    def test_no_seller_rights_from_synthetic(self):
        for r in examples(): self.assertFalse(evaluate(r,DATE)["purchase_authorized"])
    def test_wrong_stock_product(self):
        self.r["stock_history"][0]["gtin"]="036000291452"; self.hold()
    def test_wrong_demand_product(self):
        self.r["demand_evidence"]["gtin"]="036000291452"; self.hold()
    def test_wrong_demand_scope(self):
        self.r["demand_evidence"]["scope"]="ZIP 99999"; self.hold()
    def test_stale_freight(self):
        self.r["cost_observed_on"]="2026-12-20"; self.hold()
    def test_price_fractional_cent(self):
        self.r["marketplace"]["price"]="9.999"; self.hold()
    def test_return_reserve_math(self):
        old=self.run_row()
        self.r["return_reserve_per_sale"]="1.50"
        new=self.run_row()
        self.assertEqual(D(old["base"]["lot_profit"])-D(new["base"]["lot_profit"]),D(21))
        self.assertEqual(D(old["stress"]["lot_profit"])-D(new["stress"]["lot_profit"]),D(16))
    def test_invalid_row(self): self.assertEqual(evaluate(None,DATE)["status"],"HOLD")
    def test_cli(self):
        output=subprocess.check_output([sys.executable,"commerce.py","examples.json","--as-of","2026-12-28"],text=True)
        result=json.loads(output); self.assertTrue(result["paper_only"])
        self.assertEqual([r["status"] for r in result["results"]],["REVIEW_CANDIDATE","REJECT","REJECT","HOLD"])
if __name__=="__main__": unittest.main()
