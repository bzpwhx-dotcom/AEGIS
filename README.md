# AEGIS v1.1

**Adaptive Engineering, Governance & Intelligence System** is an agent skill for coordinating AI work across multiple steps, tools, and chats. It helps you answer three questions about a result. Who made the decision? Which tools were available? What evidence shows that the work is complete?

**Author** · Alessandro Piana · [Alessandro.Piana@DXC.com](mailto:Alessandro.Piana@DXC.com) · [LinkedIn](https://www.linkedin.com/in/alessandro-piana-1a22496a/)

[Read the white paper (Word)](AEGIS-v1.1-White-Paper.docx) · [Download the v1.1 package](https://github.com/bzpwhx-dotcom/AEGIS/releases/download/v1.1/AEGIS-v1.1.zip) · [Open the skill instructions](SKILL.md)

## How it works

The user sets the goal and grants permissions. A coordinating agent divides the work, checks which tools are available, and decides whether the evidence is sufficient to accept a result.

For example, one chat can propose a software fix and another can review it. Before accepting the fix, the coordinator records which tests actually ran, what they showed, and what still needs checking. The [two-chat example](examples/README.md) shows how the chats share a goal and hand off their findings.

## Installation

Extract the release ZIP and register the `AEGIS/` folder using your runtime’s skill installation mechanism. The entry point is `SKILL.md`.

AEGIS consults the 16 reference skills in `library/skills/` on demand. Each retains its original instructions under the name `SKILL.upstream.md`. To install one independently, copy its folder and rename that file to `SKILL.md`.

The [catalog](library/catalog.json) lists 24 additional user-invoked skills under `human_only_not_bundled`. Install any you need directly from upstream. AEGIS leaves plugin, hook, and dependency installation to the user.

## Repository guide

| Path | Contents |
| --- | --- |
| [core/](core/) | Operating protocol, capability routing, evidence-driven improvement (RSI), and coordination across chats |
| [references/](references/) | Runtime capabilities with status and dates |
| [playbooks/](playbooks/) | Engineering, research, business, and bid-security playbooks |
| [templates/](templates/) | Mission, evidence, experiment, and handoff templates |
| [examples/](examples/) and [evals/](evals/) | A worked example and behavioral test cases |
| [toolbox/](toolbox/) | Routing, assurance, and coordination scripts with 35 tests |
| [library/](library/) | Catalog and 16 reference skills by Matt Pocock |
| [NOTICE.md](NOTICE.md) and [VALIDATION.md](VALIDATION.md) | Attribution, licensing details, design decisions, and validation records |

## Version history

**1.1 · December 13, 2026.** The core directory consolidates the protocol. This release adds configurable routing and delegation, multi-chat coordination, a runtime capability matrix, expanded playbooks, behavioral test cases, and the first white paper. The reference library contains 16 model-invoked skills, with provenance and stability information in the catalog.

**1.0.** The first package combined Adaptive Routing 2.1 (HCAA Edition), RSI, and the full Matt Pocock skills library.

## Scope and limits

AEGIS provides coordination instructions. The host runtime controls execution and enforces security boundaries. Verify access to models, accounts, and multi-agent execution in your own environment before relying on entries in the runtime matrix. The licensing status of the AEGIS components is documented in [NOTICE.md](NOTICE.md).
