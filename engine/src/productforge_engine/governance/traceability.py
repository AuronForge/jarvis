"""Deterministic Traceability Graph (0 tokens), Baselines (v1.0/v1.1), and Impact Traversal."""

from __future__ import annotations

import json
import re
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

from ..models.project import ProjectState, utc_now_iso


class TraceabilityNode(BaseModel):
    id: str
    kind: str  # HYP | RISK | FEAT | EPIC | US | ENT | ADR | THR | PT | TC | SEC_US
    stage: str
    label: str
    priority: str = ""
    artifact_path: str = ""


class TraceabilityEdge(BaseModel):
    source: str
    target: str
    relation: str  # derives | contains | depends_on | verified_by | mitigates | tests_threat


class TraceabilityGraph(BaseModel):
    project_id: str
    generated_at: str = Field(default_factory=utc_now_iso)
    nodes: list[TraceabilityNode] = Field(default_factory=list)
    edges: list[TraceabilityEdge] = Field(default_factory=list)
    metrics: dict[str, Any] = Field(default_factory=dict)
    orphan_node_ids: list[str] = Field(default_factory=list)
    mermaid: str = ""


class ImpactAnalysisResult(BaseModel):
    project_id: str
    trigger_node_id: str | None = None
    change_description: str = ""
    upstream_nodes: list[TraceabilityNode] = Field(default_factory=list)
    downstream_nodes: list[TraceabilityNode] = Field(default_factory=list)
    affected_stages: list[str] = Field(default_factory=list)
    affected_artifacts: list[str] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    ai_summary: str = ""


class BaselineSummary(BaseModel):
    label: str
    note: str
    created_at: str
    nodes_count: int
    decisions_count: int
    stage_versions: dict[str, int]


class BaselineComparison(BaseModel):
    from_label: str
    to_label: str
    added_nodes: list[TraceabilityNode] = Field(default_factory=list)
    removed_nodes: list[TraceabilityNode] = Field(default_factory=list)
    changed_stages: list[str] = Field(default_factory=list)
    new_decisions_count: int = 0


def _stage_payload(state: ProjectState, stage_key: str) -> dict[str, Any] | None:
    rec = state.stages.get(stage_key)
    if not rec:
        return None
    return rec.approved_output or rec.draft_output


