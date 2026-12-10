import unittest
from petrol_pump.config import DASHBOARD_DATA_DIR, DASHBOARD_LAYOUTS_DIR


class TestDashboardData(unittest.TestCase):
    def test_dashboard_paths(self):
        self.assertEqual(DASHBOARD_DATA_DIR.name, "data")
        self.assertEqual(DASHBOARD_DATA_DIR.parent.name, "dashboard")
        self.assertEqual(DASHBOARD_LAYOUTS_DIR.name, "layouts")
        self.assertTrue(DASHBOARD_LAYOUTS_DIR.exists())


if __name__ == "__main__":
    unittest.main()
