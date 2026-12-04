# Novin Med Projects: Architecture and Source-Structure Manual

This document is the shared setup manual for all Novin Med Qt, Android, SDK,
and infrastructure projects. It defines **where code belongs, why it belongs
there, how files are named, and how a new project should be prepared**.

Use this file when:

- creating a new project or an application variant;
- placing or moving an existing class;
- reviewing architecture in a pull request;
- onboarding a new developer;
- deciding whether a class belongs in the shared Novin SDK or in one product;
- preparing a desktop, cross-compiled, or Android build.

This is a living architectural contract. Product-specific `AGENTS.md`,
`docs/Architecture.md`, and `docs/API.md` files can add stricter rules, but they
must not contradict the responsibilities described here. If documentation and
source disagree, resolve the conflict deliberately and update both.

## 1. Architectural Introduction

A Novin Med application is divided into two connected ideas:

1. **The runtime product**, containing C++, QML, hardware adapters, assets,
   tests, and deployment scripts.
2. **The source of truth and knowledge**, containing architecture rules,
   API contracts, reports, diagrams, runbooks, and developer notes.

The runtime source follows an MVVM/layered structure:

```text
QML UI
  |
  v
src/control/        C++ ViewModels and application-facing facades
  |
  +--> src/data/     Session state, repositories, models, preferences
  |
  +--> src/domain/   Product rules, DTOs, validation, calculations
  |
  +--> src/hardware/ Device contracts and transport implementations
  |
  v
Qt / Novin SDK / operating system / physical device
```

`src/main.cpp` is the composition root. It may connect to every layer because
it constructs and wires the complete application. Ordinary classes must not
reach upward for peer objects, singleton lookups, or hidden construction.

The normal responsibility split is:

| Concern                                                     | Primary location                       |
| ----------------------------------------------------------- | -------------------------------------- |
| Application startup and QML object registration             | `src/main.cpp`                         |
| QML-facing state and commands                               | `src/control/`                         |
| Runtime working state                                       | `src/data/` or `src/domain/`           |
| Durable JSON, preferences, and device history               | `src/data/`                            |
| Qt list and proxy models                                    | `src/data/`                            |
| Pure product rules and calculations                         | `src/domain/`                          |
| Device-facing interfaces and implementations                | `src/hardware/`                        |
| Android or OS-specific adaptation                           | `src/platform/` or `src/bluetooth/`    |
| Screens, layout, animation, dialog, navigation, and sound   | `ui/`                                  |
| Runtime fonts, images, audio, JSON, and keyboard layouts    | `assets/`                              |
| Desktop and mock tests                                      | `tests/`                               |
| Architecture, API, runbook, decisions, and remaining work   | `docs/`                                |
| Measurement reports, experiment reports, PDFs, and diagrams | `report/`, `diagram/`, or `notes/`     |
| Target deployment scripts and target configuration          | `deploy/`                              |
| Vendored third-party source                                 | `3rdparty/`                            |
| CMake and Qt generated output                               | `build/` or the system build directory |

An application should have one clearly defined owner for every mutable fact.
For example:

- `ActiveTreatmentSession` owns the current treatment parameters.
- A repository owns the persisted JSON form of protocols or preferences.
- `ProtocolCatalogController` owns catalog inventory presentation.
- `NavigationController` owns route and navigation-lock state.
- `HelixGateway` or `HighTeslaGateway` owns device-request lifecycle.
- A camera backend owns camera worker lifetime and frame buffers.
- QML owns transient presentation state such as animations and open dialogs.

If two objects hold the same mutable value, the architecture must identify
which object is canonical and how the duplicate stays synchronized.

## 2. Repository and Submodule Layout

The collection at `projects/` is not one build root. It contains independent
projects and infrastructure directories. The repository should not have a
single CMake command that builds every product.

```text
projects/
├── novin-sdk/                 Shared libraries and shared UI package
├── hightesla/                 Standalone dual-channel HIFEM application
├── hightesla-chair/           Landscape/RK3568 chair application variant
├── laserscanner/              Helix laser scanner application
├── ems-android/               EMS Android tablet application
├── 4_keyboard/                Qt Quick keyboard example
├── 5_cross_compile/           Cross-toolchains and target Qt/OpenCV setups
├── 6_rk_image/                Rockchip image and deployment assets
├── 1_rpi_qt/                  Raspberry Pi Qt reference material
├── 2_git_server/              Git/Gitea server documentation
├── 3_novin_device_structure/  Device-network and structure diagrams
└── laserscanner-al35w/        Reserved or alternate project location
```

Some directories are Git submodules and have their own Git history:

- `novin-sdk/`
- `hightesla/`
- `hightesla-chair/`
- `laserscanner/`
- `ems-android/`

For a submodule:

1. Make source edits inside the submodule.
2. Build and test inside the submodule.
3. Commit source changes in the submodule repository.
4. Update the parent repository pointer only after the submodule commit exists.
5. Preserve unrelated submodule changes.

Do not treat a changed submodule pointer alone as a source implementation.
Do not edit build directories or vendored source in `3rdparty/` unless the task
is intentionally an upgrade or vendor patch.

## 3. Standard Qt Product Template

A complete standalone Qt product should normally begin with this structure:

```text
ProductName/
├── AGENTS.md
├── README.md
├── CMakeLists.txt
├── src/
│   ├── main.cpp
│   ├── control/
│   ├── data/
│   ├── domain/
│   └── hardware/
├── ui/
│   ├── Main.qml
│   ├── App/
│   ├── Auth/
│   ├── Splash/
│   └── Style/
├── assets/
│   ├── audio/
│   ├── data/
│   ├── fonts/
│   ├── icons/
│   ├── images/
│   └── keyboard/
├── tests/
│   ├── CMakeLists.txt
│   ├── mocks/
│   └── test_*.cpp
├── docs/
│   ├── Architecture.md
│   ├── API.md
│   ├── Runbook.md
│   ├── Todos.md
│   └── decisions/
├── deploy/
├── report/
├── diagram/
├── notes/
└── 3rdparty/
```

The directories in this template have different roles:

### Development and runtime directories

These contain files needed to develop, build, or run the product:

- `src/`
- `ui/`
- `assets/`
- `tests/`
- `deploy/`
- `3rdparty/`

They are the **inner implementation area**.

### Architecture and knowledge directories

These explain the product or record evidence about it:

- `docs/`
- `report/`
- `diagram/`
- `notes/`

They are the **outer knowledge area**.

Do not put application source, QML, runtime assets, or test executables inside
`docs/`, `report/`, `diagram/`, or `notes/`. Do not put normative architecture
rules inside a test report. Put the rule in `docs/`; put its evidence in
`report/`.

## 4. The `src/` Directory

The `src/` directory is the project-owned production C++ area.

The CMake source root should be the application directory, not a repository
parent. For example:

- HighTesla CMake source: `projects/hightesla/hightesla/`
- Chair CMake source: `projects/hightesla-chair/hightesla-chair/`
- Helix CMake source: `projects/laserscanner/laserscanner/`
- EMS CMake source: `projects/ems-android/ems/`

Do not edit the following under `src/`:

- QML layout or screens;
- image, audio, font, or JSON runtime resources;
- automated test code;
- generated CMake output;
- third-party source;
- deployment scripts.

### 4.1 `src/main.cpp`: composition root

`src/main.cpp` is the only normal application composition root.

It owns:

- Qt application creation;
- Qt font, virtual keyboard, logging, and style setup;
- repository and session construction;
- gateway, backend, worker, and service construction;
- controller construction;
- constructor dependency injection;
- typed signal/slot connections;
- QML singleton and type registration;
- image-provider registration;
- application shutdown wiring;
- loading the QML engine or Android entry surface.

It must not contain treatment algorithms, protocol JSON parsing, Modbus register
encoding, camera calculations, or complete UI workflow implementations.

Example composition:

