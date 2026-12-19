"""Regression coverage for initialization failures and screenshot pixel extraction."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from agqe import Engine
from diversity import DiversityArchive
from evidence import EvidenceFactory
from integrated import IntegratedFactory
from persistent import PersistentExperiment
from screenshots import load_screenshot


class ResourceLifecycleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.path = self.root / "journal.db"

    def journal(self, revision):
        return PersistentExperiment(
            Engine({"x": (0, 1)}, {"quality": 1}, ["playable"]),
            self.path, profile="fps", revision=revision,
        )

    def assert_closed_on_failure(self, construct, error, message):
        db = sqlite3.connect(self.path)
        self.addCleanup(db.close)
        with patch("persistent.sqlite3.connect", return_value=db):
            with self.assertRaisesRegex(error, message):
                construct()
        with self.assertRaises(sqlite3.ProgrammingError):
            db.execute("SELECT 1")

    def factory(self, factory_type, initial):
        return factory_type(
            "fps", DiversityArchive("fps", ["x"]), {"x": (0, 1)},
            initial, self.path, "demo", lambda p, s: {},
        )

    def test_incompatible_journal_releases_connection(self):
        self.journal("original").close()
        self.assert_closed_on_failure(
            lambda: self.journal("different"), ValueError, "Incompatible journal",
        )

    def test_invalid_integrated_parameters_release_connection(self):
        self.assert_closed_on_failure(
            lambda: self.factory(IntegratedFactory, {"x": 2}),
            ValueError, "Invalid parameters",
        )

    def test_invalid_evidence_parameters_release_connection(self):
        self.assert_closed_on_failure(
            lambda: self.factory(EvidenceFactory, {"x": 2}),
            ValueError, "Invalid parameters",
        )

    def test_queue_setup_failure_releases_connection(self):
        with patch("integrated.CycleQueue", side_effect=RuntimeError("queue setup")):
            self.assert_closed_on_failure(
                lambda: self.factory(IntegratedFactory, {"x": 0}),
                RuntimeError, "queue setup",
            )

    def test_screenshot_preserves_row_major_rgb_without_deprecated_api(self):
        path = self.root / "colors.png"
        pixels = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (1, 2, 3)]
        with Image.new("RGB", (2, 2)) as image:
            for index, pixel in enumerate(pixels):
                image.putpixel((index % 2, index // 2), pixel)
            image.save(path)
        with patch.object(Image.Image, "getdata", side_effect=AssertionError("deprecated API")):
            decoded, identity = load_screenshot(path)
        self.assertEqual(decoded, {"width": 2, "height": 2, "pixels": pixels})
        self.assertEqual(identity["original_size"], [2, 2])
