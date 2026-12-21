# Authorization and Transaction Audit

## Scope

This audit covers database write sites and transaction handling
in backend application services.

No application behavior or database privileges were changed.

## A. Write-Path Matrix

Write-site scan result: 6 write sites.
Audit matrix rows: 6.
Counts match.

|File:Line|Function|Statement|Table|Required privilege|oyoon\_app grant|Status|
|-|-|-|-|-|-|-|
|app/services/permission\_service.py:31|seed\_permissions|insert(Permission)|identity.permissions|INSERT|Not granted|MISSING|
|app/services/teacher\_application\_service.py:195|\_record\_history|db.add(history)|identity.teacher\_application\_history|INSERT|Granted|OK|
|app/services/teacher\_application\_service.py:305|create\_teacher\_application|db.add(application)|identity.teacher\_applications|INSERT|Granted|OK|
|app/services/teacher\_application\_service.py:545|approve\_teacher\_application|db.add(profile)|identity.teacher\_profiles|INSERT|Granted|OK|
|app/services/teacher\_application\_service.py:566|approve\_teacher\_application|db.add(teacher\_assignment)|identity.user\_roles|INSERT|Granted|OK|
|app/services/user\_service.py:36|get\_or\_create\_user|db.add(user)|identity.users|INSERT|Granted|OK|

Privilege status is based on live PostgreSQL privilege checks
against the test database.

No write sites were found in the scanned root scripts.

## B. Transaction Inventory
 #### Public Service Function Inventory

The following inventory covers all public service functions found in the application.

| Service function | Transaction behavior | Session ownership |
|---|---|---|
| `seed_permissions` | Performs permission seeding writes; no explicit commit or rollback found | Caller-supplied session |
| `user_has_permission` | Read-only query | Caller-supplied session |
| `get_or_create_user` | Commits newly created users; rolls back on IntegrityError | Caller-supplied session; function manages its own transaction |
| `create_teacher_application` | Uses `_atomic`; flushes during creation | Caller-supplied session |
| `submit_teacher_application` | Uses `_atomic` | Caller-supplied session |
| `withdraw_teacher_application` | Uses `_atomic` | Caller-supplied session |
| `start_teacher_application_review` | Uses `_atomic` | Caller-supplied session |
| `approve_teacher_application` | Uses `_atomic` | Caller-supplied session |
| `reject_teacher_application` | Uses `_atomic` | Caller-supplied session |
| `get_my_teacher_applications` | Read-only | Caller-supplied session |
| `get_my_teacher_application` | Read-only | Caller-supplied session |
| `get_my_teacher_application_history` | Read-only | Caller-supplied session |
| `list_teacher_applications` | Read-only | Caller-supplied session |
| `get_teacher_application_details` | Read-only | Caller-supplied session |
| `get_teacher_application_history` | Read-only | Caller-supplied session |

The six teacher application write operations delegate transaction management to `_atomic`.

The read operations do not explicitly commit or roll back transactions.

All listed service functions receive their database session from their caller rather than creating an independent application session.


### Transaction Management Locations



#### teacher_application_service.py



| File:Line | Event | Description |

|---|---|---|

| 43 | `_atomic` definition | Shared transaction context manager |

| 50 | commit | Commits successful operation |

| 53 | rollback | Rolls back IntegrityError |

| 61 | rollback | Rolls back other exceptions |

| 252 | `_atomic` call | create_teacher_application |

| 307 | flush | Flushes pending application changes |

| 334 | `_atomic` call | submit_teacher_application |

| 381 | `_atomic` call | withdraw_teacher_application |

| 427 | `_atomic` call | start_teacher_application_review |

| 484 | `_atomic` call | approve_teacher_application |

| 605 | `_atomic` call | reject_teacher_application |



The six public write service functions use `_atomic`.

The context manager commits on success and rolls back on exceptions.



The AsyncSession is passed into each service function by its caller.

When invoked through a request dependency, the service receives the

same session object supplied by that request's dependency chain.



#### user_service.py



| File:Line | Event | Description |

|---|---|---|

| 39 | commit | Commits a newly created user |

| 43 | rollback | Handles an IntegrityError during creation |



`get_or_create_user` commits when it creates a new user.

For an existing user, it returns without committing.




#### API Endpoint Inventory

#### Database Session Dependency in Security

The security dependencies obtain their `AsyncSession` through `Depends(get_db)`:

- `get_active_user` (`app/core/security.py:58-60`)
- `role_checker` (`app/core/security.py:90-92`)
- `permission_checker` (`app/core/security.py:120-122`)

