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



class Room(unittest.TestCase):
    def test_floor_follows_volume_height_and_aisles(self):
        cfg = dict(charcoal_kg_m3=250, room=dict(share_used=0.5, grain_depth_m=1, goods_height_m=2, goods_kg_m3=400, hay_height_m=2, charcoal_height_m=1, board_stack_m=0.2, board_gap_m=0.05, log_share_used=0.5, horse_m=[2, 4]))
        spec = dict(
            provisioning=dict(traffic=dict(wheat_bulk_kg_m3=700, hay_bulk_kg_m3=100)),
            woodland=dict(saw=dict(finished_board_m=[4, 0.25, 0.05], boards_per_log=2, log_length_m=4, log_diameter_m=0.5)),
        )
        peak = dict(wheat=700, oats=800, hay=1000, iron=999)
        local = dict(forge_charcoal_kg=500, stack_footprint_m2=10, local_logs=5)
        got = people.room(peak, local, dict(resident=1, visiting_in_season=2.0, pack_string=4), spec, cfg)
        want = dict(wheat=2, oats_and_foods=2, hay=10, charcoal=4, firewood=20, boards=10, logs=20, stables=24, pack_string_ties=32)
        self.assertEqual(got, want | dict(total=sum(want.values())))


if __name__ == "__main__":
    unittest.main()
