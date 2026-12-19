# SJ Trader In-App Trading Academy and Co-Learning System

Status: implementation specification; not yet a claim that the UI or an AI tutor is implemented.
Target: SJ Trader Windows desktop, Persian RTL first, BTCIRT Spot research scope.
Last updated: 2026-12-20.

## 1. Product decision

The trading curriculum, books/papers review, strategy playbooks, engineering skills, and code walkthroughs must become first-class content inside SJ Trader. The user should not need to leave the app to follow the learning path. The app must preserve learning progress and resume at the exact lesson, exercise, source passage, or code line last studied.

"Learn with me" has two distinct meanings and must not be conflated:

1. **Persistent learner state (implementable locally):** the app records completed lessons, quiz attempts, confidence, notes, bookmarks, mistakes, review dates, experiment results, and code-reading position in a local SQLite database.
2. **Adaptive AI tutor (requires a real model provider):** a model can explain, question, critique, and adapt lessons only after an explicitly configured provider, privacy disclosure, cost controls, and tests exist. Until then, the interface must label tutor assistance as unavailable and provide the built-in curriculum, deterministic quizzes, and searchable knowledge base. Never simulate an AI response.

## 2. Main navigation

Add a top-level **Academy / آکادمی** workspace to the desktop application:

- Learning path: 10 curriculum levels, 0–100 competency map, prerequisites, progress and next recommended lesson.
- Lesson reader: source-grounded lesson content, diagrams where licensed/created, glossary, worked examples, misconceptions, and a short knowledge check.
- Candlestick & Price Action Lab: candle anatomy, pattern geometry, confirmed swings, HH/HL/LH/LL, BOS/CHoCH, sweeps, zones, multi-timeframe context. Every chart annotation must disclose whether it is historical, causal, or still forming.
- Strategy School: one page per strategy family with hypothesis, entry/exit, invalidation, regime, costs, failure modes, parameter search budget, and falsification test.
- Research Lab: create and track experiments; connect each result to dataset hash, code version, parameters, fees, spread, slippage, latency, fills, OOS folds, benchmark and confidence interval.
- Book & Paper Library: annotated bibliography, source metadata, reading status, page/section notes, and claim-to-experiment links. Do not reproduce copyrighted chapters.
- Code Academy: browse the actual checked-in source tree, show file/function and line ranges, explain dependencies and data flow, attach a user note and last-read line. Explanations must be generated from the exact selected source revision; no invented code.
- Skills & Operations: searchable skill catalog, status (Draft/Reviewed/Validated/Stable), source provenance and behavioral test coverage. Draft skills must never be shown as validated expertise.
- My Progress: mastery by competency, due reviews, weak topics, completed experiments, and learning history.

## 3. Curriculum ingestion and provenance

The initial canonical curriculum is `docs/trading-mastery-curriculum-0-to-100.md`.
Supporting canonical material includes:
- `docs/trading-literature-review-2026-12-20.md`
- `docs/professional-strategy-playbook.md`
- `docs/skill-coverage.md`
- `skills/*/SKILL.md`
- relevant implementation modules and tests under `reference-implementation/`.

Each lesson must have a stable ID, title, competency level, prerequisites, objectives, content blocks, source references, source revision/hash, estimated effort, quiz definition, and acceptance criteria. Each factual claim should be tagged as one of:
- `source_fact`: directly supported by a cited source;
- `implementation_fact`: verified in a specific code revision/test;
- `research_result`: measured result with dataset and run provenance;
- `inference`: reasoned interpretation, clearly labelled;
- `open_question`: not established yet.

Do not silently convert an inference into a source fact. Do not fill missing source material from generic model knowledge without a visible "supplementary explanation" label. Every displayed result must retain its source/date/version.

## 4. Lesson format

A lesson is not complete merely because its text was opened. It has:
1. Learning objectives.
2. Prerequisite concepts.
3. Exact explanation and glossary.
4. A worked BTCIRT example when the source/data supports one; otherwise a clearly marked synthetic example.
5. A "what can go wrong" section.
6. A short quiz with answer rationale.
7. A practical task or experiment.
8. A mastery check and review date.
9. References and unresolved limitations.

Quizzes should test understanding, not memorization alone. Store attempts separately; do not overwrite prior mistakes. Repeated correct answers alone do not prove professional trading competence.

## 5. Co-learning and durable state

Persist locally, with schema migrations:
- learner profile settings (language, pace, accessibility; no unnecessary personal data);
- lesson state: not_started / in_progress / completed / needs_review;
- last opened lesson and exact content anchor;
- quiz attempts, submitted answers, score, rationale viewed;
- notes, bookmarks, questions and corrections;
- confidence self-rating, kept separate from measured quiz score;
- spaced-review due date and review history;
- code walkthrough: repository commit SHA, file path, symbol, line range, last-read line;
- experiment links and their immutable report identifiers.