def build_traceability_graph(state: ProjectState, project_dir: Path | None = None) -> TraceabilityGraph:
    """Deterministically build the end-to-end traceability graph (0 tokens)."""
    nodes: list[TraceabilityNode] = []
    edges: list[TraceabilityEdge] = []
    node_ids: set[str] = set()

    def add_node(n: TraceabilityNode) -> None:
        if n.id not in node_ids:
            node_ids.add(n.id)
            nodes.append(n)

    def add_edge(src: str, dst: str, rel: str) -> None:
        if src in node_ids and dst in node_ids and src != dst:
            edges.append(TraceabilityEdge(source=src, target=dst, relation=rel))

    # 1. Discovery
    disc = _stage_payload(state, "discovery") or {}
    for h in disc.get("hypotheses") or []:
        add_node(
            TraceabilityNode(
                id=str(h.get("id", "H?")),
                kind="HYP",
                stage="discovery",
                label=str(h.get("statement", ""))[:90],
                artifact_path="01-discovery/discovery.md",
            )
        )
    for r in disc.get("risks") or []:
        add_node(
            TraceabilityNode(
                id=str(r.get("id", "R?")),
                kind="RISK",
                stage="discovery",
                label=str(r.get("title", ""))[:90],
                priority=str(r.get("impact", "")),
                artifact_path="01-discovery/riscos.xlsx",
            )
        )

    # 2. Strategy (Features)
    strat = _stage_payload(state, "strategy") or {}
    feat_ids: list[str] = []
    must_feat_ids: list[str] = []
    for f in strat.get("scope_items") or []:
        fid = str(f.get("id", "F?"))
        moscow = str(f.get("moscow", ""))
        add_node(
            TraceabilityNode(
                id=fid,
                kind="FEAT",
                stage="strategy",
                label=str(f.get("feature", ""))[:90],
                priority=moscow,
                artifact_path="03-roadmap-mvp/roadmap.xlsx",
            )
        )
        feat_ids.append(fid)
        if moscow.lower() == "must":
            must_feat_ids.append(fid)
        # Link Discovery hypotheses to Must features
        for h in (disc.get("hypotheses") or [])[:1]:
            if moscow.lower() == "must":
                add_edge(str(h.get("id")), fid, "derives")

    # 3. Backlog (Epics & User Stories)
    back = _stage_payload(state, "backlog") or {}
    epic_ids: list[str] = []
    story_ids: list[str] = []
    for e in back.get("epics") or []:
        eid = str(e.get("id", "EP?"))
        add_node(
            TraceabilityNode(
                id=eid,
                kind="EPIC",
                stage="backlog",
                label=str(e.get("title", ""))[:90],
                priority=str(e.get("priority", "")),
                artifact_path="05-backlog/backlog.xlsx",
            )
        )
        epic_ids.append(eid)

    for idx, s in enumerate(back.get("user_stories") or []):
        sid = str(s.get("id", f"US-{idx+1:02d}"))
        add_node(
            TraceabilityNode(
                id=sid,
                kind="US",
                stage="backlog",
                label=str(s.get("title", ""))[:90],
                priority=str(s.get("priority", "")),
                artifact_path="05-backlog/backlog.xlsx",
            )
        )
        story_ids.append(sid)
        add_edge(str(s.get("epic_id", "")), sid, "contains")
        # Map Must features sequentially to stories when explicit feature_id isn't present
        if idx < len(must_feat_ids):
            add_edge(must_feat_ids[idx], sid, "derives")
        elif must_feat_ids:
            add_edge(must_feat_ids[-1], sid, "derives")

    # Story-to-story dependencies
    for s in back.get("user_stories") or []:
        sid = str(s.get("id", ""))
        for dep in s.get("dependencies") or []:
            add_edge(str(dep), sid, "depends_on")

    # 4. Architect (Entities & ADRs)
    arch = _stage_payload(state, "architect") or {}
    for ent in arch.get("data_entities") or []:
        eid = f"ENT-{re.sub(r'[^A-Za-z0-9]+', '', str(ent.get('name', 'Item')))[:18].upper()}"
        add_node(
            TraceabilityNode(
                id=eid,
                kind="ENT",
                stage="architect",
                label=str(ent.get("name", "")),
                artifact_path="06-tech-spec/schema.sql",
            )
        )
        for sid in story_ids[:2]:
            add_edge(sid, eid, "uses_entity")

    for adr in arch.get("adrs") or []:
        aid = str(adr.get("id", "ADR-01"))
        add_node(
            TraceabilityNode(
                id=aid,
                kind="ADR",
                stage="architect",
                label=str(adr.get("title", ""))[:90],
                artifact_path="06-tech-spec/adrs.md",
            )
        )
        for eid in epic_ids[:1]:
            add_edge(eid, aid, "governs")

    # 5. Security & QA
    sec = _stage_payload(state, "security_qa") or {}
    threat_ids: list[str] = []
    for t in sec.get("threats") or []:
        tid = str(t.get("id", "THR-?"))
        add_node(
            TraceabilityNode(
                id=tid,
                kind="THR",
                stage="security_qa",
                label=f"{t.get('stride_category')}: {t.get('asset')}"[:90],
                priority=str(t.get("severity", "")),
                artifact_path="07-security-qa/security-pentest-qa.md",
            )
        )
        threat_ids.append(tid)
        for r in (disc.get("risks") or []):
            if "segur" in str(r.get("title", "")).lower() or str(r.get("category", "")).lower() == "tecnico":
                add_edge(str(r.get("id")), tid, "escalates_to")

    for idx, pt in enumerate(sec.get("pentest_scenarios") or []):
        pid = str(pt.get("id", f"PT-{idx+1:02d}"))
        add_node(
            TraceabilityNode(
                id=pid,
                kind="PT",
                stage="security_qa",
                label=str(pt.get("title", ""))[:90],
                priority=str(pt.get("severity", "")),
                artifact_path="07-security-qa/pentest-checklist.xlsx",
            )
        )
        if idx < len(threat_ids):
            add_edge(threat_ids[idx], pid, "tests_threat")

    covered_stories: set[str] = set()
    for tc in sec.get("qa_test_cases") or []:
        tcid = str(tc.get("id", "TC-?"))
        sid = str(tc.get("story_id", ""))
        add_node(
            TraceabilityNode(
                id=tcid,
                kind="TC",
                stage="security_qa",
                label=str(tc.get("title", ""))[:90],
                priority=str(tc.get("priority", "")),
                artifact_path="07-security-qa/qa-test-cases.xlsx",
            )
        )
        if sid in node_ids:
            add_edge(sid, tcid, "verified_by")
            covered_stories.add(sid)

    for ss in sec.get("security_stories") or []:
        ssid = str(ss.get("id", "SEC-US-01"))
        add_node(
            TraceabilityNode(
                id=ssid,
                kind="SEC_US",
                stage="security_qa",
                label=str(ss.get("title", ""))[:90],
                priority=str(ss.get("priority", "Must")),
                artifact_path="07-security-qa/security-pentest-qa.md",
            )
        )
        if threat_ids:
            add_edge(threat_ids[0], ssid, "mitigates")

    # Compute orphans & coverage metrics
    connected: set[str] = set()
    for e in edges:
        connected.add(e.source)
        connected.add(e.target)
    orphans = [n.id for n in nodes if n.id not in connected]
    qa_cov = int(round((len(covered_stories) / len(story_ids)) * 100)) if story_ids else 100

    # Render concise Mermaid flowchart
    mmd_lines = ["flowchart LR"]
    for n in nodes[:30]:
        safe_id = re.sub(r"[^A-Za-z0-9_]", "_", n.id)
        safe_lbl = f"{n.id}: {n.label[:32]}".replace('"', "'")
        mmd_lines.append(f'    {safe_id}["{safe_lbl}"]')
    for e in edges[:45]:
        s_id = re.sub(r"[^A-Za-z0-9_]", "_", e.source)
        t_id = re.sub(r"[^A-Za-z0-9_]", "_", e.target)
        mmd_lines.append(f"    {s_id} -->|{e.relation}| {t_id}")

    graph = TraceabilityGraph(
        project_id=state.id,
        nodes=nodes,
        edges=edges,
        metrics={
            "total_nodes": len(nodes),
            "total_edges": len(edges),
            "must_features": len(must_feat_ids),
            "user_stories": len(story_ids),
            "stories_with_qa": len(covered_stories),
            "qa_coverage_pct": qa_cov,
            "orphan_count": len(orphans),
        },
        orphan_node_ids=orphans,
        mermaid="\n".join(mmd_lines),
    )

    if project_dir is not None:
        out_path = project_dir / ".productforge" / "traceability_graph.json"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(graph.model_dump_json(indent=2), encoding="utf-8")
    return graph


