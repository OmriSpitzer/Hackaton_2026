"""Forward ripple spread from a confirmed drop."""

from __future__ import annotations

from ripple.algo.graph import RIPPLE_RELATIONS, RippleGraph
from ripple.api_types import Relation, RippleAlert


def _alert_relation(relations: list[Relation]) -> Relation:
    if "correlates" in relations:
        return "correlates"
    if "common_cause" in relations:
        return "common_cause"
    return relations[-1] if relations else "causes"


def spread_ripple(
    graph: RippleGraph,
    start_node_id: str,
    fade_threshold: float = 0.15,
    calm_nodes: set[str] | None = None,
) -> list[RippleAlert]:
    if not graph.has_node(start_node_id):
        raise KeyError(f"Unknown drop node: {start_node_id}")

    calm = set(calm_nodes or ())
    best: dict[str, dict] = {
        start_node_id: {
            "chance": 1.0,
            "path": (start_node_id,),
            "relations": [],
            "evidence": (),
        }
    }
    queue = [start_node_id]

    while queue:
        current = queue.pop(0)
        if current in calm and current != start_node_id:
            continue
        current_state = best[current]
        for edge in graph.outgoing_edges(current):
            if edge.relation not in RIPPLE_RELATIONS:
                continue
            if not graph.has_node(edge.target):
                continue
            if edge.target in calm:
                continue
            target = graph.get_node(edge.target)
            chance = current_state["chance"] * edge.chance * graph.mitigation_factor(edge.target)
            if target.combine == "and" and target.requires:
                if not all(req in best for req in target.requires):
                    continue
                chance = min(best[req]["chance"] for req in target.requires)
                chance *= graph.mitigation_factor(edge.target)
            if chance < fade_threshold:
                continue
            previous = best.get(edge.target)
            if previous is not None and previous["chance"] >= chance:
                continue
            path = current_state["path"] + (edge.target,)
            relations = current_state["relations"] + [edge.relation]
            evidence = tuple(dict.fromkeys(current_state["evidence"] + edge.evidence_ids))
            best[edge.target] = {
                "chance": chance,
                "path": path,
                "relations": relations,
                "evidence": evidence,
                "severity_lives": edge.severity_lives,
                "severity_money": edge.severity_money,
            }
            queue.append(edge.target)
            for node in graph.list_nodes():
                if node.combine != "and" or edge.target not in node.requires:
                    continue
                if not all(req in best for req in node.requires):
                    continue
                and_chance = min(best[req]["chance"] for req in node.requires)
                and_chance *= graph.mitigation_factor(node.node_id)
                if and_chance < fade_threshold or node.node_id in calm:
                    continue
                previous_and = best.get(node.node_id)
                if previous_and is not None and previous_and["chance"] >= and_chance:
                    continue
                req_paths = [best[req]["path"] for req in node.requires]
                longest = max(req_paths, key=len)
                and_relations: list[Relation] = []
                and_evidence: tuple[str, ...] = ()
                for req in node.requires:
                    and_relations.extend(best[req]["relations"])
                    and_evidence = tuple(dict.fromkeys(and_evidence + best[req]["evidence"]))
                incoming = [
                    edge
                    for edge in graph.incoming_edges(node.node_id)
                    if edge.relation in RIPPLE_RELATIONS and edge.source in node.requires
                ]
                severity_lives = max((edge.severity_lives for edge in incoming), default=1.0)
                severity_money = max((edge.severity_money for edge in incoming), default=1.0)
                best[node.node_id] = {
                    "chance": and_chance,
                    "path": longest + (node.node_id,),
                    "relations": and_relations or ["depends_on"],
                    "evidence": and_evidence,
                    "severity_lives": severity_lives,
                    "severity_money": severity_money,
                }
                queue.append(node.node_id)

    alerts: list[RippleAlert] = []
    for node_id, state in best.items():
        if node_id == start_node_id:
            continue
        node = graph.get_node(node_id)
        lives = float(node.lives or 0.0)
        money_nis = float(node.money_nis or 0.0)
        severity_lives = float(state.get("severity_lives", 1.0))
        severity_money = float(state.get("severity_money", 1.0))
        chance = float(state["chance"])
        alerts.append(
            RippleAlert(
                node_id=node_id,
                ripple_chance=round(chance, 4),
                lives=lives,
                money_nis=money_nis,
                expected_lives=round(chance * lives * severity_lives, 4),
                expected_money_nis=round(chance * money_nis * severity_money, 2),
                relation=_alert_relation(state["relations"]),
                path=state["path"],
                notify=node.notify,
                evidence=state["evidence"],
            )
        )
    alerts.sort(
        key=lambda alert: (
            -alert.expected_lives,
            -alert.expected_money_nis,
            -alert.ripple_chance,
            alert.node_id,
        )
    )
    return alerts