```cpp
ActiveTreatmentSession activeSession;

ClinicalProtocolRepository clinicalRepository;
UserProgramRepository userProgramRepository;
FavoritesRepository favoritesRepository;
RecentlyUsedRepository recentlyUsedRepository;

HelixGateway gateway(&modbus);

ProtocolCatalogController catalogController(
    &activeSession,
    &clinicalRepository,
    &userProgramRepository,
    &favoritesRepository,
    &recentlyUsedRepository);

HelixController helixController(&activeSession, &gateway);
NavigationController navigationController(&activeSession);

// Cross-domain typed connection belongs in the composition root.
QObject::connect(
    &helixController,
    &HelixController::treatmentCompleted,
    &catalogController,
    &ProtocolCatalogController::recordTreatmentCompletion);
```

Object lifetime must remain visible in `main.cpp`. Do not hide construction
inside an application service or peer controller.

### 4.2 `src/control/`: application controllers

`src/control/` contains C++ classes that act as QML-facing ViewModels or
application facades.

A controller owns one application concern. It normally:

- exposes state through `Q_PROPERTY`;
- exposes commands through `Q_INVOKABLE` or public Qt slots;
- accepts lower-layer dependencies through constructor injection;
- reads session or domain state live;
- converts hardware/domain outcomes into semantic controller outcomes;
- emits past-tense or `...Changed` signals;
- remains independent of QML colors, dimensions, animations, paths, dialogs,
  and sounds.

A controller must not:

- construct or resolve another controller;
- store a peer controller pointer;
- use singleton lookups to find a peer controller;
- parse device transport frames;
- contain persistence file-format code;
- contain canonical domain calculations;
- emit presentation effects directly;
- store a second copy of the active session protocol.

#### Shared controller responsibilities

The following responsibilities exist across multiple applications:

| Responsibility      | HighTesla and Chair                     | Helix Laserscanner                      | EMS Android                     | Purpose                                               |
| ------------------- | --------------------------------------- | --------------------------------------- | ------------------------------- | ----------------------------------------------------- |
| Treatment execution | `HighTeslaController`                   | `HelixController`                       | Optional `EmsController`        | Coordinates treatment state and device commands       |
| Navigation          | `NavigationController`                  | `NavigationController`                  | Optional `NavigationController` | Owns routes and navigation locks                      |
| Protocol catalog    | `ProtocolCatalogController`             | `ProtocolCatalogController`             | Optional `CatalogController`    | Coordinates protocol/user-program/favorite/history UI |
| Runtime safety      | `SafetyController`                      | `SafetyController`                      | Optional `SafetyController`     | Owns product or runtime fault policy                  |
| Active session      | `ActiveTreatmentSession` in `src/data/` | `ActiveTreatmentSession` in `src/data/` | Optional project session        | Owns working treatment state                          |

The names show the intended convention:

- Shared responsibilities keep the shared name:
  `NavigationController`, `ProtocolCatalogController`, `SafetyController`.
- Product-specific treatment behavior keeps the product prefix:
  `HighTeslaController`, `HelixController`.
- A future EMS treatment controller should use a product prefix too:
  `EmsController`, not an unexplained generic `Controller`.
- Controller suffixes describe ownership:
  `CameraController`, `BluetoothController`, `SettingsController`,
  `LoggingController`, `DiagnosticsController`.

#### Actual HighTesla control classes

The HighTesla and Chair applications use:

- `HighTeslaController`
  - owns dual-channel or chair treatment execution;
  - reads `ActiveTreatmentSession` values on demand;
  - communicates with `DeviceGatewayHifem`;
  - distinguishes MCU-confirmed activity from local `Starting` state;
  - emits treatment progress and semantic rejection outcomes.
- `NavigationController`
  - owns stack and view routing;
  - owns navigation locks and per-view UI state;
  - coordinates session snapshots without implementing protocol calculations.
- `ProtocolCatalogController`
  - owns clinical protocols, user programs, favorites, and recently used history;
  - injects the relevant repositories;
  - owns the passive protocol catalog model;
  - loads protocols into the active session.
- `SafetyController`
  - owns fault decoding and fault prioritization;
  - reads channel and health state;
  - emits a fail-safe authorization state;
  - does not bypass channel or emission guards.

#### Actual Helix control classes

The Laserscanner/Helix application uses:

- `HelixController`
  - owns treatment orchestration;
  - reads `ActiveTreatmentSession` on demand;
  - applies Helix emission/distance policy;
  - communicates with `DeviceGatewayHelix`;
  - receives thermal and emission safety state through explicit inputs.
- `NavigationController`
  - owns route, view, and navigation-lock state;
  - restores session snapshots for stack depth.
- `ProtocolCatalogController`
  - injects clinical, user-program, favorite, and recent-history repositories;
  - prepares model-ready catalog records and timestamps;
  - loads catalog or recent-history values into `ActiveTreatmentSession`;
  - refuses protocol mutations while emission is active.
- `SafetyController`
  - owns runtime safety orchestration;
  - combines thermal, distance, emergency-stop, fault, and hardware state;
  - remains fail-closed.
- `CameraController`
  - is a QML facade over `CameraBackend`;
  - reports displayed-feed state separately from thermal safety readiness.
- `CameraImageProvider`
  - converts a camera frame or image into a Qt Quick image provider.
- `NotificationController`
  - exposes semantic notification and toast requests;
  - does not contain layout or animation.

#### Actual EMS control class

- `BluetoothController`
  - owns Bluetooth discovery and connection state visible to QML;
  - should expose device names, connection state, and semantic outcomes;
  - should not expose raw Android Bluetooth objects or characteristic arrays.

#### Controller signal examples

Prefer semantic signals:

```cpp
signals:
    void treatmentStarted();
    void treatmentCompleted(const SessionLogEntry& log);
    void startRejected(StartRejectionReason reason);
    void catalogChanged();
    void catalogNoticeRequested(
        const QString& title,
        const QString& message,
        const QString& toastType);
```

Do not emit presentation state such as `showRedWarningDialogWithIconX` from
the controller. Let QML receive a semantic warning and choose presentation.

#### Candidate control classes for future projects

A new project may add classes such as:

- `PulseController`
- `StimulationController`
- `ScanController`
- `ImagingController`
- `MotorController`
- `HeatingController`
- `CoolingController`
- `SensorController`
- `LoggingController`
- `DiagnosticsController`
- `DeviceSettingsController`
- `BatteryController`
- `BluetoothController`
- `UpdateController`

Use a project prefix when its behavior belongs to one product:

- `HighTeslaSettingsController`
- `HelixScanController`
- `EmsUpdateController`

Use a shared name only when behavior is genuinely identical and the
implementation is reusable across products.

### 4.3 `src/data/`: state, repositories, and models

`src/data/` owns application state and persistence that is data-shaped rather
than pure product policy.

Typical responsibilities include:

- active treatment or session state;
- protocol repository CRUD;
- favorite and recently-used persistence;
- user-program persistence;
- Qt list models;
- Qt filter and proxy models;
- persisted application preferences;
- catalog snapshot conversion;
- JSON conversion and schema hooks;
- view-state or stack-state snapshots.

Data code must not depend on a peer controller or on QML layout.

#### `ActiveTreatmentSession`

`ActiveTreatmentSession` is the canonical runtime working-state object for
treatment applications.

Shared name:

- `ActiveTreatmentSession`

It may own:

- current protocol DTO;
- selected channel or selected treatment item;
- treatment parameters;
- dirty/modified state;
- baseline protocol state;
- per-view protocol snapshots;
- active field or active edit state;
- recalculation and normalization triggers;
- per-protocol preferences such as skip-info behavior.

The session should not own:

- a transport send operation;
- a Modbus register address;
- a controller-to-controller command;
- QML layout;
- an animation or dialog.

Controllers read session values live:

```text
QML changes ActiveTreatmentSession
        |
        v
session emits a state or invalidation signal
        |
        v
controller re-reads session values
        |
        v
controller updates a gateway or public state
```

Never cache a protocol copy in every controller. A session signal is usually a
trigger; it is not a reason to build a second session representation.

#### Protocol repositories

Repository names use the shared concept plus the `Repository` suffix:

