# Shared Project Structure

This document defines the recommended source layout for Novin projects. It
explains the responsibility of every directory below `src/`, the allowed
dependency direction, and how to decide where a new class belongs.

The purpose of a consistent `src/` layout is to make a project understandable
without reading the entire codebase. A developer should be able to locate a
feature by asking:

> Is this presentation control, application workflow, persistent data, domain
> behavior, or a device implementation?

The recommended design is:

> **Independent Qt project + layered/MVVM architecture + one source of truth +
> composition-root wiring + typed device interfaces + desktop tests + explicit
> hardware integration checks.**

## Standard project template

Every future product application should start with this structure:

```text
project/
├── AGENTS.md
├── README.md
├── CMakeLists.txt
├── docs/
│   ├── Architecture.md
│   ├── API.md
│   ├── Runbook.md
│   ├── Todos.md
│   └── decisions/
├── src/
│   ├── control/
│   ├── data/
│   ├── domain/
│   ├── hardware/
│   └── main.cpp
├── ui/
├── tests/
└── android/ or deploy/       # Only when the platform requires it
```

Do not create an empty directory merely to make a project look like the
template. Add a layer when it has a real responsibility and at least one class.
For example, EMS Android currently needs `src/control/` but does not yet need a
separate `src/domain/` or `src/hardware/`.

## What belongs under `src/`

`src/` contains production C++ implementation owned by the project.

It should contain:

- Application startup and object composition
- QML-facing controllers and view models
- Domain and session state
- DTOs and data models
- Repositories and persistence
- Hardware and platform interfaces
- Device protocol implementations
- Application-specific business rules

It should not contain:

- QML screens; put them under `ui/`
- Images, audio, JSON data, or other runtime resources; put them under
  `assets/`
- Automated tests or mocks; put them under `tests/`
- Requirements, specifications, or runbooks; put them under `docs/`
- Generated files, CMake build products, or Qt-generated output
- Third-party source; put it under `3rdparty/`
- Deployment scripts; put them under `deploy/`

## Dependency direction

The normal application dependency flow is:

```text
QML in ui/
    |
    v
src/control/
    |
    +----> src/data/
    |
    +----> src/domain/
    |
    +----> src/hardware/ interfaces
    |               |
    |               v
    |        hardware/platform implementation
    |
    v
Novin SDK or Qt/external APIs
```

`src/main.cpp` is allowed to depend on all application layers because it is the
composition root. Other files should follow these rules:

1. UI depends on controllers and public QML state, not hardware transports.
2. Controllers depend on injected data, domain, and gateway interfaces.
3. Controllers do not construct, resolve, or call peer controllers.
4. Cross-controller wiring happens in `main.cpp` through typed Qt connections.
5. Data and domain code does not depend on QML views.
6. Hardware implementations may use device libraries, but they do not depend on
   QML.
7. A lower layer never includes a higher-layer header to make a change easier.

Follow the nearest `AGENTS.md` when a project has a stricter project-specific
rule.

## `src/main.cpp`: composition root

`main.cpp` is responsible for starting and wiring the application.

It may:

- Create `QGuiApplication` or another application object
- Select the Qt style and load startup configuration
- Construct repositories, sessions, services, gateways, and controllers
- Inject dependencies into constructors
- Register C++ objects and singletons with QML
- Wire typed cross-domain signals and slots
- Add image providers or other Qt service adapters
- Load the QML application root

It must not:

- Contain treatment, protocol, persistence, or hardware algorithms
- Become a collection of anonymous workflow classes
- Reconstruct domain state
- Duplicate controller behavior
- Create QML behavior with a long collection of lambdas

For example:

```cpp
ActiveTreatmentSession session;
DeviceGateway gateway;
TreatmentController controller(&session, &gateway);

qmlRegisterSingletonInstance(
    "Product",
    1,
    0,
    "TreatmentController",
    &controller);
```

The exact object lifetime and registration mechanism depend on the Qt project,
but ownership must remain visible in the composition root.

## `src/control/`: QML-facing application control

The `control/` directory contains the C++ side of MVVM: controllers or view
models that QML interacts with.

A controller should be responsible for one application concern, for example:

- Treatment execution
- Navigation and UI locks
- Protocol catalog operations
- Safety state and semantic outcomes
- Camera feed control
- Bluetooth scan control
- Device settings exposed to QML

Controllers normally:

- Expose observable state through `Q_PROPERTY`
- Expose user commands through `Q_INVOKABLE` or typed slots
- Receive dependencies through constructor injection
- Read the current session/domain state instead of caching a protocol copy
- Emit semantic signals with the necessary values
- Convert domain or hardware outcomes into a QML-safe contract
- Remain independent of concrete screen geometry and animations

