"""Tests for data module."""

import pytest

from indy_bot.data import DRIVERS, WINNERS


class TestDrivers:
    def test_drivers_count(self):
        assert len(DRIVERS) == 33

    def test_drivers_have_required_fields(self):
        for code, driver in DRIVERS.items():
            assert "name" in driver
            assert "team" in driver
            assert "number" in driver
            assert "pos" in driver
            assert "image" in driver

    def test_drivers_positions_sequential(self):
        positions = sorted([d["pos"] for d in DRIVERS.values()])
        assert positions == list(range(1, len(positions) + 1))

    def test_driver_codes_unique(self):
        codes = list(DRIVERS.keys())
        assert len(codes) == len(set(codes))

    def test_rosenqvist_is_2026_winner(self):
        winner_2026 = [w for w in WINNERS if w["year"] == 2026]
        assert len(winner_2026) == 1
        assert "Розенквист" in winner_2026[0]["driver"]


class TestWinners:
    def test_winners_count(self):
        assert len(WINNERS) >= 110

    def test_winners_years_ordered(self):
        years = [w["year"] for w in WINNERS]
        assert years == sorted(years)

    def test_winners_have_required_fields(self):
        for w in WINNERS:
            assert "year" in w
            assert "driver" in w

    def test_no_future_years(self):
        current_year = 2026
        for w in WINNERS:
            assert w["year"] <= current_year

    def test_war_years_marked(self):
        war_years = [1917, 1918, 1942, 1943, 1944, 1945]
        for year in war_years:
            winner = [w for w in WINNERS if w["year"] == year]
            assert len(winner) == 1
            assert "не проводилась" in winner[0]["driver"]
