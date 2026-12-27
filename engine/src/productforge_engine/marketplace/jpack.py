"""Marketplace `.jpack` packager and secure importer for Jarvis Skills & Playbooks."""

from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from pydantic import BaseModel, Field

from ..models.project import utc_now_iso
from ..squad.playbooks import PlaybookRegistry
from ..squad.skill_runtime import SkillRegistry


class JPackManifest(BaseModel):
    pack_id: str
    name: str
    version: str = "1.0.0"
    author: str = "AuronForge Community"
    description: str = ""
    skills: list[str] = Field(default_factory=list)
    playbooks: list[str] = Field(default_factory=list)
    checksums: dict[str, str] = Field(default_factory=dict)
    created_at: str = Field(default_factory=utc_now_iso)


class JPackImportResult(BaseModel):
    pack_id: str
    name: str
    version: str
    installed_skills: list[str] = Field(default_factory=list)
    installed_playbooks: list[str] = Field(default_factory=list)
    skipped_files: list[str] = Field(default_factory=list)
    message: str


def _safe_rel(name: str) -> Path:
    norm = name.replace("\\", "/").lstrip("/")
    p = Path(norm)
    if p.is_absolute() or ".." in p.parts:
        raise ValueError(f"Caminho inseguro no pacote .jpack: '{name}'")
    return p


class JPackManager:
    """Exports and imports versioned `.jpack` bundles of Skills & Playbooks safely."""

    def __init__(
        self,
        skills_dir: Path,
        playbooks_dir: Path,
        skill_registry: SkillRegistry,
        playbook_registry: PlaybookRegistry,
    ) -> None:
        self.skills_dir = skills_dir
        self.playbooks_dir = playbooks_dir
        self.skill_registry = skill_registry
        self.playbook_registry = playbook_registry

    def export_pack_bytes(
        self,
        name: str,
        skill_ids: list[str] | None = None,
        playbook_ids: list[str] | None = None,
        author: str = "AuronForge",
        description: str = "",
        version: str = "1.0.0",
    ) -> tuple[str, bytes, JPackManifest]:
        pack_id = re.sub(r"[^a-z0-9-]+", "-", name.strip().lower()).strip("-") or "jarvis-pack"
        chosen_skills = skill_ids if skill_ids is not None else [s.id for s in self.skill_registry.list_skills()]
        chosen_playbooks = playbook_ids if playbook_ids is not None else [p.id for p in self.playbook_registry.list_playbooks()]

        buf = io.BytesIO()
        checksums: dict[str, str] = {}
        included_skills: list[str] = []
        included_playbooks: list[str] = []

        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for sid in chosen_skills:
                sk = self.skill_registry.get(sid)
                if not sk or not sk.source_path:
                    continue
                skill_folder = Path(sk.source_path).parent
                included_skills.append(sid)
                for fpath in sorted(skill_folder.rglob("*")):
                    if not fpath.is_file() or "__pycache__" in fpath.parts or fpath.suffix == ".pyc":
                        continue
                    rel_under_skills = fpath.resolve().relative_to(self.skills_dir.resolve()).as_posix()
                    arc = f"skills/{rel_under_skills}"
                    raw = fpath.read_bytes()
                    checksums[arc] = hashlib.sha256(raw).hexdigest()
                    zf.writestr(arc, raw)

            for pid in chosen_playbooks:
                pb_path = self.playbooks_dir / f"{pid}.yaml"
                if not pb_path.exists():
                    continue
                included_playbooks.append(pid)
                arc = f"playbooks/{pb_path.name}"
                raw = pb_path.read_bytes()
                checksums[arc] = hashlib.sha256(raw).hexdigest()
                zf.writestr(arc, raw)

            manifest = JPackManifest(
                pack_id=pack_id,
                name=name.strip(),
                version=version,
                author=author,
                description=description,
                skills=included_skills,
                playbooks=included_playbooks,
                checksums=checksums,
            )
            zf.writestr("jpack.json", manifest.model_dump_json(indent=2))

        filename = f"{pack_id}-{version}.jpack"
        return filename, buf.getvalue(), manifest

    def import_pack_bytes(
        self,
        raw_bytes: bytes,
        allow_deterministic_code: bool = False,
    ) -> JPackImportResult:
        buf = io.BytesIO(raw_bytes)
        if not zipfile.is_zipfile(buf):
            raise ValueError("Arquivo inválido: um .jpack deve ser um pacote ZIP válido.")
        buf.seek(0)

        installed_skills: list[str] = []
        installed_playbooks: list[str] = []
        skipped: list[str] = []

        with zipfile.ZipFile(buf, "r") as zf:
            if "jpack.json" not in zf.namelist():
                raise ValueError("Manifesto 'jpack.json' ausente no arquivo .jpack.")
            manifest = JPackManifest.model_validate_json(zf.read("jpack.json").decode("utf-8"))

            for entry in zf.infolist():
                if entry.is_dir() or entry.filename == "jpack.json":
                    continue
                rel = _safe_rel(entry.filename)
                raw = zf.read(entry.filename)

                # Verify checksum if present in manifest
                expected_hash = manifest.checksums.get(entry.filename)
                if expected_hash and hashlib.sha256(raw).hexdigest() != expected_hash:
                    raise ValueError(f"Checksum inválido para '{entry.filename}' no pacote .jpack.")

                # Security guardrail: block arbitrary Python execution unless explicitly opted in
                if rel.suffix.lower() == ".py" and not allow_deterministic_code:
                    skipped.append(f"{entry.filename} (código .py bloqueado sem allow_deterministic_code=true)")
                    continue

                if rel.parts[0] == "skills" and len(rel.parts) >= 3:
                    dest = (self.skills_dir / Path(*rel.parts[1:])).resolve()
                    if not dest.is_relative_to(self.skills_dir.resolve()):
                        raise ValueError("Path traversal detectado em skills/.")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(raw)
                    if dest.name == "SKILL.md":
                        installed_skills.append(dest.parent.name)
                elif rel.parts[0] == "playbooks" and len(rel.parts) == 2 and rel.suffix.lower() in (".yaml", ".yml"):
                    dest = (self.playbooks_dir / rel.name).resolve()
                    if not dest.is_relative_to(self.playbooks_dir.resolve()):
                        raise ValueError("Path traversal detectado em playbooks/.")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(raw)
                    installed_playbooks.append(dest.stem)
                else:
                    skipped.append(entry.filename)

        self.skill_registry.reload()
        self.playbook_registry.reload()

        return JPackImportResult(
            pack_id=manifest.pack_id,
            name=manifest.name,
            version=manifest.version,
            installed_skills=sorted(set(installed_skills)),
            installed_playbooks=sorted(set(installed_playbooks)),
            skipped_files=skipped,
            message=(
                f"Pacote '{manifest.name}' v{manifest.version} instalado: "
                f"{len(set(installed_skills))} skill(s), {len(set(installed_playbooks))} playbook(s)."
            ),
        )