- `ClinicalProtocolRepository`
- `UserProgramRepository`
- `FavoritesRepository`
- `RecentlyUsedRepository`

They perform:

- JSON loading and saving;
- collection keys;
- protocol DTO conversion;
- duplicate-name checks;
- ID normalization;
- reset and removal operations;
- favorite or bounded history persistence.

A repository should not:

- decide navigation;
- emit a toast;
- manipulate `ActiveTreatmentSession`;
- expose QML layout models;
- call another controller.

When repository classes use Novin Core JSON/favorite/recent base classes,
application repositories remain the location of product JSON keys and DTO
conversion. Do not move `HelixProtocol` or `TherapyProtocol` conversion into
the generic SDK repository.

#### Catalog aggregation decision

Catalog repository aggregation belongs in a catalog controller or catalog
data adapter, not in a new permanent repository façade by default.

The current Laserscanner and HighTesla patterns inject the repositories into
`ProtocolCatalogController`, which:

1. loads the repositories;
2. combines clinical, user, favorite, and recent entries;
3. marks favorite and timestamp fields;
4. converts the values to `CatalogProtocolRecord`;
5. passes the records to a passive model.

Do not reintroduce a `ProtocolStore` or a similar static aggregate unless a
concrete responsibility is no longer owned cleanly by the existing catalog
controller or an independently testable data adapter. A static store often
becomes an anonymous replacement for dependency injection.

If an aggregate data type is genuinely required, prefer a small data-layer
snapshot or service with constructor-injected repositories, for example:

- `ProtocolCatalogSnapshot`
- `ProtocolCatalogAggregator`

Do not call it `Manager`, `Service`, or `Supervisor` unless it has a precise
and independently tested responsibility.

#### Models

Model names describe the QML adaptation:

- `SectionListModel`
- `ProtocolCatalogModel`
- `ProtocolFilterModel`
- `TreatmentProgressModel`
- `DeviceListModel`

Models should:

- own row data and model roles;
- emit `dataChanged`, `rowsInserted`, and related Qt signals;
- update or remove records with explicit methods;
- remain passive.

Models must not:

- open files;
- instantiate repositories;
- read a session singleton;
- calculate treatment safety;
- contain hidden network or hardware calls.

Repository aggregation and session snapshot preparation happen outside
`data()` and setters.

#### Shared data classes

These names are shared or candidate-shared:

- `ActiveTreatmentSession`
- `ClinicalProtocolRepository`
- `FavoritesRepository`
- `RecentlyUsedRepository`
- `UserProgramRepository`
- `SectionListModel`
- `ProtocolCatalogModel`
- `ProtocolFilterModel`
- `ProtocolCatalogSnapshot`
- `TreatmentProgressModel`
- `DevicePreferences`
- `SessionLogEntry`

Product-specific DTOs remain in `domain/`, not in `data/`.

### 4.4 `src/domain/`: product rules and value types

`src/domain/` is the home for meaningful product behavior that should run
without QML and should not know about serial packets or register addresses.

A domain class or file may contain:

- protocol DTOs;
- enum and DTO conversion;
- JSON DTO conversion;
- normalization and comparison;
- parameter limits;
- parameter schema;
- dose/geometry calculations;
- treatment or distance policy;
- emission policy;
- fault classification;
- state-machine rules;
- invariant checks;
- pure safety decisions.

Domain code must not depend on:

- QML;
- `main.cpp`;
- peer controllers;
- QAbstractListModel;
- serial or Modbus implementation;
- camera or Android transport handles;
- a repository file path.

Domain code may use Qt value types and containers when it is the established
serializable data representation. It must not become an application controller
simply because it uses Qt.

#### Shared domain responsibility table

| Responsibility              | HighTesla                         | Helix Laserscanner                  | Future/optional naming     |
| --------------------------- | --------------------------------- | ----------------------------------- | -------------------------- |
| Product DTO and enums       | `HighTeslaTypes`                  | `HelixTypes`                        | `[Product]Types`           |
| Parameter schema            | `HighTeslaParameterSchema`        | `HelixParameterSchema`              | `[Product]ParameterSchema` |
| Safety and treatment policy | `HighTeslaPolicy`                 | `HelixPolicy`                       | `[Product]Policy`          |
| Fault classification        | `FaultCatalog`                    | `FaultCatalog`                      | Shared `FaultCatalog`      |
| Protocol comparison         | Product-specific helper if needed | `ProtocolComparator` if extracted   | `ProtocolComparator`       |
| Protocol normalization      | Product-specific helper if needed | `ProtocolNormalizer` if extracted   | `ProtocolNormalizer`       |
| Emission authorization      | `HighTeslaPolicy` or state helper | `EmissionPolicy`                    | `EmissionPolicy`           |
| Treatment distance          | Dual-channel channel policy       | `TreatmentDistancePolicy`           | `TreatmentDistancePolicy`  |
| State machine               | `TreatmentStateMachine`           | `TreatmentStateMachine` if separate | `TreatmentStateMachine`    |

The exact name is not mandatory if a responsibility remains small and cohesive.
Do not create separate files for every enum, DTO, and setter simply to make the
directory look complete.

#### Actual HighTesla domain classes

- `HighTeslaTypes`
  - contains the HIFEM protocol, sections, channels, session log, and enum DTOs;
  - performs enum conversion and protocol JSON serialization.
- `HighTeslaParameterSchema`
  - owns canonical parameter names and limits;
  - creates defaults and enforces repeatable parameter schema behavior.
- `HighTeslaPolicy`
  - owns treatment and safety calculations;
  - keeps channel/frequency/intensity rules outside QML and controllers.
- `FaultCatalog`
  - maps fault codes or fault conditions to canonical fault definitions.

#### Actual Helix domain classes

- `HelixTypes`
  - contains protocol, session log, wavelength, and delivery DTOs;
  - performs Helix-specific JSON conversion.
- `HelixParameterSchema`
  - owns parameter limits and canonical defaults.
- `HelixPolicy`
  - owns unified normalization, comparison, runtime, distance, and safety
    decisions used by the Helix application.
- `FaultCatalog`
  - owns fault identity and classification.

When Helix policy grows too large, split only at real responsibility boundaries,
for example:

- `ProtocolNormalizer`
- `ProtocolComparator`
- `TreatmentDistancePolicy`
- `EmissionPolicy`
- `ThermalSafetyPolicy`

Do not extract classes only to match a folder pattern.

#### Domain DTO naming

DTO names should describe the value rather than the storage:

Good:

- `TherapyProtocol`
- `HelixProtocol`
- `SessionLogEntry`
- `WavelengthConfig`
- `SafetySnapshot`
- `TreatmentRequest`
- `TelemetryFrame`

Avoid:

- `ProtocolDataObjectManager`
- `MyStruct`
- `StateDataInfo`
- `CommonModel`

### 4.5 `src/hardware/`: contracts and implementations

`src/hardware/` contains the boundary between product logic and real devices.
Use another directory only when the transport is platform-specific rather than
hardware-like, for example `src/bluetooth/` or `src/platform/`.

#### Device gateway contracts

A gateway contract is a behavior interface used by controllers and policies.

Actual interface names:

- `DeviceGatewayHifem`
- `DeviceGatewayHelix`

Candidate interface names:

- `DeviceGateway`
- `StimulationGateway`
- `LaserGateway`
- `SensorGateway`
- `MotorGateway`
- `BluetoothGateway`
- `CameraBackend`

Gateway interfaces should define:

- device operations;
- request/response inputs;
- completion and state signals;
- link-health state;
- failure and timeout behavior;
- fail-safe defaults for missing or unobserved state.

Do not expose register maps or byte arrays through a controller-facing gateway.

#### Concrete gateway implementations

Actual implementations:

- `HighTeslaGateway`
  - owns the HIFEM Modbus RTU integration;
  - maps MCU operations to the HIFEM register map;
  - decodes `HighTeslaTelemetry`;
  - is implemented against `DeviceGatewayHifem`.
