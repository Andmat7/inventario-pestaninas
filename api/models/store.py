"""Store that counts and uploads photos (Danubio, Soacha Parque…)"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Store:
    id: str
    name: str

    @classmethod
    def from_json(cls, data: dict) -> "Store":
        return cls(data["id"], data["name"])

    def to_json(self) -> dict:
        return {"id": self.id, "name": self.name}
