"""Run with: python -m unittest discover tests"""
import json
import sys
import unittest
from pathlib import Path

import joblib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from train_model import MARKET_PATH, METRICS_PATH, MODEL_PATH, load_and_clean  # noqa: E402
from valuation import validate, value_car  # noqa: E402

GOOD = {"brand": "Hyundai", "model": "Creta", "year": 2021, "km": 42500, "fuel": "Diesel", "gear": "Automatic", "owners": 0}


class Valuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
        cls.market = json.loads(MARKET_PATH.read_text(encoding="utf-8"))
        cls.model = joblib.load(MODEL_PATH)
        cls.listings, _ = load_and_clean()

    def test_every_offered_car_can_be_priced(self):
        for brand, models in self.metrics["form"].items():
            for model, info in models.items():
                car, errors = validate({"brand": brand, "model": model, "year": info["years"][1], "km": 30000,
                                        "fuel": info["fuels"][0], "gear": info["gears"][0], "owners": 0}, self.metrics)
                self.assertEqual(errors, {}, (brand, model))
                v = value_car(car, self.model, self.metrics, self.listings)
                self.assertTrue(0 < v["low"] < v["price"] < v["high"], (brand, model, v["price"]))
                json.dumps(v, allow_nan=False)

    def test_bad_input_is_refused(self):
        for change, field in [({"brand": "Nope"}, "brand"), ({"model": "Nope"}, "model"), ({"year": 1990}, "year"),
                              ({"year": float("nan")}, "year"), ({"km": 50}, "km"), ({"km": "42500"}, "km"),
                              ({"km": True}, "km"), ({"fuel": "Steam"}, "fuel"), ({"gear": None}, "gear"), ({"owners": 4}, "owners")]:
            clean, errors = validate({**GOOD, **change}, self.metrics)
            self.assertIsNone(clean)
            self.assertIn(field, errors)
        self.assertIn("form", validate("not a car", self.metrics)[1])

    def test_winner_is_chosen_by_cross_validation(self):
        best = max(self.metrics["models"], key=lambda m: m["cv_r2"])
        self.assertEqual(best["model"], self.metrics["selected"])

    def test_no_physical_car_appears_twice(self):
        key = ["brand", "model", "year", "km_driven", "fuel", "transmission"]
        self.assertFalse(self.listings.duplicated(key).any())

    def test_market_numbers_match_the_listings(self):
        o = self.market["overview"]
        self.assertEqual(o["listings"], len(self.listings))
        self.assertEqual(o["median_price"], int(self.listings["selling_price"].median()))


if __name__ == "__main__":
    unittest.main()
