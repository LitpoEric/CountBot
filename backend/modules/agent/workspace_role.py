"""Workspace Manager - role 文档管理。"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from loguru import logger

WORKSPACE_DOC_NAMES = [
    "AGENTS.md",
    "SOUL.md",
    "IDENTITY.md",
    "USER.md",
    "TOOLS.md",
    "HEARTBEAT.md",
    "BOOTSTRAP.md",
    "BOOT.md",
]

SESSION_DOCS = ["SOUL.md", "IDENTITY.md", "USER.md", "TOOLS.md", "AGENTS.md"]

_DEFAULT_TEMPLATES: dict[str, str] = {
    "BOOTSTRAP.md": """# BOOTSTRAP.md - 你好，世界\n""",
    "IDENTITY.md": """# IDENTITY.md - 我是谁？\n""",
    "USER.md": """# USER.md - 关于你的用户\n""",
    "SOUL.md": """# SOUL.md - 你是谁\n""",
    "TOOLS.md": """# TOOLS.md - 本地备注\n""",
    "HEARTBEAT.md": """# HEARTBEAT.md\n""",
    "BOOT.md": """# BOOT.md\n""",
    "AGENTS.md": """# AGENTS.md - 你的工作区\n""",
}


class WorkspaceState:
    def __init__(self, data: Optional[dict] = None):
        data = data or {}
        self.version: int = data.get("version", 1)
        self.bootstrap_seeded_at: Optional[str] = data.get("bootstrap_seeded_at")
        self.onboarding_completed_at: Optional[str] = data.get("onboarding_completed_at")
        self.last_boot_run_at: Optional[str] = data.get("last_boot_run_at")

    def to_dict(self) -> dict:
        return {
            "version": self.version,
            "bootstrap_seeded_at": self.bootstrap_seeded_at,
            "onboarding_completed_at": self.onboarding_completed_at,
            "last_boot_run_at": self.last_boot_run_at,
        }

    @property
    def is_onboarding_completed(self) -> bool:
        return self.onboarding_completed_at is not None


class WorkspaceManager:
    """运行时角色文档管理器，优先 role/，兼容根目录旧文件。"""

    def __init__(self, workspace: Path):
        self.workspace = workspace
        self.role_dir = workspace / "role"
        self._state_dir = workspace / ".countbot"
        self._state_file = self._state_dir / "workspace-state.json"
        self._state: Optional[WorkspaceState] = None
        self._doc_cache: dict[str, tuple[float, str]] = {}

    def _ensure_dirs(self) -> None:
        self.role_dir.mkdir(parents=True, exist_ok=True)
        self._state_dir.mkdir(parents=True, exist_ok=True)

    def _doc_path(self, name: str) -> Path:
        return self.role_dir / name

    def _legacy_doc_path(self, name: str) -> Path:
        return self.workspace / name

    def _migrate_legacy_docs(self) -> None:
        self._ensure_dirs()
        for name in WORKSPACE_DOC_NAMES:
            old = self._legacy_doc_path(name)
            new = self._doc_path(name)
            if old.exists() and not new.exists():
                try:
                    old.rename(new)
                    logger.info(f"Migrated legacy doc to role/: {name}")
                except Exception as e:
                    logger.warning(f"Failed migrating {name}: {e}")

    def read_state(self) -> WorkspaceState:
        if self._state is not None:
            return self._state
        if self._state_file.exists():
            try:
                self._state = WorkspaceState(
                    json.loads(self._state_file.read_text(encoding="utf-8"))
                )
            except Exception as e:
                logger.warning(f"Failed to read workspace state: {e}")
                self._state = WorkspaceState()
        else:
            self._state = WorkspaceState()
        return self._state

    def write_state(self, state: Optional[WorkspaceState] = None) -> None:
        if state is not None:
            self._state = state
        if self._state is None:
            return
        self._ensure_dirs()
        self._state_file.write_text(
            json.dumps(self._state.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def seed_templates(self, force: bool = False) -> list[str]:
        self._migrate_legacy_docs()
        state = self.read_state()
        if state.bootstrap_seeded_at and not force:
            return []

        created: list[str] = []
        for name, content in _DEFAULT_TEMPLATES.items():
            p = self._doc_path(name)
            if not p.exists():
                p.write_text(content, encoding="utf-8")
                created.append(name)

        state.bootstrap_seeded_at = datetime.now().isoformat()
        self.write_state(state)
        return created

    def read_doc(self, name: str) -> Optional[str]:
        p = self._doc_path(name)
        if not p.exists():
            p = self._legacy_doc_path(name)
        if not p.exists():
            return None
        key = str(p)
        mtime = p.stat().st_mtime
        cached = self._doc_cache.get(key)
        if cached and cached[0] == mtime:
            return cached[1]
        content = p.read_text(encoding="utf-8").strip()
        self._doc_cache[key] = (mtime, content)
        return content

    def write_doc(self, name: str, content: str) -> bool:
        self._ensure_dirs()
        p = self._doc_path(name)
        p.write_text(content, encoding="utf-8")
        self._doc_cache.pop(str(p), None)
        return True

    def doc_exists(self, name: str) -> bool:
        return self._doc_path(name).exists() or self._legacy_doc_path(name).exists()

    def delete_doc(self, name: str) -> bool:
        for p in (self._doc_path(name), self._legacy_doc_path(name)):
            if p.exists():
                p.unlink()
                self._doc_cache.pop(str(p), None)
                return True
        return False

    def is_onboarding_needed(self) -> bool:
        return (not self.read_state().is_onboarding_completed) and self.doc_exists("BOOTSTRAP.md")

    def complete_onboarding(self) -> None:
        state = self.read_state()
        state.onboarding_completed_at = datetime.now().isoformat()
        self.write_state(state)

    def mark_boot_run(self) -> None:
        state = self.read_state()
        state.last_boot_run_at = datetime.now().isoformat()
        self.write_state(state)

    def _extract_non_comment_lines(self, name: str) -> Optional[str]:
        content = self.read_doc(name)
        if not content:
            return None
        lines = [ln.strip() for ln in content.splitlines() if ln.strip() and not ln.strip().startswith("#")]
        return "\n".join(lines) if lines else None

    def get_boot_tasks(self) -> Optional[str]:
        return self._extract_non_comment_lines("BOOT.md")

    def get_heartbeat_tasks(self) -> Optional[str]:
        return self._extract_non_comment_lines("HEARTBEAT.md")

    def build_session_context(self) -> str:
        if self.is_onboarding_needed():
            bootstrap = self.read_doc("BOOTSTRAP.md")
            if bootstrap:
                return f"## 首次引导\n\n{bootstrap}"

        parts: list[str] = []
        for name in SESSION_DOCS:
            doc = self.read_doc(name)
            if doc:
                parts.append(doc)
        return "\n\n---\n\n".join(parts) if parts else ""
