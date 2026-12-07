import array
import json
import math
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import editorial_assets as assets


class EditorialAssetsTests(unittest.TestCase):
    def record(self, identifier, filename, kind, tags):
        return dict(id=identifier, path=filename, kind=kind, tags=tags, profiles=["podcast"],
                    approved=True, publish_allowed=True, license="Original test fixture",
                    provenance="Synthesized by this test", license_evidence="Generated in test",
                    credit="CLIPPS automated test", illustrative_only=True)

    def write_manifest(self, directory, records):
        path = Path(directory) / "manifest.json"
        path.write_text(json.dumps({"version": 1, "assets": records}), encoding="utf-8")
        return path

    def test_optional_and_no_false_match(self):
        with patch.dict(os.environ, {"CLIPPS_ASSET_MANIFEST": ""}), tempfile.TemporaryDirectory() as directory:
            event = {"start": 0, "end": 15}
            self.assertIsNone(assets.select(event, [], "podcast", True)["music"])
            (Path(directory) / "bed.wav").touch()
            (Path(directory) / "cut.mp4").touch()
            records = [self.record("quiet", "bed.wav", "music", ["reflective"]),
                       self.record("cut", "cut.mp4", "b_roll", ["phone screen"])]
            manifest = self.write_manifest(directory, records)
            transcript = [{"start": 4, "end": 7, "text": "Looking back on the grief, I considered phone screeners."}]
            plan = assets.select(event, transcript, "podcast", True, manifest_path=manifest)
            self.assertIsNone(plan["b_roll"])
            self.assertIsNone(plan["music"])
            self.assertEqual(plan["sound_effects"], [])

    def test_unlicensed_and_path_escape_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            root = path / "manifest"
            root.mkdir()
            (path / "outside.wav").touch()
            asset = self.record("bad", "../outside.wav", "music", ["curious"])
            manifest = self.write_manifest(root, [dict(asset, publish_allowed=False)])
            self.assertEqual(assets.load_manifest(manifest), [])
            self.write_manifest(root, [asset])
            with self.assertRaisesRegex(ValueError, "outside"):
                assets.load_manifest(manifest)

    def test_render_cutaway_and_duck_bed_under_dialogue(self):
        def run(args):
            subprocess.run(args, check=True, capture_output=True)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, output = root / "source.mp4", root / "output.mp4"
            music, cut = root / "bed.wav", root / "cut.mp4"
            run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=red:s=90x160:d=10",
                 "-f", "lavfi", "-i", r"aevalsrc=if(lt(t\,5)\,0.25*sin(2*PI*220*t)\,0):s=48000:d=10",
                 "-c:v", "libx264", "-c:a", "aac", "-shortest", str(source)])
            run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=440:d=1:r=48000",
                 "-af", "volume=3", str(music)])
            run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=blue:s=90x160:d=3",
                 "-c:v", "libx264", str(cut)])
            manifest = self.write_manifest(directory, [
                self.record("quiet", music.name, "music", ["curious"]),
                self.record("diagram", cut.name, "b_roll", ["phone screen"]),
            ])
            plan = assets.select({"start": 0, "end": 10}, [
                {"start": 1, "end": 3, "text": "Let me show you how it works."},
                {"start": 3, "end": 5, "text": "This phone screen shows the example."},
            ], "podcast", True, manifest_path=manifest)
            self.assertEqual(plan["b_roll"]["start"], 3)
            self.assertEqual(plan["music"]["mood"], "curious")
            self.assertTrue(assets.apply(source, output, plan, run, duration=10, width=90, height=160))

            def color(at):
                return subprocess.check_output(["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(output),
                                                "-vf", "scale=2:2,format=rgb24", "-frames:v", "1",
                                                "-f", "rawvideo", "-"])

            self.assertGreater(color(1)[0], color(1)[2])
            self.assertGreater(color(4)[2], color(4)[0])
            self.assertGreater(color(7)[0], color(7)[2])
            samples = array.array("h")
            samples.frombytes(subprocess.check_output([
                "ffmpeg", "-v", "error", "-i", str(output), "-vn", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"
            ]))

            def tone_at(second, frequency):
                span = samples[second * 8000:(second + 1) * 8000]
                real = sum(value * math.cos(2 * math.pi * frequency * i / 8000) for i, value in enumerate(span))
                imaginary = sum(value * math.sin(2 * math.pi * frequency * i / 8000) for i, value in enumerate(span))
                return math.hypot(real, imaginary) / len(span)

            self.assertLess(tone_at(2, 440), tone_at(7, 440) * .65)
            self.assertGreater(tone_at(2, 220), tone_at(2, 440) * 10)
            music.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "changed"):
                assets.verify(plan["music"])
