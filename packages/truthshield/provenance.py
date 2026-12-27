"""
Jan Setu · TruthShield — Provenance Tracker
─────────────────────────────────────────────
Build propagation graphs for claims/media: who shared first, how it spread.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class ProvenanceNode:
    node_id: str
    platform: str
    author: str
    posted_at: str
    url: Optional[str] = None
    is_origin: bool = False


@dataclass
class ProvenanceEdge:
    from_node: str
    to_node: str
    relation: str   # "shared" | "quoted" | "screenshot" | "reposted"


@dataclass
class PropagationGraph:
    claim_id: str
    nodes: List[ProvenanceNode]
    edges: List[ProvenanceEdge]
    earliest_appearance: Optional[str] = None
    origin_platform: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "nodes": [
                {
                    "id": n.node_id, "platform": n.platform,
                    "author": n.author, "posted_at": n.posted_at,
                    "url": n.url, "is_origin": n.is_origin,
                }
                for n in self.nodes
            ],
            "edges": [
                {"from": e.from_node, "to": e.to_node, "relation": e.relation}
                for e in self.edges
            ],
            "earliest_appearance": self.earliest_appearance,
            "origin_platform": self.origin_platform,
            "total_nodes": len(self.nodes),
        }


async def build_propagation_graph(
    claim_id: str,
    posts: Optional[List[Dict[str, Any]]] = None,
) -> PropagationGraph:
    """
    Build propagation graph from a list of posts (from DB or mock).
    posts: [{id, platform, author, posted_at, parent_id?, url?}]
    """
    if not posts:
        # Mock graph for demo
        posts = [
            {"id": f"{claim_id}-0", "platform": "Twitter", "author": "unknown_1",
             "posted_at": "2024-01-01T10:00:00", "parent_id": None, "url": None},
            {"id": f"{claim_id}-1", "platform": "WhatsApp", "author": "unknown_2",
             "posted_at": "2024-01-01T11:30:00", "parent_id": f"{claim_id}-0", "url": None},
            {"id": f"{claim_id}-2", "platform": "Facebook", "author": "unknown_3",
             "posted_at": "2024-01-01T13:00:00", "parent_id": f"{claim_id}-0", "url": None},
        ]

    nodes = []
    edges = []
    earliest = None

    for p in sorted(posts, key=lambda x: x.get("posted_at", "")):
        node = ProvenanceNode(
            node_id=str(p["id"]),
            platform=p.get("platform", "Unknown"),
            author=p.get("author", "anonymous"),
            posted_at=p.get("posted_at", ""),
            url=p.get("url"),
            is_origin=p.get("parent_id") is None,
        )
        nodes.append(node)
        if not earliest:
            earliest = p.get("posted_at")

        if p.get("parent_id"):
            edges.append(ProvenanceEdge(
                from_node=str(p["parent_id"]),
                to_node=str(p["id"]),
                relation="shared",
            ))

    origin_platform = nodes[0].platform if nodes else None

    return PropagationGraph(
        claim_id=claim_id,
        nodes=nodes,
        edges=edges,
        earliest_appearance=earliest,
        origin_platform=origin_platform,
    )


async def find_earliest_appearance(phash: str, media_records: Optional[List[Dict]] = None) -> Optional[str]:
    """
    Find the earliest posting of a media item by phash.
    Returns ISO timestamp of first appearance or None.
    """
    if not media_records:
        return None
    matching = [r for r in media_records if r.get("phash") == phash]
    if not matching:
        return None
    matching.sort(key=lambda x: x.get("posted_at", ""))
    return matching[0].get("posted_at")