def compute_deterministic_impact(
    graph: TraceabilityGraph,
    node_id: str | None = None,
    change_description: str = "",
) -> ImpactAnalysisResult:
    """Traverse traceability graph upstream and downstream via BFS (0 tokens)."""
    by_id = {n.id: n for n in graph.nodes}
    fwd: dict[str, list[str]] = defaultdict(list)
    rev: dict[str, list[str]] = defaultdict(list)
    for e in graph.edges:
        fwd[e.source].append(e.target)
        rev[e.target].append(e.source)

    seeds: list[str] = []
    if node_id and node_id in by_id:
        seeds.append(node_id)
    elif change_description.strip():
        tokens = [w for w in re.findall(r"[a-zA-Z0-9_-]{3,}", change_description.lower())]
        for n in graph.nodes:
            hay = f"{n.id} {n.label} {n.stage}".lower()
            if any(t in hay for t in tokens):
                seeds.append(n.id)
        if not seeds and graph.nodes:
            seeds.append(graph.nodes[0].id)

    def bfs(adj: dict[str, list[str]], start_ids: list[str]) -> list[TraceabilityNode]:
        visited = set(start_ids)
        q = deque(start_ids)
        found: list[TraceabilityNode] = []
        while q:
            cur = q.popleft()
            for nxt in adj.get(cur, []):
                if nxt not in visited and nxt in by_id:
                    visited.add(nxt)
                    found.append(by_id[nxt])
                    q.append(nxt)
        return found

    upstream = bfs(rev, seeds)
    downstream = bfs(fwd, seeds)

    all_affected = [by_id[s] for s in seeds if s in by_id] + downstream
    affected_stages = list(dict.fromkeys(n.stage for n in all_affected))
    affected_artifacts = list(dict.fromkeys(n.artifact_path for n in all_affected if n.artifact_path))

    recs = [
        f"Revisar artefato `{art}` para refletir a alteração."
        for art in affected_artifacts
    ]
    if not recs:
        recs = ["Nenhum artefato downstream mapeado ainda — execute o pipeline para popular o grafo."]

    return ImpactAnalysisResult(
        project_id=graph.project_id,
        trigger_node_id=node_id or (seeds[0] if seeds else None),
        change_description=change_description,
        upstream_nodes=upstream,
        downstream_nodes=downstream,
        affected_stages=affected_stages,
        affected_artifacts=affected_artifacts,
        recommended_actions=recs,
        ai_summary=(
            f"Análise de impacto determinística identificou {len(downstream)} nó(s) downstream e "
            f"{len(affected_stages)} etapa(s) potencialmente impactada(s): {', '.join(affected_stages) or 'nenhuma'}."
        ),
    )


