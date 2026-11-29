"""Group of products that is counted and photographed together (today only pestañinas)"""
from dataclasses import dataclass


@dataclass(frozen=True)
class ProductSet:
    id: str
    name: str

    @classmethod
    def from_json(cls, data: dict) -> "ProductSet":
        return cls(data["id"], data["name"])

    def to_json(self) -> dict:
        return {"id": self.id, "name": self.name}