### Controller boundaries

Do not put the following in a controller:

- Raw Modbus, Bluetooth characteristic, GPIO, or serial parsing when a gateway
  should own it
- Persistent JSON implementation when a repository should own it
- Treatment calculations when a domain or session type should own them
- Colors, dimensions, QML component paths, sounds, dialogs, or animations
- References to peer controllers

A controller may observe a sibling's value through a connection created in
`main.cpp`, but it must not store or call that controller.

Separate semantic states that happen to share an operational area. For
example, a camera's displayed-feed connectivity is not the same as a thermal
camera's safety readiness. Expose independent signals and connect only the
safety-specific state to the emission interlock.

### Good controller signal

```cpp
signals:
    void treatmentStarted(const TreatmentSnapshot& snapshot);
    void startRejected(StartRejectionReason reason);
```

This carries meaning across a boundary. It is preferable to hidden control-flow
through peer-controller calls or captured lambdas.

## `src/data/`: state, persistence, and UI-facing models

The `data/` directory contains information owned by the application and the
objects that preserve, adapt, or expose that information.

Typical files include:

- `ActiveTreatmentSession`
- Protocol repositories
- Favorites and recently used repositories
- User-program repositories
- DTOs and shared value structures
- Qt list models and filter/proxy models
- Preferences that are persisted for the product
- Data conversion and schema validation

### `ActiveTreatmentSession`

When an application has a runtime treatment session, it should be the single
source of truth for its working state. It may own:

- Current protocol and treatment parameters
- Runtime progress and selected section
- Dirty or modified state
- Clamped and validated values
- Per-view state snapshots
- Parameter calculations
- Per-protocol preferences

Controllers should read the current session values instead of keeping another
protocol or session copy. A session signal is often an invalidation trigger:

```text
QML changes session
        |
        v
session emits a value or change signal
        |
        v
controller reads the latest session values
        |
        v
controller commands the gateway or updates its public state
```

This pattern prevents different parts of the application from disagreeing about
the current treatment.

### Repositories

A repository owns durable storage for a particular kind of data:

- Loading and validating a JSON document
- Updating a protocol or user preference
- Creating an atomic file update
- Returning domain or DTO values to callers

A controller should call repository operations but should not know low-level
file format details.

### Qt models

Qt list and filter models belong in `data/` when they adapt product data for QML.
They should not duplicate the canonical repository or session state.

Models must be passive. If building model data requires repositories, create a
data-layer store that prepares a snapshot and pass that snapshot to the model.
A `QAbstractItemModel` should not perform hidden file or repository I/O from
`data()`, setters, or model refresh methods.

## `src/domain/`: product rules and value behavior

Use `domain/` for rules that are meaningful without QML and without a particular
transport.

Examples include:

- Treatment validation
- Safety policies expressed without transport details
- Dose or geometry calculations
- State machines
- Rules for legal parameter combinations
- Product entities and invariant checks
- Value objects with domain semantics

Keep domain code independent of:

- QML
- Serial port classes
- Modbus register numbers
- Camera transport handles
- Android Java APIs
- Controller implementations

### When to keep a type in `data/`

Some existing projects keep domain-like values in `data/` because the values,
session, and repositories are one cohesive established module. Do not split a
stable class only to create a `domain/` directory.

Move or add a class to `domain/` when all of these are true:

1. It represents a product rule rather than storage or controller state.
2. It has no persistence or QML responsibility.
3. A separate location improves reuse and testability.
4. The move does not create circular dependencies.

For a small project, prefer explicit duplication or a focused `data/` type over
an empty abstraction layer.

## `src/hardware/`: device contracts and implementations

The `hardware/` directory is the boundary between product logic and real
devices. Name it more specifically only when the platform does not represent a
hardware device, such as `bluetooth/` for an Android-only transport.

Typical hardware files include:

- A product-facing gateway interface
- A concrete gateway or adapter
- Register definitions
- Telemetry DTOs
- Serial, Modbus, GPIO, camera, or Bluetooth transport integration
- Device state conversion
- Testable protocol encoding and decoding

When a controller would otherwise own transport worker lifetime, extract a
hardware backend interface plus concrete production/demo implementations. The
controller should receive the backend from `main.cpp`; it should expose state
and commands, not construct camera, Bluetooth, or serial workers.

Keep transport details behind a gateway contract. Controllers should express an
operation such as:

```cpp
gateway->startTreatment(request);
```

They should not construct register addresses or serial packets.

### Hardware contract

A gateway interface is a behavior contract, not a wrapper around every device
method. It should define:

- Required operations
- Inputs and outputs
- State and completion signals
- Expected failure behavior
- Whether missing or invalid state fails closed

