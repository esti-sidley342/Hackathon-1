"""
Tests for exercise.py and exercise in the calorie calculation.
Run with:  python -m unittest -v
"""

import unittest

from calorie_calculator import calculate_goal_target, estimate_maintenance, estimate_maintenance_with_routine
from exercise import EXERCISE_TYPES, LIFESTYLES, Exercise, ExerciseRoutine

WEIGHTS = "Weight training"
RUN = "Running"


class TestExercise(unittest.TestCase):
    def test_met_lookup(self):
        self.assertEqual(Exercise(WEIGHTS, "general (8-15 reps)", 3, 60).met, 3.5)
        self.assertEqual(Exercise(RUN, "10-minute mile (6 mph)", 2, 30).met, 9.3)

    def test_net_calories(self):
        # (3.5 - 1) x 72 kg x 1 hour = 180 kcal above resting
        self.assertEqual(Exercise(WEIGHTS, "general (8-15 reps)", 3, 60).kcal_per_session(72), 180)
        # (8.5 - 1) x 72 x 0.75 h = 405
        run = Exercise(RUN, "12-minute mile (5 mph)", 3, 45)
        self.assertEqual(run.kcal_per_session(72), 405)
        self.assertEqual(run.kcal_per_week(72), 1215)

    def test_heavier_people_burn_more(self):
        e = Exercise("Cycling", "moderate, 12-14 mph", 2, 60)
        self.assertGreater(e.kcal_per_session(90), e.kcal_per_session(60))

    def test_validation(self):
        with self.assertRaises(ValueError):
            Exercise("Skydiving", "general", 1, 30)
        with self.assertRaises(ValueError):
            Exercise(WEIGHTS, "extreme", 1, 30)
        with self.assertRaises(ValueError):
            Exercise(WEIGHTS, "general (8-15 reps)", 0, 30)
        with self.assertRaises(ValueError):
            Exercise(WEIGHTS, "general (8-15 reps)", 3, 2)

    def test_every_type_has_valid_mets(self):
        for kind, options in EXERCISE_TYPES.items():
            for intensity, (met, code) in options.items():
                self.assertGreater(met, 1, kind)
                self.assertEqual(len(code), 5)


class TestRoutine(unittest.TestCase):
    def routine(self):
        return ExerciseRoutine(LIFESTYLES[0][0], [Exercise(WEIGHTS, "general (8-15 reps)", 3, 60),
                                                  Exercise(RUN, "12-minute mile (5 mph)", 3, 45)])

    def test_weekly_and_daily(self):
        r = self.routine()
        self.assertEqual(r.kcal_per_week(72), 1755)
        self.assertEqual(r.kcal_per_day(72), 251)
        self.assertEqual(r.minutes_per_week(), 315)

    def test_protein(self):
        self.assertEqual(self.routine().protein_range_g(72), (101, 144))       # strength training 3x
        self.assertEqual(ExerciseRoutine().protein_range_g(72), (58, 58))     # no exercise: 0.8 g/kg
        light = ExerciseRoutine(exercises=[Exercise("Yoga", "hatha, general", 1, 30)])
        self.assertEqual(light.protein_range_g(72), (58, 58))

    def test_save_and_load(self):
        r = self.routine()
        copy = ExerciseRoutine.from_dict(r.to_dict())
        self.assertEqual(copy.to_dict(), r.to_dict())

    def test_load_skips_bad_entries(self):
        r = ExerciseRoutine.from_dict({"lifestyle": "nonsense", "exercises": [
            {"kind": "Swimming", "intensity": "fast, vigorous laps", "sessions_per_week": 2, "minutes": 30},
            {"kind": "Juggling", "intensity": "?", "sessions_per_week": 1, "minutes": 10}]})
        self.assertEqual(r.lifestyle, LIFESTYLES[0][0])
        self.assertEqual(len(r.exercises), 1)

    def test_exercises_list_is_a_copy(self):
        r = self.routine()
        r.exercises.clear()
        self.assertEqual(len(r.exercises), 2)


class TestMaintenanceWithExercise(unittest.TestCase):
    def test_example_person(self):
        r = ExerciseRoutine(LIFESTYLES[0][0], [Exercise(WEIGHTS, "general (8-15 reps)", 3, 60),
                                               Exercise(RUN, "12-minute mile (5 mph)", 3, 45)])
        base = estimate_maintenance_with_routine("female", 72, 165, 32, r)
        # BMR 1430 x 1.2 = 1716, + 251 exercise = 1967 -> 1970
        self.assertEqual(base["maintenance"], 1970)
        self.assertEqual(base["exercise"], 251)
        target = calculate_goal_target("female", base["maintenance"], base["bmi"], "lose", -500)
        self.assertEqual(target["target"], 1480)

    def test_more_exercise_more_calories(self):
        none = estimate_maintenance_with_routine("male", 80, 180, 30, ExerciseRoutine())
        some = estimate_maintenance_with_routine(
            "male", 80, 180, 30, ExerciseRoutine(exercises=[Exercise("HIIT", "moderate", 3, 30)]))
        self.assertGreater(some["maintenance"], none["maintenance"])

    def test_old_way_still_works(self):
        self.assertEqual(estimate_maintenance("male", 80, 180, 30, 1.55)["maintenance"], 2760)


if __name__ == "__main__":
    unittest.main()
