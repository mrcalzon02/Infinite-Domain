import unittest

from lostcities_floor_contract import fixed_normal_floors


class FixedFloorContractTests(unittest.TestCase):
    def test_city_includes_top_band(self):
        self.assertEqual(fixed_normal_floors(3, False), 2)
        self.assertEqual(fixed_normal_floors(2, False), 1)

    def test_scattered_has_no_extra_top(self):
        self.assertEqual(fixed_normal_floors(3, True), 3)
        self.assertEqual(fixed_normal_floors(1, True), 1)

    def test_empty_and_one_band_city_fail_explicitly(self):
        for bands, scattered in [(0, True), (0, False), (1, False)]:
            with self.assertRaises(ValueError):
                fixed_normal_floors(bands, scattered)


if __name__ == "__main__":
    unittest.main()
