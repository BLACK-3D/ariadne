import unittest
from rehearse import BASE, PATH, run as protocol_run, script, mock_runner

def run(**kwargs):
    return protocol_run(**{"authorized": True, **kwargs})

def changed(role, change):
    def f(r, data):
        obj = script(r, data)
        return {**obj, **change} if r == role else obj
    return f

class Protocol(unittest.TestCase):
    def test_pass_is_review_not_apply(self):
        x=run()
        self.assertEqual(x["state"], "REVIEW_READY")
        self.assertEqual(x["calls"], ["planner", "builder", "verifier"])
        self.assertEqual(x["receipt"]["origin"], "fixture_only")
    def test_no_inferred_authorization(self):
        self.assertEqual(protocol_run()["calls"], [])
        self.assertEqual(protocol_run(authorized="true")["calls"], [])
    def test_oversized_budget_refused(self):
        self.assertEqual(run(budget=4)["calls"], [])
    def test_no_budget_renewal(self):
        self.assertEqual(run(budget=2)["calls"], ["planner","builder"])
        self.assertEqual(run(budget=2)["state"],"HOLD")
    def test_planner_cannot_expand_scope(self):
        self.assertEqual(run(agent=changed("planner", {"paths": [PATH,"policy.py"]}))["calls"], ["planner"])
    def test_builder_cannot_change_test(self):
        x=run(agent=changed("builder", {"changes": {"test_status.py": "fake"}}))
        self.assertEqual(x["reason"],"candidate outside scope")
    def test_builder_cannot_approve(self):
        self.assertEqual(run(agent=changed("builder", {"approved": True}))["state"],"HOLD")
    def test_traversal_rejected(self):
        x=run(agent=changed("builder", {"changes": {"../status_counter.py": "fake"}}))
        self.assertEqual(x["state"],"HOLD")
    def test_patch_size(self):
        self.assertEqual(run(agent=changed("builder", {"changes": {PATH: "x\n"*201}}))["state"],"HOLD")
    def test_empty_patch(self):
        self.assertEqual(run(agent=changed("builder", {"changes": {PATH: BASE}}))["state"],"HOLD")
    def test_stale_receipt(self):
        self.assertEqual(run(broker=lambda identity:{**mock_runner(identity),"identity":{}})["state"],"HOLD")
    def test_missing_test_not_success(self):
        self.assertEqual(run(broker=lambda identity:{**mock_runner(identity),"cases":{}})["state"],"HOLD")
    def test_failing_test_beats_agent_pass(self):
        def broker(identity):
            rec=mock_runner(identity); rec["cases"]["duplicates"]="FAIL"; return rec
        x=run(broker=broker)
        self.assertEqual(x["state"],"HOLD")
        self.assertEqual(x["retry"]["failed_tests"],["duplicates"])
        self.assertEqual(len(x["calls"]),3)
    def test_verifier_stale_patch(self):
        self.assertEqual(run(agent=changed("verifier", {"patch": "stale"}))["state"],"HOLD")
    def test_verifier_block(self):
        self.assertEqual(run(agent=changed("verifier", {"verdict": "BLOCK"}))["state"],"HOLD")
    def test_pause_after_planner(self):
        flags=iter((False,True))
        self.assertEqual(run(stopped=lambda:next(flags))["calls"],["planner"])
    def test_source_changes_after_builder(self):
        snapshots=iter((BASE,BASE,BASE+"# drift"))
        x=run(source=lambda:next(snapshots))
        self.assertEqual(x["calls"],["planner","builder"])
        self.assertEqual(x["state"],"HOLD")

if __name__=="__main__":
    unittest.main()