Safety-related contracts should default to unobserved/unsafe. A default object
must not authorize emission or another hazardous action until the required
telemetry has been received and explicitly evaluated.

Production gateways and test doubles must obey the same contract. Do not test a
mock with behavior that the real gateway cannot support.

### Register ownership

When a project mirrors an MCU map:

1. Keep the canonical register specification in `docs/`.
2. Keep the C++ register mirror in `hardware/`.
3. Update input and output definitions together.
4. Update decoding, gateway commands, and mocks in the same change.
5. Test ordering and telemetry conversion on the desktop.

## Other source directories

Use additional directories only for real responsibilities.

### `src/platform/`

Use for operating-system-specific integration that is not reusable enough for
the SDK:

- Linux service integration
- Android platform adapters
- OS permission coordination
- Platform-specific file or display paths

Keep platform-specific code behind the narrow interface consumed by the
application.

### `src/bluetooth/`

Use for Bluetooth discovery, connection, service, characteristic, and payload
handling after EMS or another mobile project outgrows a single controller.

QML should see semantic states such as `connected` or `deviceDiscovered`, not raw
Android APIs or byte arrays.

### `src/worker/`

Use when a real thread or asynchronous worker ownership model is required.
Every worker must define:

- Its owning thread
- Lifetime and shutdown behavior
- Accepted queued connections
- Data handoff mechanism
- Error and cancellation path

Do not add a worker merely to avoid blocking code that should use Qt asynchronous
I/O.

## Naming and file organization

Use one primary public class per PascalCase `.h`/`.cpp` pair:

```text
src/control/TreatmentController.h
src/control/TreatmentController.cpp
```

Recommended names:

- Controllers: `...Controller`
- Repositories: `...Repository`
- List models: `...Model`
- Gateways: `...Gateway`
- Value/domain types: domain name without a technical suffix
- Internal worker implementation: `...Worker`

Follow the project's existing include style and Qt/C++ conventions. Existing
members normally use `m_`, signals use a past-tense or `...Changed` form, and
slots use `onXxx`.

Headers should contain what consumers require. Keep implementation-only types in
the `.cpp` file or a private implementation header.

## State ownership rules

Only one object should own a mutable fact.

Examples:

- `ActiveTreatmentSession` owns the current treatment values.
- A repository owns the persisted form of protocol data.
- A gateway owns the current device request lifecycle.
- A camera backend owns worker lifetime and frame buffers; its controller owns
  the QML-visible feed state.
- A navigation controller owns route and lock state.
- QML owns transient presentation state such as animation progress.

If two objects both store the same mutable value, specify which is canonical.
Prefer live reads or notifications over duplicated synchronization flags.

## Adding a new class

Use this sequence:

1. Write the responsibility in one sentence.
2. Choose the layer that owns the reason for the class to change.
3. Identify existing classes or interfaces that already perform part of the
   work.
4. Add `ClassName.h` and `ClassName.cpp` in the chosen directory.
5. Include only necessary lower-layer dependencies.
6. Inject dependencies; do not construct peer controllers inside the class.
7. Update `CMakeLists.txt` when the project does not glob source files.
8. Register QML-facing types in `main.cpp` if required.
9. Add a desktop test and mock for pure behavior and device contracts.
10. Update `Architecture.md`, `API.md`, or an ADR when ownership changes.
11. Build the affected project and run its registered tests.

Use the same contract in production and tests. A test-only shortcut must not hide
different behavior in the real dependency.

## Placement decision table

| Code responsibility                                  | Location                     |
| ---------------------------------------------------- | ---------------------------- |
| QML properties, commands, workflow facade            | `src/control/`               |
| Current session or working state                     | `src/data/` or `src/domain/` |
| Protocol persistence and JSON                        | `src/data/`                  |
| Qt list/filter model                                 | `src/data/`                  |
| Pure product rule or validation                      | `src/domain/`                |
| Dose, geometry, or state-machine calculation         | `src/domain/`                |
| Emission, safety, or authorization policy            | `src/domain/`                |
| Aggregating repositories into model-ready snapshots  | `src/data/`                  |
| Transport worker/backend implementation              | `src/hardware/`              |
| Generic QML notification facade                      | `src/control/`               |
| Device-facing gateway interface                      | `src/hardware/`              |
| Modbus, serial, GPIO, or camera transport            | `src/hardware/`              |
| Android permission/platform adapter                  | `src/platform/`              |
| Bluetooth discovery, GATT, or transport              | `src/bluetooth/`             |
| Application object construction and QML registration | `src/main.cpp`               |
| Screens, dialogs, animations, and layout             | `ui/`                        |
| Test doubles and test cases                          | `tests/`                     |
| Shared infrastructure for multiple products          | `novin-sdk/novin-core/`      |
| Shared camera/computer-vision service                | `novin-sdk/novin-vision/`    |
| Shared presentation component                        | `novin-sdk/novin-ui/`        |

