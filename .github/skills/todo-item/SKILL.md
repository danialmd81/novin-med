---
name: todo-item
description: "Implement exactly one unchecked item from a project's docs/Todos.md end to end — read it, implement, verify with that project's checks, and record the result. Use only when the user explicitly asks to work on a TODO item."
argument-hint: "Optional project and item title/number/text (e.g. 'laserscanner: duplicate protocol id')"
---

# Repository-wide Todo Item

Implement exactly one unchecked `docs/Todos.md` item in one project submodule, then stop. Never loop through multiple items in one turn and never mark an item done if a required verification step failed.

## 1. Select the item and project

- The projects and their independently versioned `docs/Todos.md` files are:
  - `projects/hightesla/docs/Todos.md`
  - `projects/hightesla-chair/docs/Todos.md`
  - `projects/laserscanner/docs/Todos.md`
  - `projects/novin-sdk/docs/Todos.md`
  - `projects/ems-android/docs/Todos.md`
- If the argument names no item, list the unchecked items and ask which one. If the project is ambiguous, ask which project.
- Read the item's **full text and all sub-bullets**, including nested checked/unchecked children. Its scope comes from the wording, not the heading or the file where it is listed.
- If two readings would change behavior, ask; otherwise resolve ambiguity from the source code.

## 2. Read the local rules before editing

Source edits belong inside the project submodule, not only in the parent repository. For the selected project, read:

- its `AGENTS.md` (canonical architecture and coding rules),
- its README,
- its `.github/copilot-instructions.md`,
- applicable `.github/instructions/*.instructions.md` files,
- its local workflow skills listed below.

Use the nearest local guide over conventions from another project; do not transfer HighTesla patterns to Helix mechanically. Do not run deployment, service, GPIO, storage, or camera setup scripts against an unintended target.

Local `todo-item` and verification skills:

- HighTesla: `.github/skills/todo-item/SKILL.md`, `.github/skills/toast-sync/SKILL.md`; `AGENTS.md` names `.github/skills/verify/SKILL.md`, which may be absent — if absent, run the build, CTest, and architecture greps described in `AGENTS.md` directly.
- HighTesla Chair: `.github/skills/todo-item/SKILL.md`, `.github/skills/verify/SKILL.md`, `.github/skills/toast-sync/SKILL.md`
- Novin SDK: `.github/skills/todo-item/SKILL.md`, `.github/skills/novin-sdk-validation/SKILL.md`
- Laserscanner: `.github/skills/todo-item/SKILL.md`, `.github/skills/toast-sync/SKILL.md`; its `AGENTS.md` references `.github/skills/verify/SKILL.md`, which may be absent — if absent, run the build/CTest/architecture checks described in `AGENTS.md` directly.
- EMS Android: no local todo-item skill yet; follow its `AGENTS.md` and `docs/Runbook.md`.

Where a local skill exists for the project, follow it; this skill adds cross-project routing and the shared rules below.

## 3. Implement

- Keep the change focused on the selected item. Do not fix unrelated TODOs or pre-existing issues.
- Follow the project's layering: C++ owns domain logic, state transitions, persistence, transport, and safety policy; QML owns layout, animation, presentation state, navigation, toasts, sounds, and dialogs. Never duplicate domain state in QML or controllers.
- Controllers must not construct, hold, invoke, or singleton-lookup peer controllers. Genuine cross-domain wiring belongs in `src/main.cpp` with typed signal-to-member-slot connections; no lambda side effects or `SIGNAL()`/`SLOT()` strings.
- Read `ActiveTreatmentSession` values on demand; session signals trigger re-reads rather than caching protocol state. HighTesla keeps A/B channel APIs and MCU-confirmed emission; Helix keeps `SafetyController` session-free and uses the `HelixController(activeSession, gateway)` constructor order.
- Before changing one of a paired method set (channel A/B, load/save, protocol variants), compare its sibling and preserve equivalent guards, clamping, and notifications.
- No new managers, supervisors, or workflow coordinators. Prefer early returns and linear control flow over nested branches and boolean-flag spaghetti.
- Keep protocol limits/defaults in their owning schema/type (for example `TherapyParameterSchema` or `HighTeslaTypes`); do not scatter hardcoded values. HighTesla toasts follow the documented IPG/IPD title and comment rule or `// Not in document`.
- Never bypass hardware safety guards in UI-facing convenience methods.

