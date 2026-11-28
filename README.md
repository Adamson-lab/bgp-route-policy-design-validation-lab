# BGP Route Policy Design and Validation Lab

Request-as-code BGP policy validation, Rego policy rules, Terraform module skeletons, SHA-256 audit chaining, and deterministic `.tfvars.json` compilation across `edge-ingress`, `transit-core`, and `customer-peering` roles.

Built and tested on Python 3.11+ (3.12 in container).

## 1. Executive summary

BGP route policy changes across edge, transit, and customer peers can cause traffic shifts, route leaks, or unintended rejections when checked manually. This repository defines BGP peering policies in `route-policies/*.yaml`, validates required fields and bounds (`peer_asn` in `1..4294967294`, `local_pref` in `10..500`, `med` in `0..4294967295`, supported peer roles and policy actions) via `bgpctl`, and compiles deterministic `.tfvars.json` files into `generated/<peer_role>/`.

It separates policy validation and `.tfvars.json` compilation from live router or cloud API changes so teams can review policy edits in Git and run local validation without live network devices or cloud credentials.

## 2. Business context

| Item | Statement |
| --- | --- |
| Problem | Unvalidated BGP policy edits, out-of-range attributes, and inconsistent peering configurations across roles |
| Stakeholders | Network routing engineers, backbone/peering teams, security and change reviewers |
| Drivers | Predictable BGP attribute bounds, clear role separation, auditable policy compilation |
| Constraints | Local validation and unit tests run without live routers or cloud credentials; `terraform`/`tofu` and `opa` are optional |
| Validation scope | Manifest validation, negative checks, `.tfvars.json` compilation, doctor checks, and unit tests run directly in this repo |

## 3. Architecture at a glance

### BGP Policy Lab Topology

```mermaid
flowchart TB
    subgraph Peers["External and Transit Peers"]
        EdgePeer["Edge Ingress Peer"]
        TransitPeer["Transit Core Peer"]
        CustPeer["Customer Peering"]
    end

    subgraph PolicyLab["Policy Validation and Compiler"]
        Manifests["route-policies/*.yaml"]
        CLI["bgpctl.cli"]
        Chain["BgpAuditChain"]
        Manifests --> CLI
        CLI --> Chain
    end

    subgraph OutputsAndIaC["Compiled Outputs and Modules"]
        Gen["generated/*/*.tfvars.json"]
        Mods["infra/modules/* & infra/stacks/bgp-policy-lab"]
        Rego["policies/bgp_route_policy.rego"]
        CLI --> Gen
        Gen --> Mods
    end

    EdgePeer --> Manifests
    TransitPeer --> Manifests
    CustPeer --> Manifests
    Rego -.->|"Policy rule reference"| CLI
```

### Validation and Compilation Sequence

```mermaid
sequenceDiagram
    autonumber
    participant Eng as Engineer or CI
    participant CLI as bgpctl.cli
    participant Chain as BgpAuditChain
    participant Gen as generated/

    Eng->>CLI: validate route-policies/*.yaml
    alt Invalid ASN, LOCAL_PREF, MED, role, or action
        CLI-->>Eng: exit 1 with field errors
    else Valid BGP policy manifest
        CLI->>Gen: write sorted tfvars.json
        CLI->>Chain: append(compiled_bgp_policy)
        Chain-->>CLI: verified record_hash
        CLI-->>Eng: exit 0 with compilation summary
    end
```

### Policy Lifecycle

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Validated: validate_policy() passes
    Proposed --> Rejected: schema or bound check fails
    Validated --> Compiled: compile_policies() writes tfvars.json
    Compiled --> Verified: BgpAuditChain.verify() ok
    Rejected --> [*]
    Verified --> [*]
```

### Policy Processing Pipeline

```mermaid
flowchart LR
    Yaml["route-policies/*.yaml"] --> Parser["parse_policy_yaml"]
    Parser --> Validator["validate_policy"]
    Validator --> Compiler["compile_policies"]
    Compiler --> Tfvars["generated/*/*.tfvars.json"]
    Compiler --> Ledger["BgpAuditChain"]
```

### Control and IaC Boundaries

```mermaid
flowchart TB
    subgraph ControlPlane["Configuration and Governance"]
        Cfg["config/bgp_policy_defaults.json"]
        Schema["schema/bgp_route_policy.schema.json"]
        Doc["scripts/doctor.py"]
        Rego["policies/bgp_route_policy.rego"]
    end

    subgraph IaCPlane["Terraform Modules and Stack"]
        PeerMod["infra/modules/bgp-peer-group"]
        FilterMod["infra/modules/route-filter-policy"]
        Stack["infra/stacks/bgp-policy-lab"]
        PeerMod --> Stack
        FilterMod --> Stack
    end

    Doc --> Cfg
    Doc --> Schema
    Rego -.->|"Policy rule reference"| PeerMod