## Project-specific application

### HighTesla

- `control/` contains treatment, navigation, catalog, and safety controllers.
- `data/` contains `ActiveTreatmentSession`, repositories, and Qt models.
- `domain/` contains `HighTeslaTypes`, therapy DTOs, conversion, serialization,
  and `TherapyParameterSchema`.
- `hardware/` contains the HIFEM gateway, MCU register map, and telemetry.
- `main.cpp` wires the dual-channel controllers and session.
- Channel A and Channel B sibling methods must remain behaviorally symmetric.
- MCU telemetry, not local `Starting` state, proves emission.

See [hightesla/AGENTS.md](hightesla/AGENTS.md).

### HighTesla Chair

- The C++ layer follows the HighTesla architecture, including `domain/` for
  `HighTeslaTypes`.
- The chair UI exposes one landscape Channel A workflow.
- Internal Channel B telemetry may remain for firmware and safety compatibility.
- Chair-specific navigation and presentation remain in the chair project.
- Do not add chair-only controls to the shared SDK.

See
[hightesla-chair/docs/Architecture.md](hightesla-chair/docs/Architecture.md).

### Helix / Laserscanner

- `control/` contains treatment, navigation, catalog, safety, camera, and
  notification facades.
- `data/` contains the session, `ProtocolStore`, repositories, passive models,
  and `DevicePreferences`.
- `domain/` contains `HelixTypes`, parameter rules, normalization, comparison,
  distance/emission policy, fault definitions, and safety policy.
- `hardware/` contains the Helix device gateway, register definitions, and
  telemetry, production/demo camera backends, and motor-jog timing.
- `CameraController` depends on `CameraBackend`; worker and frame-buffer
  ownership stays in the backend. Displayed-feed connectivity and thermal
  safety readiness are separate contracts.
- `ProtocolMasterModel` receives prepared snapshots from `ProtocolStore` and
  performs no repository I/O.
- Safety policy remains fail-closed for missing or unsafe device state.

See [laserscanner/docs/Architecture.md](laserscanner/docs/Architecture.md).

### EMS Android

- The current production C++ code is intentionally small.
- `control/BluetoothController` is the QML-facing Bluetooth scan facade.
- `main.cpp` owns application startup and QML exposure.
- QML owns presentation, while Android permission and Bluetooth details remain
  in C++.
- Add `bluetooth/`, `data/`, or `domain/` only when connection, persistence, or
  EMS protocol responsibilities become real.

See [ems-android/docs/Architecture.md](ems-android/docs/Architecture.md).

## Novin SDK exception

Novin SDK is a collection of libraries, not a product application. Its packages
therefore use a public-API/private-implementation layout:

```text
novin-core/
├── include/novin/       # Public installed headers
├── src/                 # Implementations and private code
└── tests/

novin-vision/
├── include/novin/
├── src/
└── tests/

novin-ui/
├── qml/
├── include/              # Package integration headers when needed
└── tests/
```

Public SDK headers belong under `include/novin/`; implementations belong under
`src/`. Keep `novin-core`, `novin-vision`, and `novin-ui` independent. Do not put
product treatment rules or application navigation into the SDK.

See [novin-sdk/AGENTS.md](novin-sdk/AGENTS.md).

## Common anti-patterns

Avoid:

- Putting protocol or Modbus logic directly in QML
- Putting UI colors, dialogs, sounds, or animations in C++ controllers
- Constructing one controller from another
- Duplicating `ActiveTreatmentSession` state in controllers
- Adding a manager/service/supervisor with no independently defined
  responsibility
- Creating `domain/` directories and generic base classes for a single use case
- Moving reusable code to `novin-sdk` before a shared product need exists
- Using tests to encode behavior that contradicts the real gateway
- Editing generated source under a build directory
- Moving a class without updating CMake, includes, tests, mocks, and QML
  registration

## Final checklist

Before placing or moving a file:

- [ ] The directory matches the class's main reason to change.
- [ ] Dependencies point toward lower-level layers.
- [ ] The owner of mutable state is clear.
- [ ] Controllers do not depend on peer controllers.
- [ ] QML does not contain hardware protocol logic.
- [ ] Hardware details are isolated behind a testable contract.
- [ ] `main.cpp` remains the only composition root.
- [ ] CMake, includes, tests, QML resources, and registrations are updated.
- [ ] Documentation describes any changed architectural boundary.
- [ ] The affected project builds and its relevant tests pass.