Progress must survive restart, upgrade, backup and restore. Data export/import must be versioned and integrity-checked. A reset requires explicit confirmation. No credentials, API keys, account balances, or private trading data belong in learning notes by default.

## 6. Line-by-line code learning

The code academy must use the exact source file and commit SHA selected by the user. It should:
- display original source unchanged with stable line numbers;
- allow selection of a line/range/function;
- explain syntax, inputs, outputs, side effects, exceptions, dependencies and call sites;
- show relevant tests and the behavior they assert;
- distinguish verified behavior from inferred intent;
- allow stepping through a call graph without pretending to execute it;
- link each explanation to source lines and tests;
- preserve the user's reading position.

When a file changes, the app must detect a different commit/blob hash and mark previous explanations as potentially stale. Never apply old line numbers to a new file revision without re-anchoring.

## 7. Strategy lesson contract

Each strategy-family lesson must specify:
- falsifiable hypothesis and economic rationale;
- exact signal definitions using only information available at decision time;
- market regimes where it may/may not apply;
- entry, exit, invalidation and no-trade conditions;
- position sizing and risk boundary (strategy output does not bypass RiskGuard);
- data requirements and warm-up;
- parameter search budget and multiple-testing controls;
- chronological train/validation/OOS split and untouched holdout;
- execution model, fees, spread, slippage, latency, partial fills and rejected orders;
- benchmarks: Buy & Hold, Always Flat, and simple baselines;
- net return, drawdown, turnover, exposure, risk-adjusted metrics, confidence intervals and fold/regime breakdown;
- explicit rejection criteria and known limitations.

A strategy cannot be marked eligible based on an in-sample chart, one favorable fold, gross return, or user-supplied booleans. Research/Backtest/Paper/Live permissions remain separate. Academy content never grants order authority.

## 8. Adaptive tutor integration gates

A future tutor may be connected only when:
- provider and model are named and versioned;
- user explicitly configures and enables it;
- data sent to provider is previewable and minimized;
- no API keys, passwords, private account snapshots or unnecessary personal notes are sent;
- requests have timeout, retry, rate and cost limits;
- answer includes cited lesson/source/code anchors;
- uncertain answers say so and can abstain;
- prompt-injection content in imported skills, code comments, web pages or notes is treated as untrusted data;
- deterministic tests cover citation correctness, refusal to invent code/results, privacy filtering and offline failure.

Without these gates, the app remains fully usable as a local learning tracker and source-grounded reference, but must not claim to have an autonomous tutor.

## 9. Offline-first and security

- Lessons, progress, notes, and quizzes work offline.
- SQLite writes use transactions and schema migrations.
- Source content bundled with the signed release includes a manifest and SHA-256 hashes.
- Imported content is untrusted; render as text/Markdown with sanitization. Never execute lesson or skill text.
- Backup/restore includes learner data and validates hashes.
- Do not sync progress to cloud without explicit opt-in and a documented encryption/authentication design.

## 10. Acceptance tests

The feature is not complete until tests prove:
1. Academy opens without network access.
2. All ten curriculum levels and all registered lessons load with valid IDs and source references.
3. Search works for Persian and English aliases.
4. Lesson progress, notes, bookmarks and quiz history survive restart.
5. A lesson can be resumed at the exact content anchor.
6. Schema migration preserves existing learner data.
7. Backup/restore preserves progress and rejects tampered data.
8. A code walkthrough shows the exact commit, blob and line range.
9. A source change marks old walkthrough annotations stale.
10. Quiz scoring and rationale are deterministic and tested.
11. Strategy experiment reports link to immutable dataset/code/parameter provenance.
12. Academy cannot enable Live mode, bypass RiskGuard, or place/cancel orders.
13. Missing AI provider is displayed honestly; no fake tutor response is generated.
14. Accessibility, RTL/LTR, keyboard navigation and Windows packaging smoke tests pass.

## 11. Delivery sequence

1. **Foundation:** lesson schema, source manifest, SQLite learner repository, migrations, tests.
2. **Academy MVP:** navigation, curriculum reader, search, progress, notes, bookmarks, quizzes.
3. **Strategy School:** strategy lessons and experiment linkage.
4. **Code Academy:** revision-pinned source viewer and line-level annotations.
5. **Adaptive reviews:** spaced repetition, mastery dashboard, weak-topic recommendations.
6. **Optional AI tutor:** provider integration only after privacy and quality gates.
7. **Release:** offline, upgrade, backup/restore, Windows installer and regression validation.

## 12. Current implementation status

At the time this specification was written, the repository contains the curriculum, literature review, strategy playbook, skill catalog and a read-only skill viewer in the desktop shell. The full Academy navigation, durable learner-progress database, quizzes, revision-pinned code academy and AI tutor are **not yet verified as implemented**. This document is the acceptance contract, not evidence that these features already exist.
