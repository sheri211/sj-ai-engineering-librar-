import importlib.util, pathlib, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("route_skills",ROOT/"scripts/route_skills.py")
MODULE=importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(MODULE)
class RouterTests(unittest.TestCase):
 def test_react(self): self.assertEqual(MODULE.route("Build a React form with hooks and async validation")["primary"],"react-engineering")
 def test_vehicle(self):
  r=MODULE.route("Investigate OBD DTC parsing for a vehicle ECU in SJ Maintenance"); self.assertEqual(r["primary"],"sj-maintenance-domain"); self.assertNotIn("sj-factory-inventory-domain",r["supporting"])
 def test_building(self): self.assertEqual(MODULE.route("Calculate recurring building service charge for tenant units")["primary"],"sj-building-domain")
 def test_factory(self): self.assertEqual(MODULE.route("Transfer raw material between warehouse locations with stock ledger")["primary"],"sj-factory-inventory-domain")
 def test_vague(self): self.assertEqual(MODULE.route("Make it better")["status"],"clarification_required")
 def test_conflicting_domains(self): self.assertEqual(MODULE.route("Transfer warehouse inventory and calculate building resident service charges")["status"],"clarification_required")
 def test_database_task_with_building_context(self): self.assertEqual(MODULE.route("Tune PostgreSQL indexes for a building invoice report")["primary"],"postgresql-engineering")
if __name__=="__main__": unittest.main()
