"""Read-only tools. Eligibility is always computed from the original rows."""

import csv
import os
import re
from functools import lru_cache
from pathlib import Path

from langchain_core.embeddings import Embeddings
from langchain_core.tools import tool
from langchain_core.vectorstores import InMemoryVectorStore

ROOT = Path(__file__).resolve().parents[1]


DATA = Path(
    os.getenv("DATA_DIR", ROOT / ("data" if (ROOT / "data").is_dir() else "sample"))
)


def rows(file):
    with (DATA / f"{file}.csv").open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


HOMES = rows("properties_for_buyers")
COVERAGE = {r["postcode"] for r in rows("seller_coverage")}
FAQ = rows("faq")
UNKNOWN = "I don’t have that information. Please call 020 7946 0100."


@tool
def seller(postcode: str) -> bool:
    """Check the agency's seller territory."""
    return postcode in COVERAGE


@tool
def search(category: str, postcode: str, budget: int) -> dict:
    """Return a decision and up to five available homes."""
    if category not in ("new_build", "resale"):
        raise ValueError(category)
    if category == "new_build" and budget < 1000000:
        return dict(error="M1")
    local = [
        r
        for r in HOMES
        if r["listing_category"] == category and r["postcode"] == postcode
    ]
    if not local:
        return dict(error="M2")
    matches = [
        r
        for r in local
        if r["status"] == "available"
        and (category == "resale" or int(r["price_gbp"]) <= budget)
    ]
    return dict(matches=matches[:5]) if matches else dict(error="M3")


def normal(text):
    return " ".join(re.findall(r"\w+", text.casefold()))


@tool
def lookup(query: str) -> list:
    """Find by ID, name or address, preserving ambiguity."""
    q = normal(query)
    if len(q) < 4:
        return []

    def contains(a, b):
        return f" {b} " in f" {a} "

    direct = [
        r
        for r in HOMES
        if q in [normal(r[k]) for k in ("property_name", "address", "property_id")]
    ]
    if direct:
        return direct
    exact = [
        r
        for r in HOMES
        if any(
            contains(q, normal(r[k]))
            for k in ("property_id", "property_name", "address")
        )
    ]
    return exact or [r for r in HOMES if contains(normal(r["address"]), q)]


def describe(r, full=False):
    text = f"{r['property_name']} · {r['property_type']} · {r['bedrooms']} bedrooms · £{int(r['price_gbp']):,}"
    if full:
        text += f"\n{r['address']}, {r['postcode']} · {r['bathrooms']} bathrooms · {r['status'].replace('_', ' ')}. {r['description']}"
    return text


class MiniLM(Embeddings):
    def __init__(self):
        from fastembed import TextEmbedding

        if os.getenv("EMBEDDING_PROVIDER", "local") != "local":
            raise ValueError("Use local embeddings")
        self.model = TextEmbedding(
            os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2"),
            threads=2,
        )

    def embed_documents(self, texts):
        return [v.tolist() for v in self.model.embed(texts)]

    def embed_query(self, text):
        return self.embed_documents([text])[0]


@lru_cache(maxsize=1)
def index():
    return InMemoryVectorStore.from_texts(
        [r["question"] for r in FAQ], embedding=MiniLM(), metadatas=FAQ
    )


@tool
def faq(question: str) -> str:
    """Retrieve grounded answers. Abstain on weak or conflicting evidence."""
    hits = index().similarity_search_with_score(question, k=4)
    words = set(normal(question).split())
    branches = {r["branch"].lower() for r in HOMES}
    for doc, score in hits:
        if score < 0.53:
            break
        target = set(normal(doc.page_content).split())
        if words & branches != target & branches:
            continue
        if "hours" in target and not words.intersection(
            {"hours", "open", "opening", "close", "closing", "time", "times", "shut"}
        ):
            continue
        return doc.metadata["answer"]
    return UNKNOWN
