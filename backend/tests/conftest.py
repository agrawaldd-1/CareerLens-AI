"""Pytest fixtures and async in-memory MongoDB test double."""

import re
import uuid
from typing import Any, Dict, List, Optional
import pytest
from fastapi.testclient import TestClient

from app.database import get_db
from app.main import create_app


class FakeInsertResult:
    def __init__(self, inserted_id: str) -> None:
        self.inserted_id = inserted_id


class FakeDeleteResult:
    def __init__(self, deleted_count: int) -> None:
        self.deleted_count = deleted_count


class FakeCursor:
    def __init__(self, docs: List[Dict[str, Any]]) -> None:
        self._docs = list(docs)

    def sort(self, field: str, direction: int):
        self._docs.sort(key=lambda d: d.get(field, ""), reverse=(direction < 0))
        return self

    def skip(self, count: int):
        self._docs = self._docs[count:]
        return self

    def limit(self, count: int):
        self._docs = self._docs[:count]
        return self

    async def to_list(self, length: Optional[int] = None) -> List[Dict[str, Any]]:
        return self._docs[:length] if length is not None else self._docs


class FakeCollection:
    def __init__(self) -> None:
        self._docs: List[Dict[str, Any]] = []

    def _matches(self, doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
        for k, v in query.items():
            doc_val = doc.get(k)
            if isinstance(v, dict) and "$regex" in v:
                flags = re.IGNORECASE if "i" in v.get("$options", "") else 0
                if not re.search(v["$regex"], str(doc_val or ""), flags):
                    return False
            elif str(doc_val) != str(v) if k == "_id" else doc_val != v:
                return False
        return True

    async def find_one(self, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        for d in self._docs:
            if self._matches(d, query):
                return dict(d)
        return None

    async def insert_one(self, doc: Dict[str, Any]) -> FakeInsertResult:
        new_doc = dict(doc)
        new_id = str(uuid.uuid4())
        new_doc["_id"] = new_id
        self._docs.append(new_doc)
        return FakeInsertResult(new_id)

    async def count_documents(self, query: Dict[str, Any]) -> int:
        return sum(1 for d in self._docs if self._matches(d, query))

    def find(self, query: Dict[str, Any]) -> FakeCursor:
        return FakeCursor([dict(d) for d in self._docs if self._matches(d, query)])

    async def delete_one(self, query: Dict[str, Any]) -> FakeDeleteResult:
        for i, d in enumerate(self._docs):
            if self._matches(d, query):
                self._docs.pop(i)
                return FakeDeleteResult(1)
        return FakeDeleteResult(0)

    async def delete_many(self, query: Dict[str, Any]) -> FakeDeleteResult:
        before = len(self._docs)
        self._docs = [d for d in self._docs if not self._matches(d, query)]
        return FakeDeleteResult(before - len(self._docs))


class FakeDatabase:
    def __init__(self) -> None:
        self._cols: Dict[str, FakeCollection] = {}

    def __getitem__(self, name: str) -> FakeCollection:
        if name not in self._cols:
            self._cols[name] = FakeCollection()
        return self._cols[name]


@pytest.fixture()
def fake_db():
    return FakeDatabase()


@pytest.fixture()
def client(fake_db, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "mongodb_uri", "")
    monkeypatch.setattr(get_settings(), "load_pretrained_sbert", False)
    app = create_app()
    app.dependency_overrides[get_db] = lambda: fake_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
