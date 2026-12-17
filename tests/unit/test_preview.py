import unittest
from stillsea.wizard.create import sample


class ShortPreview(unittest.TestCase):
    def test_cross_tracks(self):
        info = {
            "frames": 2257,
            "music_start": 40,
            "rows": [
                {"film_start": 40, "film_end": 41.25, "instance": "first"},
                {"film_start": 45.25, "film_end": 48.25, "instance": "second"},
                {"film_start": 52.25, "film_end": 53.5, "instance": "third"},
                {"film_start": 57.5, "film_end": 58.8, "instance": "fourth"},
                {"film_start": 62.8, "film_end": 64.01, "instance": "last"},
            ],
        }
        self.assertEqual(sample(info), (40, 15))

    def test_boundaries(self):
        from stillsea.preview import plan

        def score(lengths, gap=0, intro=0):
            rows = []
            t = 0
            for i, seconds in enumerate(lengths):
                end = t + round(seconds * 48000)
                rows.append(
                    dict(
                        instance=f"x{i}",
                        title="repeat",
                        film_start=intro + t / 48000,
                        film_end=intro + end / 48000,
                        start_sample=t,
                        end_sample=end,
                    )
                )
                t = end + gap * 48000
            return dict(music_start=intro, rows=rows, frames=int((intro + 30 + t / 48000) * 24))

        for intro in [0, 19, 40, 61]:
            for length in [1.25, 15, 30]:
                q = plan(score([length], intro=intro))
                self.assertEqual(q["frames"], min(360, length * 24))
                self.assertEqual(q["film"][0], intro + (3 if length == 30 else 0))
        self.assertEqual(plan(score([1.25] * 9, 0, 61))["frames"], 270)
        self.assertIn("long_gap", plan(score([1, 3], 40))["warnings"])
        s = score([1.25, 3.073, 1.25])
        self.assertEqual(plan(s, "track", "02")["frames"], 73)
        self.assertEqual(plan(s, "track", "id:x2")["tracks"][0]["number"], 3)
        self.assertEqual(plan(s, "absolute", start=(s["frames"] - 1) / 24, duration=5)["frames"], 1)
        self.assertIn("isolate", plan(score([0.001, 5]), "track", "01"))
        for bad in ["0", "-1", "04", "repeat", "id:no"]:
            with self.assertRaises(ValueError):
                plan(s, "track", bad)
        with self.assertRaises(ValueError):
            plan(score([]))
        with self.assertRaises(ValueError):
            plan(s, "quick", start=0)
        for count in [144000, 144893]:
            self.assertEqual(plan(score([count / 48000]))["frames"], (count + 1999) // 2000)
