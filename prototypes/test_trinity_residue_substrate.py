"""Run: python -m unittest discover -s prototypes -p 'test_trinity_residue_substrate.py'"""
import unittest
from trinity_residue_substrate import (
    RecursiveSubstrate, FieldState, ROLES, TRINITIES,
)

class TrinityResidueTests(unittest.TestCase):
    def seeded(self):
        engine = RecursiveSubstrate()
        engine.state.field["Perceptor"] = 0.8
        engine.state.field["Mutation"] = 1.0
        return engine

    def test_nine_roles_in_three_triads(self):
        self.assertEqual(len(ROLES), 9)
        self.assertEqual(tuple(map(len, TRINITIES.values())), (3, 3, 3))
        self.assertEqual(len(set(ROLES)), 9)

    def test_five_steps_and_immutable_receipts(self):
        e = self.seeded()
        e.run(5)
        self.assertEqual(e.generation, 5)
        self.assertEqual(len(e.receipts), 45)
        self.assertGreater(e.distance_to_gamma(), 0)
        self.assertEqual(len({r.source_digest for r in e.receipts}), 5)

    def test_deterministic_replay(self):
        a, b = self.seeded(), self.seeded()
        a.run(5)
        b.run(5)
        self.assertEqual(a.state.values, b.state.values)
        self.assertEqual(a.residue, b.residue)
        self.assertEqual(a.receipts, b.receipts)

    def test_crystallization_is_threshold_conditioned(self):
        e = self.seeded()
        self.assertIsNone(e.crystallize(threshold=0))
        e.run(5)
        self.assertIsNone(e.crystallize(threshold=10))
        meta = e.crystallize(threshold=0.001)
        self.assertIsNotNone(meta)
        self.assertEqual(len(meta.receipt_digests), 45)

    def test_input_validation(self):
        with self.assertRaises(ValueError):
            RecursiveSubstrate(retention=1.1)
        with self.assertRaises(ValueError):
            RecursiveSubstrate(FieldState(values={"not-a-role": 1}))
        with self.assertRaises(ValueError):
            self.seeded().run(-1)

if __name__ == "__main__":
    unittest.main()
