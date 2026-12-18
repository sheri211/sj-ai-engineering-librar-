"""Read-only loader for SJ Trader's authored skill knowledge catalog.

Skill documents are guidance metadata only. Loading a skill never grants tool,
network, credential, order or live-trading authority.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re

_VALID_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_VALID_STATUSES = {"draft", "reviewed", "validated", "stable", "deprecated"}


class SkillCatalogError(ValueError):
    """Raised when the skill catalog is malformed or ambiguous."""


@dataclass(frozen=True)
class SkillDefinition:
    name: str
    description: str
    version: str
    status: str
    path: Path
    grants_order_authority: bool = False


def _parse_frontmatter(text: str, path: Path) -> dict[str, str]:
    if not text.startswith("---\n"):
        raise SkillCatalogError(f"{path}: missing YAML frontmatter")
    parts = text.split("---", 2)
    if len(parts) != 3:
        raise SkillCatalogError(f"{path}: malformed YAML frontmatter")
    metadata: dict[str, str] = {}
    for raw_line in parts[1].splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise SkillCatalogError(f"{path}: malformed metadata line")
        key, value = line.split(":", 1)
        metadata[key.strip()] = value.strip().strip("\"'")
    return metadata


def load_skill_catalog(
    skill_root: str | Path | None = None,
    *,
    expected_count: int | None = None,
) -> tuple[SkillDefinition, ...]:
    """Load and validate skill metadata without executing skill instructions."""
    packaged_root = Path(__file__).resolve().parent / "skill_assets"
    repository_root = Path(__file__).resolve().parents[2] / "skills"
    root = (
        Path(skill_root)
        if skill_root is not None
        else packaged_root if packaged_root.is_dir() else repository_root
    )
    if not root.is_dir():
        raise SkillCatalogError(f"Skill directory does not exist: {root}")

    definitions: list[SkillDefinition] = []
    seen: set[str] = set()
    for path in sorted(root.glob("*/SKILL.md")):
        metadata = _parse_frontmatter(path.read_text(encoding="utf-8"), path)
        for key in ("name", "description", "version", "status"):
            if not metadata.get(key):
                raise SkillCatalogError(f"{path}: missing {key}")
        name = metadata["name"]
        if not _VALID_NAME.fullmatch(name) or name != path.parent.name:
            raise SkillCatalogError(f"{path}: invalid name or directory mismatch")
        if name in seen:
            raise SkillCatalogError(f"{path}: duplicate skill name {name}")
        seen.add(name)
        version_parts = metadata["version"].split(".")
        if len(version_parts) != 3 or not all(part.isdigit() for part in version_parts):
            raise SkillCatalogError(f"{path}: version must be MAJOR.MINOR.PATCH")
        status = metadata["status"]
        if status not in _VALID_STATUSES:
            raise SkillCatalogError(f"{path}: invalid status {status}")
        definitions.append(
            SkillDefinition(
                name=name,
                description=metadata["description"],
                version=metadata["version"],
                status=status,
                path=path,
            )
        )

    if not definitions:
        raise SkillCatalogError(f"No SKILL.md files found in: {root}")

    if expected_count is not None and len(definitions) != expected_count:
        raise SkillCatalogError(
            f"Expected {expected_count} skills, found {len(definitions)}"
        )
    return tuple(definitions)


def find_skill(name: str, catalog: tuple[SkillDefinition, ...] | None = None) -> SkillDefinition:
    """Return one catalog entry by ID; this does not execute its instructions."""
    entries = catalog if catalog is not None else load_skill_catalog()
    for skill in entries:
        if skill.name == name:
            return skill
    raise KeyError(name)


def read_skill(name: str, catalog: tuple[SkillDefinition, ...] | None = None) -> str:
    """Read one skill as untrusted reference text; never execute its contents."""
    skill = find_skill(name, catalog)
    text = skill.path.read_text(encoding="utf-8")
    if "## Safety boundary" not in text:
        raise SkillCatalogError(f"{skill.path}: missing safety boundary")
    return text


def search_skills(
    query: str,
    *,
    limit: int = 8,
    catalog: tuple[SkillDefinition, ...] | None = None,
) -> tuple[SkillDefinition, ...]:
    """Deterministic lexical lookup over skill IDs/descriptions, not semantic AI search."""
    if not query.strip():
        raise ValueError("query must not be empty")
    if limit < 1:
        raise ValueError("limit must be positive")
    entries = catalog if catalog is not None else load_skill_catalog()
    normalized_query = query.casefold().replace("\\u200c", " ")
    terms = {part.casefold() for part in re.findall(r"[a-z0-9]+", normalized_query)}
    persian_aliases = {
        "بازار": "market microstructure order book",
        "سفارش": "order execution",
        "سفارش گذاری": "nobitex order placement",
        "لغو": "cancel order",
        "معامله": "trading execution",
        "ریسک": "risk exposure portfolio",
        "سرمایه": "portfolio exposure position",
        "داده": "market data ingestion",
        "کندل": "ohlcv candle",
        "تاریخچه": "historical dataset",
        "استراتژی": "strategy research",
        "بک تست": "backtesting",
        "بک‌تست": "backtesting",
        "هوش مصنوعی": "ai agent model",
        "یادگیری ماشین": "ml model",
        "خبر": "news sentiment",
        "امنیت": "security credential",
        "کلید": "credentials api",
        "نوبیتکس": "nobitex",
        "اتصال": "adapter api",
        "وب سوکت": "websocket streaming",
        "موجودی": "account balances portfolio",
        "کارمزد": "fee execution cost",
        "نقدشوندگی": "liquidity",
        "حد ضرر": "drawdown daily loss risk",
        "بازده": "performance attribution",
        "بازیابی": "recovery backup",
        "رابط کاربری": "desktop app persian rtl",
        "فارسی": "persian rtl",
        "گزارش": "audit reporting",
        "پشتیبان": "backup recovery",
        "زمان": "clock synchronization timestamp",
        "اعتبارسنجی": "validation conformance",
        "آزمون": "testing integration",
        "نصب": "windows packaging signing",
        "توقف اضطراری": "kill switch",
    }
    for phrase, english_terms in persian_aliases.items():
        if phrase in normalized_query:
            terms.update(english_terms.split())
    ranked: list[tuple[int, str, SkillDefinition]] = []
    for skill in entries:
        haystack = f"{skill.name} {skill.description}".casefold()
        tokens = set(re.findall(r"[a-z0-9]+", haystack))
        score = len(terms & tokens)
        if score:
            ranked.append((score, skill.name, skill))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return tuple(item[2] for item in ranked[:limit])