- `HelixGateway`
  - owns the Helix Modbus RTU integration;
  - maps laser operations and telemetry;
  - decodes `HelixTelemetry`;
  - is implemented against `DeviceGatewayHelix`.

Candidate implementation names:

- `ModbusDeviceGateway`
- `SerialSensorGateway`
- `GpioMotorGateway`
- `BluetoothGattGateway`
- `CameraGateway`

#### Register and telemetry files

Actual product files:

- `HighTeslaRegisters`
- `HighTeslaTelemetry`
- `HelixRegisters`
- `HelixTelemetry`

For a new MCU or device, name files:

- `[Product]Registers`
- `[Product]Telemetry`
- `[Product]CommandCatalog`
- `[Product]FaultCatalog` if fault decoding is transport-specific

Keep one canonical register specification. For HighTesla, this is the
`docs/comm_map.h` mirror synchronized with `HighTeslaRegisters.h`.

When changing a register map:

1. update the canonical document;
2. update the C++ register mirror;
3. update gateway encode/decode methods;
4. update gateway mocks;
5. update register or telemetry tests;
6. run desktop tests and, where safety matters, target/hardware verification.

#### Camera backends

Camera ownership is a strong example of the backend pattern.

Actual Helix files:

- `CameraBackend`
  - abstract camera backend interface;
  - defines camera state and frame behavior.
- `NovinCameraBackend`
  - production implementation;
  - owns thermal/optical camera workers and frame buffers.
- `DemoCameraBackend`
  - desktop/demo implementation;
  - supplies deterministic behavior without real cameras.

`CameraController` depends on `CameraBackend`; it does not instantiate
`NovinCameraBackend` or `DemoCameraBackend`. `main.cpp` chooses the
implementation.

Displayed camera connectivity must not be used as proof of thermal safety.
Those are separate state inputs.

Candidate backend names:

- `CameraBackend`
- `DemoCameraBackend`
- `NovinCameraBackend`
- `AudioBackend`
- `SensorBackend`
- `MotorBackend`
- `BluetoothBackend`
- `StorageBackend`
- `PlatformPreferencesBackend`

If a project only needs a camera transport but no abstract implementations,
do not add a base interface prematurely. Add the interface when it is needed
by a controller, desktop demo, and production implementation.

#### Motor and worker classes

Actual Helix worker or timing class:

- `MotorJogger`
  - owns repeat cadence and watchdog behavior;
  - applies fail-safe timing for motor jogging.

Candidate future worker names:

- `SensorWorker`
- `TelemetryWorker`
- `CameraFrameWorker`
- `BluetoothWorker`
- `DataRecorderWorker`
- `MotorJogger`
- `PulseGenerator`
- `FirmwareUpdateWorker`

A worker or backend must define:

- owner thread;
- start and stop behavior;
- queued connection behavior;
- cancellation behavior;
- frame or buffer ownership;
- failure and watchdog behavior;
- shutdown lifetime.

Do not add a generic `WorkerManager` for a one-worker feature.

#### Hardware test doubles

Tests use product-specific mock names:

- `MockDeviceGatewayHifem`
- `MockModbusClient`
- `MockDeviceGatewayHelix`
- `MockModbusMaster`

Mock names should match the real interface or transport they replace:

- `Mock<InterfaceName>`
- `<Device>Fake`
- `InMemory<Transport>`

A mock must honor the real gateway contract. It must not authorize a state that
the production gateway would not authorize.

### 4.6 Optional additional source directories

Add these only when they represent real architecture.

#### `src/platform/`

Use for OS-specific adapters:

- Android permission handling;
- Android file or storage paths;
- Linux service detection;
- target display or EGLFS setup;
- OS permission coordination.

Name platform classes by responsibility:

- `AndroidPermissionController`
- `AndroidStorageAdapter`
- `LinuxDeviceDiscovery`
- `EglfsDisplayBackend`

Do not add `src/platform/` for two constants or a single runtime check.

#### `src/bluetooth/`

Use after Bluetooth responsibilities outgrow `BluetoothController`.

Possible files:

- `BluetoothBackend`
- `BluetoothGattClient`
- `BluetoothDevice`
- `BluetoothDiscoveryWorker`
- `BluetoothPacketCodec`
- `BluetoothGattContract`

QML-facing state remains in `BluetoothController`.

#### `src/worker/`

Use when a real thread or asynchronous worker is the stable architectural
owner. It should contain:

- worker implementation;
- queue contract;
- data handoff DTO;
- shutdown behavior.

Do not create `src/worker/` for synchronous helper functions.

## 5. `src/main.cpp` Wiring Rules

The composition root should be explicit and auditable.

Use constructor injection:

```cpp
ProtocolCatalogController(
    ActiveTreatmentSession* activeSession,
    ClinicalProtocolRepository* clinicalRepository,
    UserProgramRepository* userProgramRepository,
    FavoritesRepository* favoritesRepository,
    RecentlyUsedRepository* recentlyUsedRepository);
```

Use typed Qt signal/slot connections:

```cpp
QObject::connect(
    controller,
    &HighTeslaController::sessionLogCreated,
    catalogController,
    &ProtocolCatalogController::recordCompletedSession);
```

Do not use:

- lambdas to capture peer controllers;
- `SIGNAL` and `SLOT` strings;
- singleton lookup from a controller;
- peer-controller calls;
- an application supervisor that recreates the composition root.

When a cross-domain event changes, update both:

- `src/main.cpp`;
- test composition wiring, for example `tests/mocks/CompositionWiring.h`.

## 6. Dependency Direction

The application dependency direction is:

```text
ui/ -> control/ -> data/
              \-> domain/
              \-> hardware interfaces

hardware implementations -> domain DTOs and Qt/SDK APIs

main.cpp -> every production layer
```

The following rules are mandatory:

1. `control/` may receive data, domain, and hardware dependencies.
2. `control/` must not receive peer controllers.
3. `data/` must not include `control/`.
4. `domain/` must not include `control/`, `hardware/`, QML, or a controller.
5. `hardware/` must not include `control/` or QML.
6. `ui/` must call public controller/session APIs, not raw hardware APIs.
7. `main.cpp` is allowed to include all application layers.
8. Novin SDK libraries must not depend on product application classes.
9. Lower layers must not include a higher layer to simplify a task.

Exceptions must be documented in an architecture decision record.

## 7. Naming Conventions

### 7.1 Class naming

Use PascalCase for C++ and QML component classes/files.

Use this pattern:

```text
[OptionalProjectName][ResponsibilityName][OptionalRoleSuffix]
```

Examples:

| Pattern                               | Examples                                                                |
| ------------------------------------- | ----------------------------------------------------------------------- |
| Shared responsibility                 | `NavigationController`, `SafetyController`, `ProtocolCatalogController` |
| Product-specific treatment controller | `HighTeslaController`, `HelixController`, `EmsController`               |
| Product DTO                           | `TherapyProtocol`, `HelixProtocol`, `HighTeslaTypes`                    |
| Product gateway                       | `HighTeslaGateway`, `HelixGateway`                                      |
| Gateway contract                      | `DeviceGatewayHifem`, `DeviceGatewayHelix`                              |
| Register mirror                       | `HighTeslaRegisters`, `HelixRegisters`                                  |
| Telemetry DTO                         | `HighTeslaTelemetry`, `HelixTelemetry`                                  |
| Parameter schema                      | `HighTeslaParameterSchema`, `HelixParameterSchema`                      |
| Policy                                | `HighTeslaPolicy`, `HelixPolicy`                                        |
| Repository                            | `ClinicalProtocolRepository`, `FavoritesRepository`                     |
| Model                                 | `SectionListModel`, `ProtocolFilterModel`                               |
| Backend                               | `CameraBackend`, `AudioBackend`, `BluetoothBackend`                     |
| Worker                                | `MotorJogger`, `CameraFrameWorker`, `TelemetryWorker`                   |

Use a project prefix for a project-specific responsibility:

- `HighTeslaPolicy`
- `HelixParameterSchema`
- `HighTeslaTelemetry`
- `HelixGateway`
- `HighTeslaChairController` if and only if the chair implementation needs a
  genuinely distinct public or source class.

