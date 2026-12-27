"""Cross-project Lessons Learned store alerting new Jarvis projects about past pitfalls."""

from __future__ import annotations

import json
from pathlib import Path

from pydantic import BaseModel, Field

from ..models.project import utc_now_iso


class LessonLearned(BaseModel):
    id: str
    title: str
    category: str = "Arquitetura"  # Produto | Arquitetura | Seguranca | UX | Operacao | FinOps
    what_happened: str
    preventive_rule: str
    tags: list[str] = Field(default_factory=list)
    source_project_id: str = "global"
    created_at: str = Field(default_factory=utc_now_iso)


_STARTER_LESSONS = [
    LessonLearned(
        id="LESSON-01",
        title="Evitar Discovery raso de rodada única",
        category="Produto",
        what_happened="Briefings curtos sem validação de regras de negócio geram retrabalho no backlog e na arquitetura.",
        preventive_rule="Sempre rodar pelo menos 2 rodadas do Discovery Radar até atingir >= 80% nas dimensões críticas.",
        tags=["discovery", "produto", "escopo"],
        source_project_id="auronforge-seed",
    ),
    LessonLearned(
        id="LESSON-02",
        title="Validar contratos e cálculos deterministicamente (0 tokens)",
        category="Arquitetura",
        what_happened="Confiar apenas em saída livre de LLM para planilhas, OpenAPI e SQL introduz erros sutis de sintaxe.",
        preventive_rule="Usar skills determinísticas (linters OpenAPI/SQL/Mermaid/.sd, RICE, FinOps e ciclos de backlog) antes de todo Gate.",
        tags=["arquitetura", "qualidade", "tokens"],
        source_project_id="auronforge-seed",
    ),
    LessonLearned(
        id="LESSON-03",
        title="Isolar previews HTML e normalizar caminhos de arquivo",
        category="Seguranca",
        what_happened="Renderizar HTML gerado por IA no mesmo origin ou aceitar paths relativos sem validação abre vetores XSS e Path Traversal.",
        preventive_rule="Sempre usar iframe sandbox sem allow-same-origin e validar Path.resolve().is_relative_to(project_dir) no backend.",
        tags=["seguranca", "appsec", "xss"],
        source_project_id="auronforge-seed",
    ),
]


class LessonsMemory:
    """Persists and retrieves cross-project lessons learned across the workspace."""

    def __init__(self, workspaces_dir: Path) -> None:
        self.store_dir = workspaces_dir / ".jarvis_memory"
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.store_file = self.store_dir / "lessons_learned.json"
        if not self.store_file.exists():
            self._save(_STARTER_LESSONS)

    def _save(self, items: list[LessonLearned]) -> None:
        self.store_file.write_text(
            json.dumps([i.model_dump() for i in items], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def list_lessons(self) -> list[LessonLearned]:
        if not self.store_file.exists():
            return []
        raw = json.loads(self.store_file.read_text(encoding="utf-8"))
        return [LessonLearned.model_validate(item) for item in raw]

    def add_lesson(
        self,
        title: str,
        category: str,
        what_happened: str,
        preventive_rule: str,
        tags: list[str] | None = None,
        source_project_id: str = "global",
    ) -> LessonLearned:
        items = self.list_lessons()
        lesson = LessonLearned(
            id=f"LESSON-{len(items) + 1:02d}",
            title=title.strip(),
            category=category.strip() or "Arquitetura",
            what_happened=what_happened.strip(),
            preventive_rule=preventive_rule.strip(),
            tags=[t.strip().lower() for t in (tags or []) if t.strip()],
            source_project_id=source_project_id,
        )
        items.append(lesson)
        self._save(items)
        return lesson

    def delete_lesson(self, lesson_id: str) -> bool:
        items = self.list_lessons()
        kept = [i for i in items if i.id != lesson_id]
        if len(kept) == len(items):
            return False
        self._save(kept)
        return True

    def format_for_prompt(self, limit: int = 8) -> str:
        items = self.list_lessons()[-limit:]
        if not items:
            return ""
        lines = ["MEMÓRIA DE LIÇÕES APRENDIDAS DE PROJETOS ANTERIORES (RESPEITE E ALERTE SE HOUVER RISCO SIMILAR):"]
        for it in items:
            lines.append(f"- [{it.id}] ({it.category}) {it.title}: {it.preventive_rule}")
        return "\n".join(lines)
