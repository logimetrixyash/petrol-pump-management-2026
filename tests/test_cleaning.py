import unittest
import pandas as pd

from petrol_pump.config import PROCESSED_DATA_DIR, RAW_DATA_DIR, REPORTS_DIR
from petrol_pump.pipeline.cleaning import fix_dtypes


class TestCleaning(unittest.TestCase):
    def test_config_paths_are_structured(self):
        self.assertEqual(RAW_DATA_DIR.name, "raw")
        self.assertEqual(PROCESSED_DATA_DIR.name, "processed")
        self.assertEqual(REPORTS_DIR.name, "reports")

    def test_fix_dtypes_parses_numbers_and_dates(self):
        df = pd.DataFrame({
            "Date": ["2026-08-30", "2026-08-31"],
            "Amount": ["1,250.50", "2,000.00"],
            "Count": ["10", "20"],
        })
        cleaned = fix_dtypes(df, numeric_cols=["Amount"], int_cols=["Count"], date_col="Date")
        self.assertTrue(pd.api.types.is_datetime64_any_dtype(cleaned["Date"]))
        self.assertAlmostEqual(cleaned["Amount"].iloc[0], 1250.50)
        self.assertEqual(int(cleaned["Count"].iloc[1]), 20)


if __name__ == "__main__":
    unittest.main()