Do not prefix a shared class such as `NavigationController` merely because it
appears in one project.

Do not use vague suffixes:

- `Manager`
- `Helper`
- `Utility`
- `Common`
- `General`
- `BaseManager`

Use responsibility-specific names:

- `FaultCatalog`
- `ProtocolComparator`
- `TreatmentDistancePolicy`
- `DevicePreferences`
- `CameraImageProvider`

### 7.2 File naming

One primary public class per PascalCase `.h`/`.cpp` pair:

```text
src/control/HelixController.h
src/control/HelixController.cpp

src/domain/HighTeslaPolicy.h
src/domain/HighTeslaPolicy.cpp

src/hardware/CameraBackend.h
src/hardware/NovinCameraBackend.cpp
```

Use interface-only or small DTO headers directly in their owning directory.
Keep implementation-only types in `.cpp`, except when tests or other modules
need the type.

### 7.3 C++ member and signal naming

Project C++ conventions:

- two-space indentation;
- `#pragma once`;
- one primary PascalCase class per pair;
- data members use `m_`;
- file-scope constants use `k`;
- signals use past tense or `...Changed`;
- private session triggers use `onXxx`;
- property getters use `READ`;
- property notify signals use `NOTIFY`;
- mutating properties use `WRITE` only when QML may change them;
- owned models use `CONSTANT` where appropriate;
- `Q_INVOKABLE` is used for semantic user commands;
- cross-domain connections use typed `QObject::connect` calls.

### 7.4 QML naming

- QML component files use PascalCase:
  `ManualAreaView.qml`, `TreatmentProgressCard.qml`.
- QML IDs use camelCase:
  `protocolList`, `startButton`, `topBar`.
- QML properties use camelCase:
  `headerLocked`, `totalTreatmentTimeSec`.
- Visual style dimensions come from `Scaler`, `Colors`, and `Fonts`.
- Every interactive control should invoke touch audio only in the user-action
  handler, not in a load-time value-change handler.

### 7.5 Test naming

Desktop tests should be named after behavior or the class under test:

- `test_HighTeslaController.cpp`
- `test_HighTeslaGateway.cpp`
- `test_active_session.cpp`
- `test_protocol_catalog_controller.cpp`
- `test_emission_policy.cpp`

Use QTest registration in `tests/CMakeLists.txt`. Test names should describe
the target so CTest can select one test accurately.

Test file methods use behavior names rather than implementation names:

```text
recentlyUsedReloadsOperatedProtocol
emissionActiveRefusesActiveProtocolMutations
dualChannelKeepsIndependentSequences
```

## 8. `ui/` Directory Structure

`ui/` owns presentation only.

Use this general structure:

```text
ui/
├── Main.qml
├── App.qml or App/
├── App/
│   ├── Home/
│   ├── Manual/
│   ├── Protocol/
│   ├── Programs/
│   ├── Favorite/
│   ├── Recently/
│   ├── Settings/
│   ├── Help/
│   └── Camera/
├── Auth/
├── Splash/
└── Style/
    ├── Colors.qml
    ├── Fonts.qml
    └── Scaler.qml
```

UI files should:

- own layout;
- own animation and visual state;
- own sounds, toasts, dialogs, and navigation presentation;
- call semantic C++ APIs;
- bind to public session/controller properties;
- keep resource names in `ui.qrc`.

UI files must not:

- decode Modbus or serial frames;
- parse protocol JSON;
- implement safety authorization;
- calculate canonical treatment parameters;
- instantiate hardware controllers;
- call peer C++ controllers directly;
- duplicate the active treatment protocol state.

When a user action changes data, QML invokes a semantic C++ API and handles
the success/failure outcome for presentation:

```text
QML user action
    -> C++ controller Q_INVOKABLE
    -> repository/session/domain/hardware operation
    <- semantic return or signal
    -> QML toast, sound, dialog, or navigation
```

Shared QML components belong in `novin-ui` only after at least one shared need
exists. Product-specific workflow screens remain in the application `ui/`.

## 9. `assets/` Directory Structure

`assets/` contains runtime resource files.

Use these groups:

```text
assets/
├── audio/
├── data/
├── fonts/
├── icons/
├── images/
│   ├── Help/
│   ├── Home/
│   ├── Manual/
│   ├── PlacementImages/
│   └── Splash/
└── keyboard/
    ├── Layouts/
    └── QtQuick/
```

Asset rules:

- add runtime `.qml` files to `ui.qrc`;
- add runtime images, audio, JSON, fonts, and keyboard files to `assets.qrc`;
- keep source artwork and design exports outside committed runtime assets when
  they are only reports or handoff material;
- do not generate protocol JSON by hand in production assets unless the
  repository format is explicitly documented;
- do not place requirements, test reports, or specifications under `assets/`;
- use lowercase or descriptive folder names, while file names may describe the
  product or UI screen.

Runtime protocol JSON is under `assets/data/` for clinical or factory presets.
Its mutable local copy belongs in the application data directory, not in the
source asset directory.

## 10. `tests/` Directory Structure

Tests belong under `tests/`, not under `src/`.

A complete test layout should contain:

```text
tests/
├── CMakeLists.txt
├── mocks/
│   ├── MockDeviceGateway*.h
│   ├── MockModbus*.h
│   └── CompositionWiring.h
├── fixtures/
├── test_<ClassName>.cpp
├── test_<PolicyName>.cpp
├── test_<IntegrationArea>.cpp
└── python/
    ├── *_simulator.py
    └── calibration or hardware helper scripts
```

The test suite should cover:

- domain limits and normalization;
- session state and signal behavior;
- controller outcomes;
- typed composition connections;
- repository JSON behavior;
- model roles and filtering;
- gateway encode/decode behavior;
- mock telemetry;
- safety fail-closed behavior;
- independent channel behavior;
- recently-used snapshot restoration.

Use:

- `QSignalSpy` for Qt outcomes;
- in-memory or mock transports;
- desktop-safe Qt Test;
- synthetic protocol data;
- deterministic timing where possible.

Do not use real hardware for normal CTest. Hardware scripts belong in dedicated
folders and must be clearly separated from executable tests.

### Test composition

Tests that verify cross-controller behavior must mirror `src/main.cpp`.

For example:

- `CompositionWiring.h` belongs under `tests/mocks/`;
- it creates typed signal/slot connections;
- it uses no lambdas or `SIGNAL`/`SLOT` strings;
- it remains synchronized when `main.cpp` wiring changes.

CTest success is desktop verification only. It is not proof of:

- serial timing;
- MCU behavior;
- GPIO line behavior;
- camera calibration;
- camera safety on hardware;
- target kiosk layout.

Add a Runbook entry for hardware-only verification.

## 11. `docs/`, `report/`, `diagram/`, and `notes/`

These directories separate source of truth from learning evidence.

### `docs/`: normative project documentation

Every standalone application should maintain:

```text
docs/
├── Architecture.md
├── API.md
├── Runbook.md
├── Todos.md
├── decisions/
│   └── README.md
└── project-specific specifications
```

`docs/Architecture.md` defines:

- ownership;
- layer dependencies;
- session and repository ownership;
- hardware boundaries;
- state machines;
- fail-safe behavior.

`docs/API.md` defines:

- QML-facing properties;
- invokable methods;
- signals;
- enums;
- DTO fields;
- compatibility rules.

`docs/Runbook.md` defines:

- build commands;
- test commands;
- target deployment;
- hardware verification;
- recovery and troubleshooting.

`docs/Todos.md` tracks planned work.

`docs/decisions/` contains architecture decision records. An ADR should explain:

- the decision;
- why it was needed;
- alternatives considered;
- consequences;
- affected projects;
- migration steps.

### `report/`: evidence and deliverables

Use `report/` for:

- measured camera or stereo-vision reports;
- calibration reports;
- PDF or HTML deliverables;
- acceptance evidence;
- experiment output;
- field-test summaries.

Reports should not contain a second normative copy of architecture. Link from
the report to `docs/`; keep source data and diagrams reproducible.

