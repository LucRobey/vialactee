"""Tests for the room-bounds adapter (config/room_bounds.py) and the engine setter."""
import unittest
from unittest.mock import patch

import transitions.engine as TE
from config.room_bounds import compute_room_bounds


class TestRoomBounds(unittest.TestCase):
    def test_bounds_computed_from_layout(self):
        layout = ({"segs_1": [
            {"name": "a", "start": {"x": 10, "y": 5}, "step": {"x": 2, "y": 0}, "size": 50},
            {"name": "b", "start": {"x": 0, "y": 0}, "step": {"x": 0, "y": 3}, "size": 80},
        ]})
        with patch("config.room_bounds.load_layout", return_value=layout):
            self.assertEqual(compute_room_bounds({}), (110, 240))

    def test_missing_file_returns_none(self):
        with patch("config.room_bounds.load_layout", side_effect=OSError):
            self.assertIsNone(compute_room_bounds({}))

    def test_engine_setter_applies_and_ignores_invalid(self):
        old = (TE.ROOM_MAX_X, TE.ROOM_MAX_Y)
        self.addCleanup(TE.set_room_bounds, *old)
        TE.set_room_bounds(100, 50)
        self.assertEqual((TE.ROOM_MAX_X, TE.ROOM_MAX_Y), (100, 50))
        TE.set_room_bounds(0, -1)
        self.assertEqual((TE.ROOM_MAX_X, TE.ROOM_MAX_Y), (100, 50))


if __name__ == "__main__":
    unittest.main()