`role_checker` executes its role-check query using the injected session (`app/core/security.py:106`).

FastAPI dependency injection provides the request-scoped database session through `get_db`. Dependencies that request the same `get_db` dependency within a request share the cached dependency result by default.

No explicit commit, rollback, `begin()`, or `begin_nested()` calls were found in the inspected security dependency locations.

The current `app/main.py` registers four endpoints.



| Endpoint | Handler | Database interaction | Transaction behavior |

|---|---|---|---|

| GET /health | health_check | None | No database transaction |

| GET /health/database | database_health_check | Direct engine connection; SELECT 1 | Connection context managed locally; no write or explicit commit |

| GET /auth/me | get_my_account | Delegates authentication to get_active_user | No write in endpoint; dependency session behavior applies |

| GET /owner/access-check | owner_access_check | Delegates authorization to require_role("owner") | No write in endpoint; dependency session behavior applies |



No teacher application service function is directly registered

as an endpoint in the current `app/main.py`.



The API session dependency is defined in `app/db/session.py`.

`get_db` creates one AsyncSession per dependency invocation and

closes it when the dependency context exits.



Service functions that receive this session share the same

AsyncSession object with the request dependency.



### Per-Service Transaction Sequences



| Public service function | Ordered transaction events | Session behavior |

|---|---|---|

| get_or_create_user | SELECT; INSERT when missing; COMMIT; refresh. On IntegrityError: ROLLBACK then re-query | Receives caller-provided AsyncSession |

| create_teacher_application | `_atomic` enter; writes; flush where applicable; COMMIT. On exception: ROLLBACK | Receives caller-provided AsyncSession |

| submit_teacher_application | `_atomic` enter; operation; COMMIT. On exception: ROLLBACK | Receives caller-provided AsyncSession |

| withdraw_teacher_application | `_atomic` enter; operation; COMMIT. On exception: ROLLBACK | Receives caller-provided AsyncSession |

| start_teacher_application_review | `_atomic` enter; operation; COMMIT. On exception: ROLLBACK | Receives caller-provided AsyncSession |

| approve_teacher_application | `_atomic` enter; writes; COMMIT. On exception: ROLLBACK | Receives caller-provided AsyncSession |

| reject_teacher_application | `_atomic` enter; writes; COMMIT. On exception: ROLLBACK | Receives caller-provided AsyncSession |



The exact SQL statement ordering within each service function

should be interpreted together with its implementation. The table

summarizes transaction ownership and outcome rather than claiming

that every function performs an identical set of SQL statements.



### Transaction Characterization



The six transaction characterization tests passed.



Observed behavior:



\- New user creation is committed and visible to another connection.

\- Concurrent first-time creation results in exactly one user row.

\- Teacher application creation persists on success.

\- `_atomic` rolls back writes when a later step raises.

\- `_atomic` commits when the session already has an autobegun transaction.

\- Teacher application approval succeeds with current app-role grants.



No explicit `begin()` or `begin_nested()` calls were found

in the transaction scan.



### Scope Clarification



The current API entry point registers four endpoints only.

The teacher application service functions are public service

operations but are not directly exposed by the current `app/main.py`.



No application behavior or transaction implementation was changed

during this audit.

## C. Findings

### High: Missing INSERT privilege on identity.permissions

Evidence:

* permission\_service.py:31 inserts Permission rows.
* oyoon\_app does not have INSERT on identity.permissions.

Impact:

* Permission seeding through the application role can fail.

Recommendation:

* Review whether permission seeding should run exclusively
through an administrative role or receive a narrowly scoped grant.

No privilege change was applied.

### Medium: Missing UPDATE privilege on identity.users

Evidence:

* The live privilege check showed that oyoon\_app lacks UPDATE
on identity.users.
* Service code uses SELECT FOR UPDATE when locking user rows.

Impact:

* Operations that lock user rows can fail with PostgreSQL
insufficient privilege errors.

Recommendation:

* Review the locking strategy and the minimum required privileges.
Do not grant broad UPDATE access without reviewing column-level needs.

No privilege change was applied.

### Low: Original approval privilege expectation differs from observation

Evidence:

* The original characterization requirement expected approval
to fail on identity.user\_roles.
* The live test showed INSERT is granted and approval succeeds.

Recommendation:

* Keep the characterization test aligned with observed behavior.
* Revisit the original acceptance expectation.
s
No application behavior was changed.

## Audit Summary

* Write sites found: 6
* Matrix rows: 6
* Counts match.
* Transaction characterization tests: 6 passed.
* Full selected test suite: 26 passed.
* Test database guard: passed.
* No application or migration changes were made as part of this audit.