def _baselines_dir(project_dir: Path) -> Path:
    d = project_dir / ".productforge" / "baselines"
    d.mkdir(parents=True, exist_ok=True)
    return d


def create_baseline(project_dir: Path, state: ProjectState, label: str, note: str = "") -> BaselineSummary:
    safe_label = re.sub(r"[^a-zA-Z0-9._-]+", "-", label.strip()) or "v1.0"
    graph = build_traceability_graph(state, project_dir=project_dir)
    stage_versions = {k: v.version for k, v in state.stages.items()}
    summary = BaselineSummary(
        label=safe_label,
        note=note.strip(),
        created_at=utc_now_iso(),
        nodes_count=len(graph.nodes),
        decisions_count=len(state.decision_log),
        stage_versions=stage_versions,
    )
    payload = {
        "summary": summary.model_dump(),
        "graph": graph.model_dump(),
        "decisions_count": len(state.decision_log),
    }
    (_baselines_dir(project_dir) / f"{safe_label}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return summary


def list_baselines(project_dir: Path) -> list[BaselineSummary]:
    items: list[BaselineSummary] = []
    for path in sorted(_baselines_dir(project_dir).glob("*.json")):
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            items.append(BaselineSummary.model_validate(raw["summary"]))
        except Exception:
            continue
    return items


def compare_baselines(project_dir: Path, from_label: str, to_label: str) -> BaselineComparison:
    p_from = _baselines_dir(project_dir) / f"{from_label}.json"
    p_to = _baselines_dir(project_dir) / f"{to_label}.json"
    if not p_from.exists() or not p_to.exists():
        raise FileNotFoundError(f"Baseline '{from_label}' ou '{to_label}' não encontrada.")

    raw_from = json.loads(p_from.read_text(encoding="utf-8"))
    raw_to = json.loads(p_to.read_text(encoding="utf-8"))

    g_from = TraceabilityGraph.model_validate(raw_from["graph"])
    g_to = TraceabilityGraph.model_validate(raw_to["graph"])
    ids_from = {n.id: n for n in g_from.nodes}
    ids_to = {n.id: n for n in g_to.nodes}

    added = [n for nid, n in ids_to.items() if nid not in ids_from]
    removed = [n for nid, n in ids_from.items() if nid not in ids_to]

    v_from = raw_from["summary"].get("stage_versions") or {}
    v_to = raw_to["summary"].get("stage_versions") or {}
    changed_stages = [k for k in set(v_from) | set(v_to) if v_from.get(k) != v_to.get(k)]

    return BaselineComparison(
        from_label=from_label,
        to_label=to_label,
        added_nodes=added,
        removed_nodes=removed,
        changed_stages=sorted(changed_stages),
        new_decisions_count=int(raw_to["summary"].get("decisions_count", 0))
        - int(raw_from["summary"].get("decisions_count", 0)),
    )
