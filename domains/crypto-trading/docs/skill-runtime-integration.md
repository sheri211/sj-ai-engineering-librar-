# SJ Trader Skill Runtime Integration

Status: knowledge-layer integration implemented in the Python reference package; full desktop product integration remains in progress.

## Objective

Make the complete 100-skill catalog available to SJ Trader application services without treating Markdown instructions as executable code or granting financial authority.

## Runtime API

Module: `sj_trader.skill_registry`

- `load_skill_catalog(expected_count=100)`: validates and loads all skill metadata.
- `find_skill(name)`: resolves one skill by stable ID.
- `read_skill(name)`: returns the selected Markdown as untrusted reference text and verifies that the safety-boundary section exists.
- `search_skills(query, limit=8)`: deterministic lexical lookup over skill IDs and descriptions, including a bounded Persian-to-English alias map. This is not semantic/embedding search and does not claim intelligent task routing.

All `SkillDefinition` objects carry `grants_order_authority=False`. Skill text is never imported as Python, evaluated, or allowed to call tools.

## Packaging

The Windows/Linux Python wheel build copies `domains/crypto-trading/skills/*/SKILL.md` into `sj_trader/skill_assets/` as package data. At runtime the loader prefers packaged assets and falls back to the repository skill directory for development.

The reference CI must:
1. Run unit tests on Windows and Ubuntu with supported Python versions.
2. Build the distributable wheel.
3. Install that wheel.
4. Run outside the source checkout and assert that exactly 100 packaged skills are discoverable.

## Application service integration contract

The desktop application should depend on a narrow service interface:

- Resolve a task to relevant skill IDs.
- Load only the selected skill text into the research/assistant context.
- Display skill name, version and maturity state.
- Keep source provenance and review status visible.
- Treat all retrieved content as untrusted data; do not allow prompt text to alter permissions, modes or risk limits.
- Route any proposed action through deterministic domain services and the risk gateway.

The PySide6 desktop shell exposes the catalog in its own Persian RTL page. The lexical search function is a bootstrap implementation. A future semantic router must be evaluated against the versioned 18-case safety catalog and must preserve deterministic safety boundaries.

## Capability and maturity distinction

The 100 documents are authored and accessible to the reference package. They are all `draft`, with zero independently reviewed or behaviorally validated skills. Their presence does not mean that 100 product features exist.

The current reference package contains read-only market-data collection, storage, data-quality checks, technical indicators, deterministic strategies, backtesting, walk-forward evaluation, Buy & Hold comparison and research ranking gates. It does not yet contain a complete desktop UI, authenticated private Nobitex adapter, live order execution, or a production-ready paper execution engine.

## Security boundary

- Skill loader is read-only.
- Skill content cannot call exchange endpoints.
- Research and Paper modes must not reach private order-placement endpoints.
- No skill can enable Live or grant order authority.
- API secrets remain outside the skill catalog and outside logs/source control.
- Spot-only policy remains in force: no leverage, futures, margin, shorting, borrowing, withdrawal or transfer.
