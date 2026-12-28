"""End-to-end tests for Jarvis Onda 1 + Onda 2: 8 stages, 16 roles, 13 skills, FinOps, UX HTML prototypes, OpenAPI/SQL, AppSec/Pentest/QA/LGPD."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from productforge_engine.api.app import create_app
from productforge_engine.config import EngineSettings
from productforge_engine.squad.skill_runtime import SkillRegistry

REPO_ROOT = Path(__file__).resolve().parents[2]


def _make_settings(tmp_path: Path) -> EngineSettings:
    return EngineSettings(
        workspaces_dir=tmp_path / "workspaces",
        skills_dir=REPO_ROOT / "skills",
        playbooks_dir=REPO_ROOT / "playbooks",
        knowledge_dir=REPO_ROOT / "knowledge",
        default_provider="mock:demo",
        enable_local_clis=True,
        minerva_mode="disabled",
        ultron_mode="disabled",
    )


def test_deterministic_skills_onda1_and_onda2() -> None:
    reg = SkillRegistry(REPO_ROOT / "skills")
    assert len(reg.list_skills()) >= 12

    # 1. Backlog cycle detection (0 tokens)
    bad_backlog = {
        "epics": [{"id": "EP-01", "title": "Core"}],
        "user_stories": [
            {"id": "US-01", "epic_id": "EP-01", "acceptance_criteria": ["AC"], "story_points": 3, "dependencies": ["US-02"]},
            {"id": "US-02", "epic_id": "EP-01", "acceptance_criteria": ["AC"], "story_points": 4, "dependencies": ["US-01"]},
        ],
    }
    res = reg.run_deterministic_skill("backlog-integrity-audit", bad_backlog)
    assert res.passed is False
    assert any("circular" in e.lower() for e in res.errors)

    # 2. Diagram linter catches unclosed alt block
    bad_spec = {
        "mermaid_diagrams": [{"title": "Arch", "code": "invalid header\nA --> B"}],
        "sequence_diagrams": [{"title": "Flow", "sequencediagram_org_syntax": "title Flow\nA->B: hi\nalt ok\nB-->A: yes"}],
    }
    assert reg.run_deterministic_skill("diagram-linter", bad_spec).passed is False

    # 3. OpenAPI linter catches invalid version / missing paths
    assert reg.run_deterministic_skill("openapi-linter", {"openapi_yaml": "openapi: 2.0\ninfo: {}"}).passed is False
    ok_oa = reg.run_deterministic_skill(
        "openapi-linter",
        {"openapi_yaml": "openapi: 3.1.0\ninfo:\n  title: Test\npaths:\n  /ping:\n    get:\n      responses:\n        '200': {description: ok}"},
    )
    assert ok_oa.passed is True
    assert ok_oa.metrics["endpoints_count"] == 1

    # 4. SQL DDL linter catches unbalanced parens / missing tables
    assert reg.run_deterministic_skill("sql-ddl-linter", {"schema_sql": "CREATE TABLE x (id INT;"}).passed is False
    ok_sql = reg.run_deterministic_skill(
        "sql-ddl-linter",
        {"schema_sql": "CREATE TABLE users (id UUID PRIMARY KEY); CREATE INDEX idx_u ON users(id);"},
    )
    assert ok_sql.passed is True

    # 5. FinOps calculator catches negative cost
    assert reg.run_deterministic_skill("finops-calculator", {"cost_items": [{"item": "Bad", "amount_brl": -10}]}).passed is False

    # 6. Security/QA audit catches empty threat model
    assert reg.run_deterministic_skill("security-qa-audit", {"threats": [], "pentest_scenarios": [], "qa_test_cases": []}).passed is False


def test_full_jarvis_onda2_8_stages_end_to_end(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    client = TestClient(app)

    # 1. Doctor reports 16 roles, >=12 skills, KBs, and 3 bridges
    doc = client.get("/api/doctor").json()
    assert doc["roles_count"] == 16
    assert doc["skills_count"] >= 12
    assert {b["name"] for b in doc["bridges"]} == {"ultron", "alexandria", "minerva"}

    # 2. Create project
    resp = client.post(
        "/api/projects",
        json={
            "name": "Jarvis Onda2 Suite",
            "idea": "Plataforma completa de Squads Híbridas com FinOps, Protótipos HTML, OpenAPI/SQL e AppSec Pentest.",
            "default_provider": "mock:demo",
        },
    )
    assert resp.status_code == 200
    project_id = resp.json()["id"]
    assert len(resp.json()["stages"]) == 8

    # 3. Context Hub DOCX upload
    docx_buf = io.BytesIO()
    d = DocxDocument()
    d.add_heading("RFP do Cliente", level=1)
    d.add_paragraph("Precisa de OpenAPI 3.1, protótipos navegáveis e plano de Pentest.")
    d.save(docx_buf)
    docx_buf.seek(0)
    up = client.post(
        f"/api/projects/{project_id}/sources",
        files={"file": ("rfp.docx", docx_buf.read(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
        data={"notes": "RFP oficial"},
    )
    assert up.status_code == 200 and up.json()["id"] == "SRC-01"

    # 4. Discovery Radar (2 rounds)
    c1 = client.post(f"/api/projects/{project_id}/stages/discovery/clarify", json={})
    assert c1.status_code == 200 and len(c1.json()["stages"]["discovery"]["discovery_radar"]["dimensions"]) == 7
    c2 = client.post(
        f"/api/projects/{project_id}/stages/discovery/clarify",
        json={"answers": {"R1Q1": "Aprovação humana por etapa"}},
    )
    assert c2.status_code == 200 and c2.json()["stages"]["discovery"]["discovery_radar"]["round_number"] == 2

    # 5. Run and approve all 7 AI/Hybrid stages in sequence
    for stage in ("discovery", "business", "strategy", "ux", "backlog", "architect", "security_qa"):
        r_res = client.post(f"/api/projects/{project_id}/stages/{stage}/run", json={})
        assert r_res.status_code == 200, f"Stage {stage} failed: {r_res.text}"
        rec = r_res.json()["stages"][stage]
        assert rec["status"] == "awaiting_approval"
        assert rec["quality_score"] is not None
        assert len(rec["deterministic_checks"]) >= 1

        a_res = client.post(f"/api/projects/{project_id}/stages/{stage}/approve", json={"note": f"OK {stage}"})
        assert a_res.status_code == 200

    # 6. Export full bundle & verify EVERY Onda 2 artifact exists
    exp = client.post(f"/api/projects/{project_id}/export")
    assert exp.status_code == 200
    rel_paths = {a["relative_path"] for a in exp.json()["artifacts"]}

    expected_onda2 = {
        "01-discovery/discovery.docx",
        "02-business/lean-canvas-finops.md",
        "02-business/lean-canvas-finops.docx",
        "02-business/viabilidade-custos.xlsx",
        "03-roadmap-mvp/roadmap.xlsx",
        "04-ux/ux-jornadas.md",
        "04-ux/mapa-telas.mmd",
        "04-ux/prototypes/dashboard-mvp.html",
        "05-backlog/backlog.xlsx",
        "06-tech-spec/openapi.yaml",
        "06-tech-spec/schema.sql",
        "06-tech-spec/tracking-plan.xlsx",
        "06-tech-spec/diagrams/fluxo-principal.sd",
        "07-security-qa/security-pentest-qa.md",
        "07-security-qa/security-pentest-qa.docx",
        "07-security-qa/pentest-checklist.xlsx",
        "07-security-qa/qa-test-cases.xlsx",
        "07-security-qa/mapa-dados-lgpd.xlsx",
        "08-export/gestao-completa.xlsx",
        f"08-export/{project_id}-pacote-completo.zip",
    }
    assert expected_onda2.issubset(rel_paths), f"Missing: {expected_onda2 - rel_paths}"

    # 7. Verify FinOps Excel has live formulas & 12-month projection
    finops_xlsx = tmp_path / "workspaces" / project_id / "02-business" / "viabilidade-custos.xlsx"
    wb_fin = load_workbook(finops_xlsx, data_only=False)
    assert set(["Resumo FinOps", "Planos", "Custos", "Projecao 12M"]).issubset(set(wb_fin.sheetnames))
    assert str(wb_fin["Resumo FinOps"]["B4"].value).startswith("=SUMIF(")
    wb_fin.close()

    # 8. Verify HTML prototype has Minerva section hook
    proto_html = client.get(
        f"/api/projects/{project_id}/artifacts/content",
        params={"path": "04-ux/prototypes/dashboard-mvp.html"},
    ).json()["content"]
    assert "data-minerva-section" in proto_html

    # 9. Verify ZIP contains contracts, prototypes, and security spreadsheets
    zip_path = tmp_path / "workspaces" / project_id / "08-export" / f"{project_id}-pacote-completo.zip"
    with zipfile.ZipFile(zip_path) as zf:
        names = set(zf.namelist())
        assert "06-tech-spec/openapi.yaml" in names
        assert "06-tech-spec/schema.sql" in names
        assert "04-ux/prototypes/dashboard-mvp.html" in names
        assert "07-security-qa/pentest-checklist.xlsx" in names


def test_optional_stage_skip_workflow(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    client = TestClient(app)

    pid = client.post(
        "/api/projects",
        json={"name": "Lean API", "idea": "API interna simples sem necessidade de UX ou FinOps.", "default_provider": "mock:demo"},
    ).json()["id"]

    # Complete discovery -> unlocks business
    assert client.post(f"/api/projects/{pid}/stages/discovery/run", json={}).status_code == 200
    assert client.post(f"/api/projects/{pid}/stages/discovery/approve", json={}).status_code == 200

    # Skip optional business stage -> unlocks strategy immediately!
    sk = client.post(f"/api/projects/{pid}/stages/business/skip", json={"reason": "API interna"})
    assert sk.status_code == 200
    assert sk.json()["stages"]["business"]["status"] == "skipped"
    assert sk.json()["stages"]["strategy"]["status"] == "pending"
    assert sk.json()["current_stage"] == "strategy"


def test_jarvis_onda3_playbooks_lessons_traceability_baselines_and_handoff(tmp_path: Path) -> None:
    app = create_app(_make_settings(tmp_path))
    client = TestClient(app)

    # 1. Verify 5 playbooks & starter lessons learned
    pbs = client.get("/api/playbooks").json()
    assert len(pbs) >= 5
    assert any(p["id"] == "api-microservice" for p in pbs)

    lessons = client.get("/api/lessons").json()
    assert len(lessons) >= 3
    added_lesson = client.post(
        "/api/lessons",
        json={
            "title": "Validar limites de taxa em APIs",
            "category": "Seguranca",
            "what_happened": "API sem rate-limit sofreu abuso em staging",
            "preventive_rule": "Sempre configurar rate-limiting por IP/chave",
            "tags": ["api", "appsec"],
        },
    )
    assert added_lesson.status_code == 200

    # 2. Create project using 'saas-b2b' Playbook
    created = client.post(
        "/api/projects",
        json={
            "name": "Auron SaaS Onda3",
            "idea": "Plataforma SaaS B2B com rastreabilidade, baselines e handoff para coding agents.",
            "default_provider": "mock:demo",
            "playbook_id": "saas-b2b",
        },
    )
    assert created.status_code == 200
    pid = created.json()["id"]
    seats = {s["role_id"]: s["mode"] for s in created.json()["squad"]["seats"]}
    assert seats["legal_dpo"] == "agent"
    assert seats["mobile"] == "off"

    # 3. Run Discovery -> Strategy -> Backlog -> save Baseline v1.0
    for st in ("discovery", "business", "strategy", "ux", "backlog"):
        assert client.post(f"/api/projects/{pid}/stages/{st}/run", json={}).status_code == 200
        assert client.post(f"/api/projects/{pid}/stages/{st}/approve", json={}).status_code == 200

    b1 = client.post(f"/api/projects/{pid}/baselines", json={"label": "v1.0", "note": "Backlog aprovado"})
    assert b1.status_code == 200
    assert b1.json()["nodes_count"] > 5

    # 4. Run Architect + Security/QA -> save Baseline v1.1 & compare v1.0 vs v1.1
    for st in ("architect", "security_qa"):
        assert client.post(f"/api/projects/{pid}/stages/{st}/run", json={}).status_code == 200
        assert client.post(f"/api/projects/{pid}/stages/{st}/approve", json={}).status_code == 200

    b2 = client.post(f"/api/projects/{pid}/baselines", json={"label": "v1.1", "note": "Spec e AppSec aprovados"})
    assert b2.status_code == 200
    assert b2.json()["nodes_count"] > b1.json()["nodes_count"]

    cmp = client.get(f"/api/projects/{pid}/baselines/compare", params={"from_label": "v1.0", "to_label": "v1.1"}).json()
    assert len(cmp["added_nodes"]) >= 5
    assert "architect" in cmp["changed_stages"]

    # 5. Traceability Graph & Deterministic Impact Analysis (0 tokens)
    graph = client.get(f"/api/projects/{pid}/traceability").json()
    assert graph["metrics"]["total_nodes"] >= 15
    assert graph["metrics"]["total_edges"] >= 10
    assert graph["metrics"]["qa_coverage_pct"] > 0

    imp = client.post(f"/api/projects/{pid}/impact", json={"node_id": "US-01"}).json()
    assert len(imp["downstream_nodes"]) >= 1
    assert "backlog" in imp["affected_stages"]

    # 6. Dev-Ready Handoff generation (CLAUDE.md, AGENTS.md, specs/, topological tasks/) + Target Repo export
    target_repo = tmp_path / "target_app_repo"
    handoff = client.post(
        f"/api/projects/{pid}/handoff/generate",
        json={"target_repo_path": str(target_repo)},
    ).json()
    assert len(handoff["tasks"]) >= 5
    assert (target_repo / "CLAUDE.md").exists()
    assert (target_repo / "AGENTS.md").exists()
    assert (target_repo / "specs" / "openapi.yaml").exists()
    assert (target_repo / "specs" / "schema.sql").exists()
    assert (target_repo / "tasks" / "manifest.json").exists()
    # Topological order check: US-01 has no deps and must come before US-02/US-03/US-04
    story_order = [t["story_id"] for t in handoff["tasks"]]
    assert story_order.index("US-01") < story_order.index("US-02") < story_order.index("US-03") < story_order.index("US-04")

    # 7. Coding Agent Orchestrator: Safe Dry-Run + Mock execution against target_repo
    dry = client.post(
        f"/api/projects/{pid}/handoff/execute-task",
        json={"task_id": "TASK-01", "provider": "mock:demo", "dry_run": True},
    ).json()
    assert dry["status"] == "dry_run"
    assert dry["branch_name"].startswith("jarvis/task-01")

    real_mock = client.post(
        f"/api/projects/{pid}/handoff/execute-task",
        json={"task_id": "TASK-01", "provider": "mock:demo", "target_repo_path": str(target_repo), "dry_run": False},
    ).json()
    assert real_mock["status"] == "done"


def test_jarvis_onda4_collab_otp_byok_and_jpack(tmp_path: Path) -> None:
    # Use isolated copies of skills/playbooks for .jpack import testing
    iso_skills = tmp_path / "skills"
    iso_playbooks = tmp_path / "playbooks"
    import shutil

    shutil.copytree(REPO_ROOT / "skills", iso_skills)
    shutil.copytree(REPO_ROOT / "playbooks", iso_playbooks)

    settings = EngineSettings(
        workspaces_dir=tmp_path / "workspaces",
        skills_dir=iso_skills,
        playbooks_dir=iso_playbooks,
        knowledge_dir=REPO_ROOT / "knowledge",
        default_provider="mock:demo",
        enable_local_clis=False,
        auth_mode="otp",
        master_secret="unit-test-secret-key-123",
        expose_dev_otp=True,
        minerva_mode="disabled",
        ultron_mode="disabled",
    )
    app = create_app(settings)
    client = TestClient(app)

    # 1. OTP Auth enforcement in `otp` mode
    assert client.get("/api/auth/me").status_code == 401
    ch = client.post("/api/auth/request-otp", json={"email": "colega@auronforge.com"}).json()
    assert ch["dev_otp_preview"] and len(ch["dev_otp_preview"]) == 6
    ver = client.post("/api/auth/verify-otp", json={"email": "colega@auronforge.com", "code": ch["dev_otp_preview"]})
    assert ver.status_code == 200
    token = ver.json()["token"]
    auth_headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/auth/me", headers=auth_headers).json()["user"]["email"] == "colega@auronforge.com"

    # 2. Team, Comments, Decision Votes & Audit Trail
    pid = client.post(
        "/api/projects",
        json={"name": "Collab Beta", "idea": "Projeto de teste de colaboração Beta na Onda 4.", "default_provider": "mock:demo"},
    ).json()["id"]

    cmt = client.post(
        f"/api/projects/{pid}/comments",
        json={"artifact_path": "00-briefing.md", "body": "Revisar persona B2B"},
        headers=auth_headers,
    )
    assert cmt.status_code == 200
    cid = cmt.json()["id"]
    res_cmt = client.post(f"/api/projects/{pid}/comments/{cid}/resolve")
    assert res_cmt.status_code == 200 and res_cmt.json()["resolved"] is True

    vote = client.post(
        f"/api/projects/{pid}/votes",
        json={"target_id": "gate:discovery", "vote": "approve", "note": "Escopo claro"},
        headers=auth_headers,
    )
    assert vote.status_code == 200 and vote.json()["vote"] == "approve"

    audit = client.get(f"/api/projects/{pid}/audit").json()
    assert len(audit) >= 2
    assert any(ev["action"] == "vote:approve" and ev["actor_email"] == "colega@auronforge.com" for ev in audit)

    # 3. Encrypted BYOK Vault activates provider live without restart
    assert any(p["provider_id"] == "api:gemini" and not p["available"] for p in client.get("/api/doctor").json()["providers"])
    saved_key = client.put(
        "/api/byok/keys",
        json={"provider_id": "api:gemini", "api_key": "AIzaSyTestSecretKey987654321"},
        headers=auth_headers,
    )
    assert saved_key.status_code == 200
    assert saved_key.json()["masked_key"] == "AIza...4321"
    # Provider is now immediately available!
    assert any(p["provider_id"] == "api:gemini" and p["available"] for p in client.get("/api/doctor").json()["providers"])
    # Vault file on disk never stores plaintext key
    vault_raw = (tmp_path / "workspaces" / ".jarvis_memory" / "byok_vault.json").read_text(encoding="utf-8")
    assert "AIzaSyTestSecretKey987654321" not in vault_raw

    # 4. Marketplace .jpack export + safe import (blocks .py unless allow_deterministic_code=true)
    exp = client.post("/api/marketplace/export", json={"name": "Auron Pack", "version": "1.0.0"})
    assert exp.status_code == 200
    jpack_bytes = exp.content

    imp_safe = client.post(
        "/api/marketplace/import",
        files={"file": ("auron-pack.jpack", jpack_bytes, "application/octet-stream")},
        data={"allow_deterministic_code": "false"},
    )
    assert imp_safe.status_code == 200
    assert len(imp_safe.json()["installed_playbooks"]) >= 5
    assert any(".py" in s for s in imp_safe.json()["skipped_files"])

    imp_full = client.post(
        "/api/marketplace/import",
        files={"file": ("auron-pack.jpack", jpack_bytes, "application/octet-stream")},
        data={"allow_deterministic_code": "true"},
    )
    assert imp_full.status_code == 200
    assert len(imp_full.json()["installed_skills"]) >= 12


def test_jarvis_remote_mcp_jsonrpc(tmp_path: Path) -> None:
    import json

    app = create_app(_make_settings(tmp_path))
    client = TestClient(app)

    # 1. Discovery endpoint (GET /api/mcp)
    info = client.get("/api/mcp")
    assert info.status_code == 200
    info_json = info.json()
    assert info_json["name"] == "jarvis"
    assert info_json["tools_count"] == 18
    assert info_json["resources_count"] == 4

    # 2. Initialize + notification + ping
    init = client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
    assert init.status_code == 200
    assert init.json()["result"]["serverInfo"]["name"] == "jarvis"

    notif = client.post("/api/mcp", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert notif.status_code == 202

    ping = client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 2, "method": "ping"})
    assert ping.status_code == 200 and ping.json()["result"] == {}

    # 3. tools/list and resources/list + resources/read
    tools_res = client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 3, "method": "tools/list"}).json()
    tool_names = {t["name"] for t in tools_res["result"]["tools"]}
    assert len(tool_names) == 18
    assert {"jarvis_doctor", "jarvis_create_project", "jarvis_run_stage", "jarvis_generate_handoff"}.issubset(tool_names)

    res_list = client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 4, "method": "resources/list"}).json()
    assert len(res_list["result"]["resources"]) == 4

    roles_read = client.post(
        "/api/mcp",
        json={"jsonrpc": "2.0", "id": 5, "method": "resources/read", "params": {"uri": "jarvis://roles"}},
    ).json()
    roles_data = json.loads(roles_read["result"]["contents"][0]["text"])
    assert len(roles_data) == 16

    # 4. tools/call end-to-end: doctor -> create_project -> run_stage -> approve_stage -> traceability -> handoff
    def call_tool(req_id: int, name: str, arguments: dict) -> dict:
        resp = client.post(
            "/api/mcp",
            json={
                "jsonrpc": "2.0",
                "id": req_id,
                "method": "tools/call",
                "params": {"name": name, "arguments": arguments},
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert "result" in body and not body["result"].get("isError"), f"Tool {name} failed: {body}"
        return json.loads(body["result"]["content"][0]["text"])

    doc = call_tool(10, "jarvis_doctor", {})
    assert doc["roles_count"] == 16

    proj = call_tool(
        11,
        "jarvis_create_project",
        {"name": "MCP SaaS Test", "idea": "Produto criado via Jarvis MCP Server.", "playbook_id": "saas-b2b", "default_provider": "mock:demo"},
    )
    pid = proj["id"]

    ran = call_tool(12, "jarvis_run_stage", {"project_id": pid, "stage": "discovery"})
    assert ran["stages"]["discovery"]["status"] == "awaiting_approval"

    appr = call_tool(13, "jarvis_approve_stage", {"project_id": pid, "stage": "discovery", "note": "Aprovado via MCP"})
    assert appr["stages"]["discovery"]["status"] == "approved"

    trace = call_tool(14, "jarvis_get_traceability", {"project_id": pid})
    assert trace["metrics"]["total_nodes"] >= 1

    handoff = call_tool(15, "jarvis_generate_handoff", {"project_id": pid})
    assert any(f.endswith("CLAUDE.md") for f in handoff["files"])

    claude_md = call_tool(16, "jarvis_read_artifact", {"project_id": pid, "relative_path": "09-handoff/CLAUDE.md"})
    assert "MCP SaaS Test" in claude_md["content"]


def test_context_hub_byok_vision_audio_and_sse_events(tmp_path: Path, monkeypatch) -> None:
    import asyncio
    from productforge_engine.context_hub import ingest as ingest_mod

    app = create_app(_make_settings(tmp_path))
    client = TestClient(app)

    # Save Gemini key ONLY in encrypted BYOK Vault (env/settings key is None)
    saved = client.put("/api/byok/keys", json={"provider_id": "api:gemini", "api_key": "AIzaSyByokMultimodalKey12345"})
    assert saved.status_code == 200

    # Mock Gemini Vision & Audio functions to verify they receive the BYOK key live
    seen_calls: list[tuple[str, str]] = []

    async def fake_vision(path: Path, api_key: str, model: str) -> str:
        seen_calls.append(("vision", api_key))
        return "Tela de checkout com botões Pix e Cartão."

    async def fake_audio(path: Path, api_key: str, model: str) -> str:
        seen_calls.append(("audio", api_key))
        return "Reunião: cliente exigiu autenticação OTP e exportação XLSX."

    monkeypatch.setattr(ingest_mod, "_analyze_image_with_gemini", fake_vision)
    monkeypatch.setattr(ingest_mod, "_transcribe_audio_with_gemini", fake_audio)

    pid = client.post(
        "/api/projects",
        json={"name": "Multimodal BYOK", "idea": "Projeto para validar Vision, Áudio BYOK e SSE.", "default_provider": "mock:demo"},
    ).json()["id"]

    # 1. Image upload triggers Vision using BYOK key
    img_res = client.post(
        f"/api/projects/{pid}/sources",
        files={"file": ("wireframe.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        data={"notes": "Print da tela atual"},
    )
    assert img_res.status_code == 200
    assert "Tela de checkout" in img_res.json()["extracted_text"]

    # 2. Audio upload triggers automatic Speech-to-Text using BYOK key
    aud_res = client.post(
        f"/api/projects/{pid}/sources",
        files={"file": ("briefing.mp3", b"ID3fakemp3bytes", "audio/mpeg")},
        data={"notes": "Gravação do cliente"},
    )
    assert aud_res.status_code == 200
    assert "Transcrição automática via Gemini Audio" in aud_res.json()["extracted_text"]
    assert "autenticação OTP" in aud_res.json()["extracted_text"]
    assert seen_calls == [
        ("vision", "AIzaSyByokMultimodalKey12345"),
        ("audio", "AIzaSyByokMultimodalKey12345"),
    ]

    # 3. Verify EventBus publishes granular cross_review_opinion + deterministic_checks_done + gate_ready
    captured_types: list[str] = []

    async def run_and_capture() -> None:
        bus = app.state.event_bus
        orch = app.state.orchestrator
        q: asyncio.Queue = asyncio.Queue()
        bus._subscribers.setdefault(pid, []).append(q)
        try:
            await orch.run_stage(pid, StageName.DISCOVERY)
            while not q.empty():
                ev = q.get_nowait()
                captured_types.append(ev["type"])
        finally:
            bus._subscribers[pid].remove(q)

    from productforge_engine.models.project import StageName

    asyncio.run(run_and_capture())
    assert "stage_running" in captured_types
    assert "cross_review_opinion" in captured_types
    assert "deterministic_checks_done" in captured_types
    assert "gate_ready" in captured_types


def test_jarvis_mcp_auth_enforcement(tmp_path: Path) -> None:
    # 1. Local mode (default) allows MCP without auth
    local_client = TestClient(create_app(_make_settings(tmp_path / "local")))
    assert local_client.get("/api/mcp").json()["auth_required"] is False
    ok_local = local_client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"})
    assert ok_local.status_code == 200

    # 2. OTP + static MCP API Key mode enforces 401 when unauthenticated, accepts OTP Bearer or X-API-Key
    sec_settings = EngineSettings(
        workspaces_dir=tmp_path / "secure" / "workspaces",
        skills_dir=REPO_ROOT / "skills",
        playbooks_dir=REPO_ROOT / "playbooks",
        knowledge_dir=REPO_ROOT / "knowledge",
        default_provider="mock:demo",
        enable_local_clis=False,
        auth_mode="otp",
        master_secret="mcp-auth-test-secret",
        expose_dev_otp=True,
        mcp_api_key="jarvis-mcp-secret-key-999",
        minerva_mode="disabled",
        ultron_mode="disabled",
    )
    sec_client = TestClient(create_app(sec_settings))
    assert sec_client.get("/api/mcp").json()["auth_required"] is True

    # Missing or wrong token -> 401
    assert sec_client.post("/api/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "ping"}).status_code == 401
    assert (
        sec_client.post(
            "/api/jsonrpc",
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
            headers={"Authorization": "Bearer wrong-key"},
        ).status_code
        == 401
    )

    # Static MCP key via Bearer or X-API-Key -> 200
    assert (
        sec_client.post(
            "/api/mcp",
            json={"jsonrpc": "2.0", "id": 2, "method": "ping"},
            headers={"Authorization": "Bearer jarvis-mcp-secret-key-999"},
        ).status_code
        == 200
    )
    assert (
        sec_client.post(
            "/api/jsonrpc",
            json={"jsonrpc": "2.0", "id": 3, "method": "ping"},
            headers={"X-API-Key": "jarvis-mcp-secret-key-999"},
        ).status_code
        == 200
    )

    # Valid OTP Bearer token -> 200
    ch = sec_client.post("/api/auth/request-otp", json={"email": "colega@jarvis.local"}).json()
    tok = sec_client.post(
        "/api/auth/verify-otp",
        json={"email": "colega@jarvis.local", "code": ch["dev_otp_preview"]},
    ).json()["token"]
    assert (
        sec_client.post(
            "/api/mcp",
            json={"jsonrpc": "2.0", "id": 4, "method": "ping"},
            headers={"Authorization": f"Bearer {tok}"},
        ).status_code
        == 200
    )



