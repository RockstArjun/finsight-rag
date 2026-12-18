# Data Model: Public Platform Handbook & Auto-Seeded Starter Roles

## Backend Models (`src/finsight/enterprise/bootstrap.py` & `schemas.py`)

### `StarterAccountSpec` (frozen dataclass)
- `role: Role` (`"admin" | "analyst" | "viewer"`)
- `email: str` (normalized lowercase at persistence)
- `password: str` (hashed via `hash_password()` PBKDF2-SHA256 before persistence; never logged)
- `description: str`

### `StarterOrgSpec` (frozen dataclass)
- `slug: str` (`"acme"`, `"northstar"`)
- `name: str` (`"Acme Capital"`, `"Northstar Research"`)
- `accounts: tuple[StarterAccountSpec, ...]`

### `BootstrapSummary` (frozen dataclass)
- `orgs_created: int`
- `orgs_existing: int`
- `users_created: int`
- `users_existing: int`

### `HealthResponse` Addition (`src/finsight/api/schemas.py`)
- `demo_accounts_seeded: bool = False` — `True` when `auto_seed_enabled()` is active and the configured PostgreSQL DSN has completed idempotent starter account seeding.

## Default Seeded Starter Matrix (Matches Handbook 1:1)

| Tenant Slug | Tenant Name | Email | Default Password | Role |
|---|---|---|---|---|
| `acme` | `Acme Capital` | `admin@acme.com` | `AdminPass123!` | `admin` |
| `acme` | `Acme Capital` | `analyst@acme.com` | `AnalystPass123!` | `analyst` |
| `acme` | `Acme Capital` | `viewer@acme.com` | `ViewerPass123!` | `viewer` |
| `northstar` | `Northstar Research` | `partner@northstar.com` | `NorthstarPass123!` | `analyst` |

## Frontend Domain Types (`web/src/features/handbook/handbookData.ts`)
- `StarterRoleCard`: `id`, `orgSlug`, `orgName`, `role`, `email`, `password`, `headline`, `canDo[]`, `cannotDo[]`
- `RbacPermissionRow`: `scope`, `category`, `description`, `viewer`, `analyst`, `admin`
- `HandbookDiagram`: `id`, `title`, `subtitle`, `code`, `walkthrough[]`
- `ProjectFolderNode`: `path`, `category`, `purpose`, `keyFiles[]`, `patternTaught`
- `HandbookChapter`: `id`, `number`, `title`, `subtitle`, `analogy`, `sections[]`, `diagramIds[]`, `takeaways[]`
