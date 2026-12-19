# SJ Trader News Story Lineage

## Scope

The news research pipeline keeps a bounded local history of RSS/Atom observations and builds deterministic story groups over a rolling 72-hour window. The output is evidence for review only. It never authorizes or submits an order.

## What is retained

Each feed observation is recorded in a dedicated SQLite table with:
- canonical article URL;
- title and feed-provided summary;
- publication and fetch timestamps;
- configured publisher/source identifier;
- a stable observation fingerprint.

Observations are retained even when a headline is deduplicated from the current analysis batch. This allows syndicated copies and in-place article revisions to remain visible to lineage analysis without treating every copy as a new independent news signal.

## Grouping and flags

The grouping algorithm links observations when they share a canonical URL or have at least 50% token Jaccard overlap after a conservative stop-word filter, within the configured time window. It records source identifiers and URLs, and flags explicit correction, retraction, update, and denial markers.

A polarity-conflict flag is raised only when simple, explicit positive and negative vocabulary both occur across observations in the same group. This is a lexical warning, not a claim that the reports are factually contradictory.

## Important limitations

- No semantic understanding or external fact-checking is performed.
- Similar headlines can be grouped incorrectly; unrelated headlines can be missed.
- Syndication, shared ownership, wire-service reuse, and editorial independence are not established by distinct source IDs.
- The polarity check is not claim extraction and can be fooled by quotations, negation, or context.
- Publisher credibility weights are configuration values, not independently audited truth scores.
- The observation store is local research provenance, not an immutable or tamper-proof evidence ledger.
- A flagged correction, retraction, denial, or polarity conflict must be manually reviewed and must not be interpreted as a trading instruction.

The News Agent remains research-only. Story lineage is not a validated alpha signal and is not connected to live execution.


## Publisher provenance registry and Meta-Agent gate

The source registry matches configured source IDs to exact canonical HTTPS hosts. It rejects HTTP, credential-bearing URLs, and nonstandard ports. A source receives no independent vote unless ownership, editorial independence, and any declared wire-service relationship are explicitly verified in the registry. Multiple sites from one verified wire group count as one vote. The default registry deliberately has no such verification claims, so configured feeds currently contribute zero verified independent votes.

Standalone correction, retraction, update, and denial notices are retained as one-observation lineages so that a lone correction cannot bypass the review gate. The pipeline attaches a source assessment to each detected story lineage. The governed Paper adapter fails closed when there is no lineage-level assessment with at least two verified independent groups. A correction, retraction, denial, or lexical polarity conflict also forces zero reliability. Raw NewsReport objects that bypass persistent lineage/provenance are explicitly marked unverified_sources and cannot count toward the Meta-Agent quorum.

Verification fields are policy inputs, not automatically discovered facts. They must be populated only after documented ownership/editorial-independence research; tests that construct verified profiles are synthetic policy tests and do not verify real publishers. Until that research is completed, the news channel abstains rather than inventing trust.

The Meta-Agent adapter also binds each accepted sentiment item to the exact canonical URLs in its independently corroborated lineage. An unrelated corroborated story cannot validate the rest of the feed batch; only accepted items whose URLs belong to eligible lineages are used to recompute the sentiment aggregate. If fewer than two such items remain, the news channel abstains with zero reliability.
