import unittest
from petrol_pump.config import CHARTS_DIR
from petrol_pump.pipeline.analysis import load_clean_data


class TestAnalysis(unittest.TestCase):
    def test_charts_dir_location(self):
        self.assertEqual(CHARTS_DIR.name, "charts")
        self.assertEqual(CHARTS_DIR.parent.name, "reports")

    def test_load_clean_data_callable(self):
        self.assertTrue(callable(load_clean_data))


if __name__ == "__main__":
    unittest.main()
