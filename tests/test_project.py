"""Projection tests on small synthetic tables. The labels must never change the fit."""

import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from helpers import ROOT  # noqa: F401  (puts src/ on the path)
from stylometry.project import ProjectError, project, write_scene


def toy(seed: int = 0, n: int = 20):
    rng = np.random.default_rng(seed)
    base = rng.normal(size=(n, 2))
    cols = {
        "fw:a": base[:, 0],
        "fw:b": base[:, 0] * 0.9 + rng.normal(scale=0.1, size=n),
        "pos:x": base[:, 1],
        "pos:y": -base[:, 1] + rng.normal(scale=0.2, size=n),
        "read:z": rng.normal(size=n),
    }
    table = pd.DataFrame({"doc_id": [f"d{i:02d}" for i in range(n)], **cols})
    groups = {"fw:a": "fw", "fw:b": "fw", "pos:x": "pos", "pos:y": "pos", "read:z": "read"}
    return table, groups


class ProjectTests(unittest.TestCase):
    def test_labels_do_not_change_coordinates(self):
        table, groups = toy()
        labelled = table.assign(label=["alpha" if i % 2 else "beta" for i in range(len(table))])
        shuffled = table.assign(label=list(reversed(labelled["label"])))
        a = project(labelled, groups)
        b = project(shuffled, groups)
        self.assertEqual([d["pc"] for d in a["docs"]], [d["pc"] for d in b["docs"]])
        self.assertEqual(a["pcs"], b["pcs"])
        self.assertFalse(a["settings"]["labels_used_for_fit"])

    def test_labels_colour_points_and_blank_is_unlabelled(self):
        table, groups = toy()
        table["label"] = ["alpha"] * 10 + [""] * 10
        scene = project(table, groups)
        self.assertEqual(set(scene["colour_map"]), {"alpha"})
        self.assertIsNone(scene["docs"][15]["label"])
        self.assertEqual(scene["docs"][0]["label"], "alpha")

    def test_nan_and_constant_columns_are_dropped_and_listed(self):
        table, groups = toy()
        table["typo:x"] = [math.nan] + [0.5] * 19
        table["punct:k"] = 3.0
        groups.update({"typo:x": "typo", "punct:k": "punct"})
        scene = project(table, groups)
        self.assertEqual(scene["settings"]["dropped"], {"nan": ["typo:x"], "constant": ["punct:k"]})
        names = {l["feature"] for pc in scene["pcs"] for l in pc["top_loadings"]}
        self.assertTrue(names <= {"fw:a", "fw:b", "pos:x", "pos:y", "read:z"})

    def test_group_balance_gives_each_group_equal_weight_in_the_fit(self):
        table, groups = toy()
        scene_balanced = project(table, groups, balance="group-variance")
        scene_plain = project(table, groups, balance="none")
        self.assertNotEqual(scene_balanced["pcs"], scene_plain["pcs"])
        self.assertEqual(scene_balanced["settings"]["group_balance"], "group-variance")

    def test_shape_and_ordering(self):
        table, groups = toy()
        scene = project(table, groups, n_components=3, top_loadings=2)
        self.assertEqual(scene["schema"], "scene/v1")
        self.assertEqual([p["name"] for p in scene["pcs"]], ["PC1", "PC2", "PC3"])
        ratios = [p["explained_variance"] for p in scene["pcs"]]
        self.assertEqual(ratios, sorted(ratios, reverse=True))
        self.assertLessEqual(sum(ratios), 1.0 + 1e-9)
        for pc in scene["pcs"]:
            sizes = [abs(l["loading"]) for l in pc["top_loadings"]]
            self.assertEqual(len(sizes), 2)
            self.assertGreaterEqual(sizes[0], sizes[1])
        self.assertEqual(len(scene["docs"][0]["pc"]), 3)

    def test_rejects_too_few_documents_and_duplicate_ids(self):
        table, groups = toy(n=2)
        with self.assertRaises(ProjectError):
            project(table, groups)
        table, groups = toy()
        table.loc[1, "doc_id"] = "d00"
        with self.assertRaises(ProjectError):
            project(table, groups)

    def test_scene_is_strict_json(self):
        table, groups = toy()
        with tempfile.TemporaryDirectory() as tmp:
            path = write_scene(project(table, groups), Path(tmp) / "scene.json")
            loaded = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(loaded["schema"], "scene/v1")


if __name__ == "__main__":
    unittest.main()