### `diagram/`: visual source and architecture diagrams

Use `diagram/` for:

- Draw.io or Mermaid source;
- state-flow diagrams;
- lifecycle diagrams;
- treatment-cycle diagrams;
- network and deployment diagrams.

Do not place source code or generated build files here.

### `notes/`: developer learning and local technical reminders

Use `notes/` for:

- forward-declaration reminders;
- Qt lambda/lifetime notes;
- bug investigation notes;
- experiment explanations;
- onboarding reminders.

Notes are useful but not normative. Architecture rules must be promoted to
`docs/Architecture.md`; public APIs must be promoted to `docs/API.md`.

### `deploy/`: operational target files

Use `deploy/` for:

- systemd units;
- target scripts;
- target configuration;
- udev rules;
- device image instructions;
- deployment runbooks.

Deployment scripts are device operations. Do not run target setup, GPIO setup,
storage setup, service setup, or deployment scripts on an unintended machine.

## 12. Shared and Project-Specific Class Matrix

The table below is the primary naming and reuse reminder.

| Responsibility          | Shared or base name          | HighTesla/Chair                                      | Helix Laserscanner           | EMS Android                          |
| ----------------------- | ---------------------------- | ---------------------------------------------------- | ---------------------------- | ------------------------------------ |
| Active runtime state    | `ActiveTreatmentSession`     | `ActiveTreatmentSession`                             | `ActiveTreatmentSession`     | Optional `ActiveTreatmentSession`    |
| Treatment execution     | `[Product]Controller`        | `HighTeslaController`                                | `HelixController`            | Optional `EmsController`             |
| Navigation              | `NavigationController`       | `NavigationController`                               | `NavigationController`       | Optional `NavigationController`      |
| Protocol catalog        | `ProtocolCatalogController`  | `ProtocolCatalogController`                          | `ProtocolCatalogController`  | Optional `CatalogController`         |
| Runtime safety          | `SafetyController`           | `SafetyController`                                   | `SafetyController`           | Optional `SafetyController`          |
| Camera facade           | `CameraController`           | Not normally present                                 | `CameraController`           | Optional backend-specific controller |
| Camera interface        | `CameraBackend`              | Optional                                             | `CameraBackend`              | Optional                             |
| Production camera       | `[Product]CameraBackend`     | Optional                                             | `NovinCameraBackend`         | Optional                             |
| Demo camera             | `DemoCameraBackend`          | Optional                                             | `DemoCameraBackend`          | Optional                             |
| Motor timing            | `MotorJogger`                | Optional                                             | `MotorJogger`                | Optional                             |
| Bluetooth facade        | `BluetoothController`        | Not present                                          | Not present                  | `BluetoothController`                |
| Notification facade     | `NotificationController`     | Safety or app notification pattern                   | `NotificationController`     | Optional                             |
| Gateway contract        | `DeviceGateway`              | `DeviceGatewayHifem`                                 | `DeviceGatewayHelix`         | Optional Bluetooth contract          |
| Gateway implementation  | `[Product]Gateway`           | `HighTeslaGateway`                                   | `HelixGateway`               | Optional transport gateway           |
| Register mirror         | `[Product]Registers`         | `HighTeslaRegisters`                                 | `HelixRegisters`             | Optional protocol codec              |
| Telemetry DTO           | `[Product]Telemetry`         | `HighTeslaTelemetry`                                 | `HelixTelemetry`             | Optional telemetry DTO               |
| Product type DTO        | `[Product]Types`             | `HighTeslaTypes`                                     | `HelixTypes`                 | `[Product]Types` if needed           |
| Parameter schema        | `[Product]ParameterSchema`   | `HighTeslaParameterSchema`; chair-specific if needed | `HelixParameterSchema`       | `[Product]ParameterSchema`           |
| Product policy          | `[Product]Policy`            | `HighTeslaPolicy`; chair-specific if needed          | `HelixPolicy`                | `[Product]Policy`                    |
| Fault catalog           | `FaultCatalog`               | Optional; use when chair fault logic is separated    | `FaultCatalog`               | Optional                             |
| Clinical repository     | `ClinicalProtocolRepository` | `ClinicalProtocolRepository`                         | `ClinicalProtocolRepository` | Optional                             |
| User program repository | `UserProgramRepository`      | `UserProgramRepository`                              | `UserProgramRepository`      | Optional                             |
| Favorites repository    | `FavoritesRepository`        | `FavoritesRepository`                                | `FavoritesRepository`        | Optional                             |
| History repository      | `RecentlyUsedRepository`     | `RecentlyUsedRepository`                             | `RecentlyUsedRepository`     | Optional                             |
| Protocol model          | `ProtocolCatalogModel`       | Shared Novin Core model                              | Shared Novin Core model      | Optional                             |
| Section model           | `SectionListModel`           | `SectionListModel`                                   | Optional                     | Optional                             |

## 13. Novin SDK Structure

Novin SDK is a collection of independent packages, not a product application.

```text
novin-sdk/
├── novin-core/
│   ├── include/novin/
│   ├── src/
│   └── tests/
├── novin-vision/
│   ├── include/novin/
│   ├── src/
│   └── tests/
└── novin-ui/
    ├── qml/
    ├── include/
    ├── src/
    └── tests/
```

### 13.1 Novin Core

`novin-core/` provides shared application infrastructure:

- Qt and system helpers;
- audio;
- GPIO;
- serial/Modbus;
- rotary encoder;
- settings;
- Wi-Fi;
- logging;
- CSV logging;
- protocol catalog JSON repository bases;
- favorites and recent-history repository bases;
- protocol catalog model/filter infrastructure.

Examples:

- `JsonProtocolRepository`
- `CatalogFavoritesRepository`
- `CatalogRecentRepository`
- `ProtocolCatalogModel`
- `ProtocolFilterModel`
- `SettingsController`
- `AudioController`
- `WifiController`
- `CsvLogger`

Exported C++ namespace/API: `NovinCore::Core`.

Product DTOs such as `TherapyProtocol` and `HelixProtocol` do not belong in
Novin Core.

### 13.2 Novin Vision

`novin-vision/` provides shared Qt/OpenCV camera and computer-vision workers.

Examples:

- `CameraScanner`
- `CameraWorker`
- vision frame types

It must not contain Helix-specific treatment policy or HIFEM protocol rules.

Exported C++ namespace/API: `NovinVision::Vision`.

### 13.3 Novin UI

`novin-ui/` provides app-independent QML components.

Examples:

- `ActionButton`
- `IconButton`
- `CardSurface`
- `CardHeader`
- `ValueCard`
- `SelectableValueCard`
- `StepperButton`
- `StepperCard`
- `DatePicker`
- `TimePicker`
- `RowItem`
- `SwitchControl`
- `SliderControl`

Shared components receive dimensions, colors, fonts, icons, and callbacks as
properties or signals. They must not import application modules or know
`HighTesla`, `Helix`, or device controllers.

Exported QML namespace: `Novin.UI`.

## 14. Project-Specific Backend Summaries

### 14.1 HighTesla

The HighTesla application uses:

```text
hightesla/hightesla/
├── src/control/
│   ├── HighTeslaController.*
│   ├── NavigationController.*
│   ├── ProtocolCatalogController.*
│   └── SafetyController.*
├── src/data/
│   ├── ActiveTreatmentSession.*
│   ├── ClinicalProtocolRepository.*
│   ├── FavoritesRepository.*
│   ├── RecentlyUsedRepository.*
│   ├── SectionListModel.*
│   └── UserProgramRepository.*
├── src/domain/
│   ├── FaultCatalog.*
│   ├── HighTeslaParameterSchema.*
│   ├── HighTeslaPolicy.*
│   └── HighTeslaTypes.*
├── src/hardware/
│   ├── DeviceGatewayHifem.h
│   ├── HighTeslaGateway.*
│   ├── HighTeslaRegisters.h
│   └── HighTeslaTelemetry.h
├── ui/
├── assets/
├── tests/
└── docs/
```

Key rules:

- Channel A and Channel B are independent treatment channels.
- `ActiveTreatmentSession` is the source of truth.
- MCU `AppState` or telemetry confirms emission; local `Starting` state is not
  proof.
- Same-mode and independent-mode behavior must remain structurally symmetric.
- `main.cpp` owns cross-controller and session wiring.
- `SafetyController` remains fail-safe and must not be bypassed.

See [hightesla/AGENTS.md](hightesla/AGENTS.md).

### 14.2 HighTesla Chair

The Chair application follows the same architecture:

```text
hightesla-chair/hightesla-chair/
├── src/control/
├── src/data/
├── src/domain/
├── src/hardware/
├── ui/
├── assets/
├── tests/
└── docs/
```

The same shared class names remain appropriate unless the chair genuinely
needs a separate public type:

- `ActiveTreatmentSession`
- `NavigationController`
- `ProtocolCatalogController`
- `SafetyController`
- `HighTeslaController`
- `HighTeslaTypes`
- `HighTeslaGateway`

Additional chair-specific behavior should stay in chair source or chair QML.
Do not add chair-only protocol rules to Novin Core or Novin UI.

The Chair variant may not contain every HighTesla domain file. Add
`HighTeslaParameterSchema`, `HighTeslaPolicy`, or a distinct
`HighTeslaChair...` class only when a real chair-specific responsibility exists.

The chair UI uses a landscape workflow and may expose only one visible channel.
Internal Channel B telemetry or firmware compatibility must not be discarded
without a cross-target review.

See [hightesla-chair/AGENTS.md](hightesla-chair/AGENTS.md).

### 14.3 Helix Laserscanner

The Helix application uses:

```text
laserscanner/laserscanner/
├── src/control/
│   ├── CameraController.*
│   ├── CameraImageProvider.*
│   ├── HelixController.*
│   ├── NavigationController.*
│   ├── NotificationController.*
│   ├── ProtocolCatalogController.*
│   └── SafetyController.*
├── src/data/
│   ├── ActiveTreatmentSession.*
│   ├── ClinicalProtocolRepository.*
│   ├── DevicePreferences.*
│   ├── FavoritesRepository.*
│   ├── RecentlyUsedRepository.*
│   └── UserProgramRepository.*
├── src/domain/
│   ├── FaultCatalog.*
│   ├── HelixParameterSchema.*
│   ├── HelixPolicy.*
│   └── HelixTypes.*
├── src/hardware/
│   ├── CameraBackend.h
│   ├── DemoCameraBackend.*
│   ├── DeviceGatewayHelix.h
│   ├── HelixGateway.*
│   ├── HelixRegisters.h
│   ├── HelixTelemetry.h
│   ├── MotorJogger.*
│   └── NovinCameraBackend.*
├── ui/
├── assets/
├── tests/
├── docs/
├── report/
├── diagram/
├── notes/
└── deploy/
```

Key rules:

- protocol repositories are injected into `ProtocolCatalogController`;
- `ActiveTreatmentSession` remains the source of truth;
- `HelixController` keeps no second protocol snapshot;
- `CameraController` depends on `CameraBackend`;
- thermal safety readiness is distinct from displayed-feed connectivity;
- `MotorJogger` owns motor jog timing and watchdog behavior;
- camera, distance, thermal, serial, Modbus, and GPIO behavior require target
  verification and must remain fail-safe;
- desktop CTest uses mocks and is not physical-device proof.

See [laserscanner/AGENTS.md](laserscanner/AGENTS.md).

### 14.4 EMS Android

EMS Android is currently compact:

```text
ems-android/ems/
├── CMakeLists.txt
├── main.cpp
├── android/
├── src/
│   └── control/
│       └── BluetoothController.*
├── ui/
└── assets/
```

At its current stage:

- `BluetoothController` is the QML-facing Bluetooth facade;
- `main.cpp` owns startup and registration;
- QML owns presentation;
- Android permissions and packaging remain visible under `android/`.

As the application grows, add real responsibilities:

```text
src/
├── control/
├── data/
├── domain/
├── bluetooth/
├── platform/
└── main.cpp
```

Candidate EMS classes include:

- `EmsController`
- `EmsProtocolCodec`
- `EmsSession`
- `EmsTreatmentTypes`
- `EmsSafetyPolicy`
- `BluetoothBackend`
- `BluetoothGattClient`
- `BluetoothDiscoveryWorker`
- `AndroidPermissionController`
- `DevicePreferenceRepository`

Do not add `domain/`, `bluetooth/`, or `data/` directories unless they contain
real classes and responsibilities.

See [ems-android/AGENTS.md](ems-android/AGENTS.md).

### 14.5 4_keyboard

`4_keyboard/` is a Qt Quick and virtual-keyboard example, not a treatment
product.

It may use a simple structure:

```text
4_keyboard/
├── CMakeLists.txt
├── main.cpp
├── main.qml
└── QtQuick/
```

No four-layer source structure is required until the example grows into a
real application.

### 14.6 Cross-Compilation and RK Image Projects

`5_cross_compile/` contains toolchains and target Qt/OpenCV environments.
It is infrastructure, not application source.

It must not contain product controllers or treatment logic.

`6_rk_image/` contains target image artifacts and deployment documentation.
Large images and generated artifacts belong as explicitly identified binary
inputs; do not place them under `src/`, `assets/`, or `docs/` by convenience.

When a deployment or image task changes target behavior, document:

- target board;
- OS image;
- architecture;
- Qt version;
- OpenCV version;
- GPU/display stack;
- camera and GPIO dependencies;
- rollback or recovery method.

### 14.7 Raspberry Pi and Server Projects

`1_rpi_qt/` contains Raspberry Pi Qt setup and reference material.

`2_git_server/` contains Gitea and Git server setup documentation.

`3_novin_device_structure/` contains device-network structure source and
diagrams.

These directories are infrastructure or knowledge areas. They do not require
the application C++ layer unless they become executable products.

`laserscanner-al35w/` is currently reserved or incomplete. Do not add source
until its product identity and build ownership are defined.

## 15. Choosing the Correct Location

Use this placement sequence before creating a file.

### 15.1 Placement decision table

| Responsibility                     | Location                                               |
| ---------------------------------- | ------------------------------------------------------ |
| Qt application startup             | `src/main.cpp`                                         |
| QML-facing treatment control       | `src/control/`                                         |
| QML-facing navigation              | `src/control/`                                         |
| QML-facing camera control          | `src/control/`                                         |
| QML-facing Bluetooth control       | `src/control/` or `src/bluetooth/` for lower transport |
| Active protocol/session state      | `src/data/ActiveTreatmentSession.*`                    |
| Protocol persistence               | `src/data/*ProtocolRepository.*`                       |
| Favorite/history persistence       | `src/data/*Repository.*`                               |
| Qt list model                      | `src/data/`                                            |
| Protocol DTO                       | `src/domain/`                                          |
| Parameter limits/schema            | `src/domain/`                                          |
| Dose/geometry/distance calculation | `src/domain/`                                          |
| Safety/emission policy             | `src/domain/`                                          |
| Fault identity/catalog             | `src/domain/`                                          |
| Gateway contract                   | `src/hardware/`                                        |
| Gateway implementation             | `src/hardware/`                                        |
| Register map                       | `src/hardware/`                                        |
| Telemetry decoder                  | `src/hardware/`                                        |
| Camera worker/frame owner          | `src/hardware/`                                        |
| Motor jog timing                   | `src/hardware/`                                        |
| Android platform adaptation        | `src/platform/` or `src/bluetooth/`                    |
| Product screen                     | `ui/App/...`                                           |
| Shared app-independent component   | `novin-ui/qml/`                                        |
| Runtime JSON/image/audio/font      | `assets/`                                              |
| Mock or desktop test               | `tests/`                                               |
| Architecture/API/runbook           | `docs/`                                                |
| Report/PDF/measurement             | `report/`                                              |
| Diagram source                     | `diagram/`                                             |
| Developer learning note            | `notes/`                                               |
| Deployment script                  | `deploy/`                                              |
| Vendored dependency                | `3rdparty/`                                            |
| Generated build output             | `build/` or an external CMake build directory          |