## 4. Test policy

- **Behavior/domain/C++/hardware-facing changes:** add or update a focused, desktop-safe Qt Test in that project's test tree and register it in the relevant test `CMakeLists.txt`. Use the project's mocks and `QSignalSpy`; do not require a real device, camera, GPIO, serial port, ALSA playback, touch/EGLFS input, or real MCU timing.
- **UI-only or QML-only changes:** do not add or run a dedicated UI/QML test, and do not write tests that inspect UI/QML source text. Verify with the application build and a navigation/runtime check when available. State plainly what automated tests cannot cover. A test is not a completion requirement when the behavior (layout, look, visual presentation) cannot be meaningfully tested: still mark the item `[x]` with a `done:` note recording the coverage limitation.
- **Documentation-only changes:** no test unless documentation tests exist.

## 5. Verify

Run the selected project's verification from its CMake root, not the parent repository. Use the local verify/validation skill where available. Build directories may belong to a different Qt kit — use a fresh directory or reconfigure when the cache disagrees. Enable `-DBUILD_TESTING=ON` (or accept an already-configured `ON`) before relying on CTest.

- **HighTesla / HighTesla Chair:** build, CTest, and the architecture greps. Use `.github/skills/verify/SKILL.md` in Chair, or the equivalent greps described in HighTesla's `AGENTS.md` when its verify skill is absent. Those greps check for peer-controller includes, lambda/string-based connects, and toast calls without a spec or undocumented comment; they should print nothing. Also check by eye that shape enums are not cast to `int` outside the types file and that min/max/step values are not hardcoded outside it. For UI-only tasks, build and run the architecture greps but skip CTest and test-writing. If only `testStartRejectedReasons` fails, rerun it once.
- **Laserscanner:** build; configure with `-DBUILD_TESTING=ON` and `USE_LOCAL_NOVIN_CORE`, `USE_LOCAL_NOVIN_VISION`, and `USE_LOCAL_NOVIN_UI`; run CTest for behavior changes; apply the architecture checks in `AGENTS.md` (typed connects, controller isolation, session source of truth, safety separation). UI-only todos use the build plus a navigation/runtime check.
- **Novin SDK:** use `.github/skills/novin-sdk-validation/SKILL.md`. Configure and build each affected library independently from its own directory, run CTest for Core/UI when configured, and include install/`find_package` checks for packaging or public API changes. Do not claim camera, GPIO, serial, or ALSA behavior was validated.
- **EMS Android:** configure and build the intended Android kit in its own ABI-specific directory and perform the documented minimum validation in `docs/Runbook.md`. There is no automated test target yet.

Report each step as pass or fail with the key output line. If the same step fails twice with the same error, stop and paste the error verbatim rather than retrying.

## 6. Record

In that project's `docs/Todos.md`, change **only the selected item** from `[ ]` to `[x]` and add a short `done:` line in the existing style:

- For a bug, state the cause; name the key class/method changes and, for non-UI behavior, the test names.
- For UI-only items, follow the local style: no test names and no device-check limitations.
- Keep lines short (about 100 characters) so a long `done:` note does not spill into the next item.
- Note automated-test coverage limitations accurately; never present a device check as completed if it was not.
- Do not touch other items, their sub-bullets, or unrelated files.

## 7. Report

Reply with links to the changed files and the verification result per step. State any behavior not covered by automated tests, but do not report device testing as a remaining task when it was never required. For HighTesla-family design-rule review, offer `arch-reviewer`. Do not claim a second item was started.

## Completion criteria

- Exactly one selected item is implemented and recorded.
- Every required verification step passed, or the blocking failure was reported and the item was left unchecked.
- Unselected todo items and unrelated files remain unchanged.
- Hardware or runtime behavior is not claimed as verified unless it was actually exercised.

## Design sheets

Every main project keeps `docs/design/`. Device projects use `README`, `control`, `data`, `domain`,
`hardware`, `ui`; Novin SDK uses one sheet per package or `novin-core` folder.
When the item changes classes, responsibilities or flows, update the matching sheet and run the
project's `design-check.py` in `.github/checks/`. A
failure blocks completion.
