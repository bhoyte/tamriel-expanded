import unittest

from engine import people


def pack(spare, done=10):
    return dict(production=dict(
        saw=dict(log_m3=0.3, board_m3=0.02),
        scenarios=dict(local=dict(saw_capacity_logs=100, forest_capacity_logs=done + spare, processed_logs=done, logs_per_shift=2.0)),
    ))


SPEC = dict(
    woodland=dict(saw=dict(boards_per_log=5, export_grade_share=1.0, usable_offcut_share_of_log=0.0)),
    seasonal=dict(operation=dict(shift_hours=4)),
    provisioning=dict(trade=dict(hours_per_day=8)),
    livelihood=dict(calendar=dict(mill_crew=2, harvest_worker_days_m3=0.4, splitting_handling_days_m3=0.6)),
)


class Lumber(unittest.TestCase):
    def test_price_covers_the_loss_and_the_wages_given_up(self):
        got = people.lumber(pack(20), SPEC, 100, 3)
        # 20 logs: 2 m3 of boards, 10 half-day shifts for two (10 days) and 6 m3 felled (6 days).
        self.assertEqual((got["spare_logs"], got["boards_m3"], got["work_days"]), (20, 2.0, 16))
        self.assertEqual(got["break_even_d_per_m3"], round((100 + 16 * 3) / 2))

    def test_saw_can_be_the_limit(self):
        self.assertEqual(people.lumber(pack(500), SPEC, 100, 3)["spare_logs"], 90)

    def test_no_spare_wood_gives_no_price(self):
        self.assertIsNone(people.lumber(pack(-5), SPEC, 100, 3)["break_even_d_per_m3"])


if __name__ == "__main__":
    unittest.main()
