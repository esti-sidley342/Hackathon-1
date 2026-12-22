"""The Meal Planner desktop app (CustomTkinter). Start it with: python desktop_app.py"""


def load_tests(loader, tests, pattern):
    """Stop `python -m unittest` looking for tests inside this package (they live in
    test_desktop_app.py), so the tests still run where CustomTkinter isn't installed."""
    return tests