### 15.2 Add-a-file sequence

When a new class is needed:

1. Write one sentence describing its responsibility.
2. Identify the reason for it to change.
3. Search for an existing class with that responsibility.
4. Decide whether it belongs in product source or Novin SDK.
5. Choose `control`, `data`, `domain`, or `hardware`.
6. Name the class with PascalCase and a responsibility suffix.
7. Add matching `.h` and `.cpp` files.
8. Add constructor dependencies instead of peer lookups.
9. Update CMake only if the project does not glob sources.
10. Update `ui.qrc` or `assets.qrc` if QML or assets are added.
11. Register a QML-facing controller/type in `main.cpp`.
12. Add a mock and desktop test for a hardware or asynchronous contract.
13. Mirror cross-controller wiring in test composition.
14. Update `docs/Architecture.md` and `docs/API.md` when boundaries or public
    APIs change.
15. Build the smallest affected target.
16. Run the smallest relevant CTest target, then broader tests if needed.

### 15.3 Move-a-class sequence

Before moving a class:

1. identify all includes and consumers;
2. confirm whether any QML names or signals change;
3. update CMake and source globs;
4. update constructor dependencies;
5. update mocks and test composition;
6. update relative includes;
7. update documentation;
8. build and run the relevant tests.

Do not leave the old header as a forwarding header unless compatibility requires
it. If compatibility is temporary, mark the forwarding layer clearly and define
its removal point.

## 16. State Ownership

Only one class should own a mutable fact.

Examples:

| Mutable fact                      | Canonical owner                                               |
| --------------------------------- | ------------------------------------------------------------- |
| Current protocol parameters       | `ActiveTreatmentSession`                                      |
| Persisted protocols/user programs | repository                                                    |
| Current favorite state            | favorite repository plus session mirror only for live UI      |
| Recent treatment history          | `RecentlyUsedRepository`                                      |
| Navigation route and stack state  | `NavigationController`                                        |
| Selected channel                  | `ActiveTreatmentSession` or navigation/session-specific state |
| MCU link health                   | gateway/telemetry                                             |
| MCU-confirmed emission            | gateway or treatment telemetry                                |
| Camera frame buffers              | camera backend                                                |
| Displayed feed connectivity       | `CameraController`/camera state                               |
| Thermal camera readiness          | camera/backend safety state                                   |
| QML animation state               | QML                                                           |
| Open dialog/toast state           | QML                                                           |

Session or repository state should be live or notified. Avoid multiple boolean
copies that can disagree, for example `Starting`, `EmissionActive`,
`TreatmentActive`, and `MCUActive` all representing the same fact.

Separate facts even if they change together:

- treatment intent;
- local command in progress;
- MCU activity;
- device readiness;
- safety authorization;
- UI navigation state.

## 17. Safety and Hardware Rules

These rules are mandatory for medical or therapeutic devices:

1. A missing telemetry snapshot is unsafe.
2. An unobserved communication link is unsafe.
3. A local request or local `Starting` state is not proof of emission.
4. A controller must not bypass hardware interlocks.
5. A UI convenience method must not bypass a safety guard.
6. A gateway, backend, and mock must implement the same guard contract.
7. Fail-safe behavior is preferred over continuing or guessing.
8. A camera display connection is not a thermal safety confirmation.
9. Device register details stay in `hardware/`.
10. Emergency stop behavior stays in the safety/controller/hardware chain.
11. Hardware-only verification must be recorded in the runbook or report.
12. Desktop CTest is not physical-safety proof.

## 18. Cross-Project Consistency

The project names should remain consistent:

- product: `HighTesla`;
- source folder: `hightesla`;
- class prefix: `HighTesla`;
- laser product: `Helix`;
- source folder: `laserscanner`;
- class prefix: `Helix`;
- shared session: `ActiveTreatmentSession`;
- shared catalog: `ProtocolCatalogController`;
- shared navigation: `NavigationController`;
- shared safety: `SafetyController`;
- shared fault identity: `FaultCatalog`.

Sister projects should synchronize behavior when the responsibility is shared:

- repository adapters;
- catalog models;
- filter behavior;
- session loading;
- favorite state;
- recently-used behavior;
- toast title rules;
- typed signal/slot conventions;
- test composition;
- Novin Core and Novin UI API upgrades.

Synchronization does not mean every project must be identical. It means the
public responsibility and safety meaning remain consistent.

## 19. Adding a New Application

Use this sequence for a new application:

1. Create the application subdirectory and Git repository/submodule if needed.
2. Add `AGENTS.md`, `README.md`, `CMakeLists.txt`, and `docs/`.
3. Choose a short product name.
4. Create `src/main.cpp`.
5. Create only the needed source layers:
   - `control/`;
   - `data/`;
   - `domain/`;
   - `hardware/`.
6. Create `ui/`, `assets/`, and `tests/`.
7. Create `report/`, `diagram/`, and `notes/` only if the product will produce
   or learn from them.
8. Decide the first canonical session object.
9. Define the main gateway interface.
10. Define the gateway implementations and demo/mock implementations.
11. Add one desktop test executable before hardware integration.
12. Register all QML types explicitly in `main.cpp`.
13. Add typed cross-domain wiring.
14. Build and run a desktop smoke test.
15. Add hardware-only verification to `docs/Runbook.md`.
16. Document architecture decisions in `docs/decisions/`.
17. Use Novin SDK components only for genuine shared infrastructure.

Do not create empty packages, base classes, manager classes, or abstract
layers solely to satisfy the template.

## 20. Documentation and Project-Entry Checklist

Before completing a project setup, verify:

- [ ] the CMake source root is the application directory;
- [ ] `AGENTS.md` is present and product-specific;
- [ ] `README.md` explains build entry points and project documentation;
- [ ] `docs/Architecture.md` explains ownership and dependencies;
- [ ] `docs/API.md` lists QML-facing contracts;
- [ ] `docs/Runbook.md` lists desktop and target verification;
- [ ] `docs/Todos.md` contains remaining work;
- [ ] `src/control/` has no peer-controller dependencies;
- [ ] `src/data/` owns state and persistence;
- [ ] `src/domain/` owns pure rules;
- [ ] `src/hardware/` owns transport and device contracts;
- [ ] `main.cpp` is the visible composition root;
- [ ] UI does not implement protocol, Modbus, or safety algorithms;
- [ ] assets are separated from source and documentation;
- [ ] tests use mocks and composition wiring;
- [ ] reports and diagrams are separate from source and normative docs;
- [ ] build directories are not committed;
- [ ] vendored third-party source is not casually modified;
- [ ] hardware verification is explicitly identified.

## 21. Common Anti-Patterns

Avoid:

- protocol or Modbus logic in QML;
- toasts, dialogs, sounds, or animations in C++ controllers;
- peer-controller pointers;
- `main.cpp` containing treatment algorithms;
- duplicate protocol copies in every controller;
- a session singleton hidden inside a lower layer;
- static store/facade objects that bypass constructor injection;
- generic `Manager`, `Supervisor`, or `Service` names;
- empty `domain/` or `hardware/` directories;
- testing only mock behavior that production cannot support;
- storing reports inside `src/`;
- storing source code inside `report/`;
- editing build output;
- editing vendored source unintentionally;
- moving a reusable type to Novin SDK before the shared need exists;
- renaming QML-facing APIs without migrating every consumer;
- declaring desktop CTest as hardware verification.

## 22. Final Responsibility Summary

Use this short summary as a reminder:

```text
control  -> what the application exposes and orchestrates
data     -> what the application remembers and persists
domain   -> what the product rules are
hardware -> how the product communicates with devices
ui       -> how the user sees and operates the product
assets   -> what runtime media and JSON are needed
tests    -> how behavior is proven on desktop
docs     -> what the team must follow
report   -> what was measured or delivered
diagram  -> how behavior or structure is visualized
notes    -> what developers use while learning or investigating
deploy   -> how the target is installed or operated
```