```

All 22 Mermaid diagram sources (5 core diagrams plus 17 additional diagrams) are stored under `diagrams/` (`diagrams/core/`, `diagrams/routing-policies/`, and `diagrams/failover-and-security/`).

## 4. Key design decisions

| Decision | Choice | Rejected alternative |
| --- | --- | --- |
| Policy source format | YAML manifests under `route-policies/*.yaml` | Ad-hoc router CLI snippets or unreviewed edits |
| Attribute bounds | Enforce `local_pref` in `10..500`, `med` in `0..4294967295`, and valid `peer_asn` | Unchecked attribute values |
| Compiled artifacts | Write deterministic `.tfvars.json` files per `peer_role` under `generated/` | Runtime-only generation without committed output files |
| Audit trail | SHA-256 hash chain in `ledger/bgp_chain.py` | Plain unlinked log lines |

## 5. Scope

- In scope: YAML policy parsing, schema/ASN/role/action/`local_pref`/`med` validation, negative tests, deterministic `.tfvars.json` compilation, SHA-256 audit chain verification, Rego policy file, Terraform module/stack skeletons, 22 Mermaid diagram files under `diagrams/`, and 48 Markdown files under `docs/`.
- Out of scope: live BGP session configuration on routers, live route-server peering, RPKI validator daemon deployment, or automated production Terraform apply.
- Assumptions: `route-policies/*.yaml` manifests use flat `key: value` lines and valid integer attribute values.

## 6. Technology stack and why

| Component | Choice | Why |
| --- | --- | --- |
| Validator and compiler | Python 3.11+ (`bgpctl`) | Uses Python standard library (`json`, `hashlib`, `unittest`) with zero required third-party packages |
| Policy rules | Open Policy Agent Rego (`policies/bgp_route_policy.rego`) | Expresses BGP policy bounds and allowed roles/actions clearly alongside code |
| IaC modules | Terraform HCL (`infra/modules/*`, `infra/stacks/bgp-policy-lab`) | Organizes peer group and route filter policy module skeletons |
| Diagrams and docs | 22 Mermaid `.mmd` files and 48 Markdown files under `docs/` | Covers core flows, routing attributes, filtering, security, operations, and testing in detail |

## 7. Quick start (no routers or cloud credentials needed)

```bash
git clone https://github.com/Adamson-lab/bgp-route-policy-design-validation-lab && cd bgp-route-policy-design-validation-lab
PYTHONPATH=src python3 -m bgpctl.cli validate
PYTHONPATH=src python3 -m bgpctl.cli compile
python3 scripts/doctor.py
python3 -m unittest discover -s tests -p "test_*.py" -v
```

Optional tooling: `terraform`/`tofu` and `opa` are not required to run the commands above.

## 8. Repository map

| Path | Content |
| --- | --- |
| `route-policies/` | BGP peering policy manifests (`*.yaml`) |
| `schema/`, `config/` | Policy JSON Schema and defaults (`bgp_policy_defaults.json`) |
| `src/bgpctl/` | YAML parser, policy validator, and `.tfvars.json` compiler |
| `ledger/` | SHA-256 hash-chained audit log (`BgpAuditChain`) |
| `generated/` | Compiled `.tfvars.json` files grouped by `peer_role` |
| `infra/modules/`, `infra/stacks/` | Terraform modules (`bgp-peer-group`, `route-filter-policy`) and stack |
| `policies/` | Rego policy rules (`policies/bgp_route_policy.rego`) |
| `scripts/` | Doctor check (`scripts/doctor.py`) and evidence collector (`scripts/collect_evidence.py`) |
| `diagrams/`, `docs/` | 22 Mermaid `.mmd` diagrams across 3 subdirs and 48 docs across 8 subdirs |
| `tests/`, `benchmarks/` | Unit, negative validation, compilation, tamper-detection, and benchmark tests |

## 9. Non-functional targets

| Quality | Target | Evidence |
| --- | --- | --- |
| Attribute and schema safety | Reject invalid ASNs, `local_pref`, `med`, roles, actions, or extra keys | `test_validate_and_reject_invalid_policies` |
| Determinism | Repeated compiles produce consistent `.tfvars.json` files | `test_compile_and_bgp_chain` |
| Tamper detection | Mutating a chained record fails `verify()` | `test_yaml_parser_and_chain_tamper_detection` |
| Zero router dependency at test time | Full test suite runs locally without live devices or cloud credentials | `python3 -m unittest discover -s tests -p "test_*.py" -v` |

## 10. Cost, security, operations, testing

- Architecture docs: `docs/01-architecture/`
- Architecture decision records: `docs/02-adr/`
- Operations runbooks: `docs/03-operations/`
- Security and threat model docs: `docs/04-security/`
- BGP attributes and communities docs: `docs/05-bgp-attributes-and-communities/`
- Route filtering and RPKI docs: `docs/06-route-filtering-and-rpki/`
- Multicloud and transit BGP docs: `docs/07-multicloud-and-transit-bgp/`
- Testing and release docs: `docs/08-testing-and-release/`

## 11. Validation status (read this)

| Check | Status | Notes |
| --- | --- | --- |
| Policy validation and negative cases | Tested | Verified via `PYTHONPATH=src python3 -m bgpctl.cli validate` and `tests/test_bgpctl.py` |
| Deterministic `.tfvars.json` compilation | Tested | Verified via `PYTHONPATH=src python3 -m bgpctl.cli compile` |
| Hash chain tamper detection | Tested | Verified via `tests/test_bgpctl.py` |
| Live `terraform validate` / `tofu validate` with providers | Not run here | Requires `terraform` or `tofu` binary and provider plugins |
| Live `opa eval` against `policies/bgp_route_policy.rego` | Not run here | Requires `opa` binary in PATH |
| Live BGP session or router changes | Not done | Out of scope for local validation harness |

## 12. Trade-offs and known limitations

- `parse_policy_yaml` parses flat `key: value` lines and does not parse nested YAML lists or multi-line blocks.
- `BgpAuditChain` validates entries in memory during compilation and does not persist chain state to an external store.
- `infra/modules/*` and `infra/stacks/bgp-policy-lab` provide Terraform module structure without calling live network or cloud APIs.
- `policies/bgp_route_policy.rego` defines Rego rules alongside the Python validator rather than invoking an external OPA binary in unit tests.

## 13. Roadmap

- Add optional `terraform` / `tofu` and `opa` checks when those binaries are installed.
- Add duplicate `policy_id` detection across `route-policies/*.yaml` manifests.

## 14. Contributing and contact

- See `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, and `SECURITY.md`.
- Contact: `favouradamson803@gmail.com`.

## 15. License

MIT.
