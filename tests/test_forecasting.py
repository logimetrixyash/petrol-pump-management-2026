import unittest
from petrol_pump.config import FORECASTS_DIR
from petrol_pump.forecasting.models import FORECAST_DAYS, HOLDOUT, MODEL_COLS, SEED


class TestForecasting(unittest.TestCase):
    def test_forecasts_dir_location(self):
        self.assertEqual(FORECASTS_DIR.name, "forecasts")
        self.assertEqual(FORECASTS_DIR.parent.name, "reports")

    def test_model_constants(self):
        self.assertEqual(SEED, 42)
        self.assertEqual(HOLDOUT, 14)
        self.assertEqual(FORECAST_DAYS, 31)
        self.assertEqual(len(MODEL_COLS), 5)


if __name__ == "__main__":
    unittest.main()
