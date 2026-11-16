"""A deterministic, inspectable prototype of the Trinity of Trinities.

No claim of consciousness, physical retrocausation, or real-world energy.
All nine roles use the *same* transition function with different factors.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Tuple
import hashlib
import json

TRINITIES = {
    "experience": ("Perceptor", "Emotion", "Action"),
    "representation": ("Symbol", "Structure", "Pattern"),
    "transformation": ("Mutation", "Evolution", "Emergence"),
}
ROLES = tuple(role for roles in TRINITIES.values() for role in roles)

# Illustrative adjacency, NOT the recovered canonical agent_field_reach.md.
# Explicitly replace with verified reachability rules when available.
DEMO_EDGES = {
    "Perceptor": ("Emotion", "Action", "Symbol"),
    "Emotion": ("Perceptor", "Action", "Pattern"),
    "Action": ("Perceptor", "Emotion", "Structure"),
    "Symbol": ("Perceptor", "Structure", "Pattern"),
    "Structure": ("Symbol", "Pattern", "Action"),
    "Pattern": ("Symbol", "Structure", "Evolution"),
    "Mutation": ("Evolution", "Emergence", "Pattern"),
    "Evolution": ("Mutation", "Emergence", "Pattern"),
    "Emergence": ("Mutation", "Evolution", "Symbol"),
}

# Distinct contextual factors of one shared Φ, not separate fundamental functions.
FACTORS = {
    "Perceptor": 0.70, "Emotion": 0.60, "Action": 0.80,
    "Symbol": 0.65, "Structure": 0.55, "Pattern": 0.75,
    "Mutation": 0.90, "Evolution": 0.60, "Emergence": 0.85,
}


def _fingerprint(data: object) -> str:
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(encoded).hexdigest()


@dataclass
class FieldState:
    """S=(G, X, W): topology, values, and field constraints."""
    geometry: Dict[str, Tuple[str, ...]] = field(
        default_factory=lambda: dict(DEMO_EDGES))
    values: Dict[str, float] = field(
        default_factory=lambda: {role: 0.0 for role in ROLES})
    field: Dict[str, float] = field(
        default_factory=lambda: {role: 0.0 for role in ROLES})


@dataclass(frozen=True)
class Receipt:
    generation: int
    role: str
    before: float
    after: float
    residue_delta: float
    source_digest: str


@dataclass(frozen=True)
class MetaOperator:
    """A reproducible snapshot of the compressed *observed* lineage."""
    name: str
    factors: Dict[str, float]
    geometry: Dict[str, Tuple[str, ...]]
    residual: Dict[str, float]
    receipt_digests: Tuple[str, ...]
    provenance_digest: str


class RecursiveSubstrate:
    def __init__(self, state: FieldState | None = None, retention: float = 0.8):
        if not 0 <= retention <= 1:
            raise ValueError("retention must be in [0, 1]")
        self.state = state or FieldState()
        if set(self.state.values) != set(ROLES):
            raise ValueError("state must have exactly the nine Trinity roles")
        if set(self.state.geometry) != set(ROLES):
            raise ValueError("topology must have exactly the nine Trinity roles")
        if set(self.state.field) != set(ROLES):
            raise ValueError("field must have exactly the nine Trinity roles")
        for neighbors in self.state.geometry.values():
            if any(n not in ROLES for n in neighbors):
                raise ValueError("unknown neighbor in geometry")
        self.retention = retention
        self.residue = {role: 0.0 for role in ROLES}
        self.receipts: List[Receipt] = []
        self.generation = 0

    @staticmethod
    def phi(value: float, local_factor: float, field_charge: float,
            neighbor_mean: float, active_residue: float) -> float:
        """One bounded deterministic Φ shared by all nine orientations."""
        proposal = value + local_factor * (field_charge + neighbor_mean - value)
        proposal += 0.1 * active_residue
        return max(-1.0, min(1.0, proposal))

    def step(self) -> Dict[str, float]:
        """Advance once; simultaneous updates avoid iteration-order bias."""
        before = dict(self.state.values)
        source_digest = _fingerprint({
            "generation": self.generation, "values": before,
            "field": self.state.field, "residue": self.residue,
            "geometry": self.state.geometry,
        })
        next_values = {}
        next_residue = {}
        for role in ROLES:
            neighbors = self.state.geometry[role]
            neighbor_mean = (sum(before[n] for n in neighbors) / len(neighbors)
                             if neighbors else before[role])
            candidate = self.phi(before[role], FACTORS[role],
                                 self.state.field[role], neighbor_mean,
                                 self.residue[role])
            # Δ models unassimilated field demand plus any saturation loss;
            # this is a modeling choice, not a physical measurement.
            proposed = before[role] + FACTORS[role] * (
                self.state.field[role] + neighbor_mean - before[role])
            proposed += 0.1 * self.residue[role]
            delta = 0.15 * (self.state.field[role] - candidate) + (proposed - candidate)
            next_values[role] = candidate
            next_residue[role] = self.retention * self.residue[role] + delta
            self.receipts.append(Receipt(self.generation, role, before[role],
                                         candidate, delta, source_digest))
        self.state.values = next_values
        self.residue = next_residue
        self.generation += 1
        return dict(next_values)

    def run(self, generations: int = 5) -> FieldState:
        if generations < 0:
            raise ValueError("generations must be nonnegative")
        for _ in range(generations):
            self.step()
        return self.state

    def distance_to_gamma(self) -> float:
        """Illustrative instability metric: maximum absolute active residue."""
        return max(abs(x) for x in self.residue.values())

    def crystallize(self, threshold: float = 0.05) -> MetaOperator | None:
        """Compress when Γ is crossed; never rewrite committed receipts."""
        if threshold < 0:
            raise ValueError("threshold must be nonnegative")
        if not self.receipts or self.distance_to_gamma() < threshold:
            return None
        digests = tuple(_fingerprint(asdict(r)) for r in self.receipts)
        provenance = _fingerprint(digests)
        return MetaOperator("Trinity-Lineage", dict(FACTORS),
                            dict(self.state.geometry), dict(self.residue),
                            digests, provenance)


if __name__ == "__main__":
    substrate = RecursiveSubstrate()
    substrate.state.field["Perceptor"] = 0.8
    substrate.state.field["Mutation"] = 1.0
    substrate.run(5)
    meta = substrate.crystallize()
    print(json.dumps({
        "generations": substrate.generation,
        "state": substrate.state.values,
        "residue": substrate.residue,
        "receipt_count": len(substrate.receipts),
        "gamma": substrate.distance_to_gamma(),
        "meta_operator": asdict(meta) if meta else None,
    }, indent=2))
