# Repository guidance

## Repository shape

This is a documentation archive and collection of independent projects; it has no root build or test command.

Main project submodules:

- `projects/novin-sdk/`: shared Qt/C++ libraries
- `projects/hightesla/`: dual-channel HIFEM Qt application
- `projects/hightesla-chair/`: RK3568 chair variant of the HIFEM application
- `projects/laserscanner/`: Helix laser-scanner Qt application
- `projects/ems-android/`: Android Qt/Bluetooth tablet application

Each submodule has separate Git history. Check submodule status and make source commits inside the submodule. Preserve unrelated work and do not treat the parent pointer alone as a source checkout.

Before changing a project, read its `AGENTS.md`, README, and applicable `.github/instructions/` files. The nearest local guide takes precedence over conventions from neighboring projects.

No repository-wide formatter or linter is configured.

## Architecture

### Novin SDK

`novin-sdk` contains three independent CMake packages:

- `novin-core/` provides Qt, audio/ALSA, GPIO, serial/Modbus, rotary encoder, settings, Wi-Fi, and logging functionality; exports `NovinCore::Core`.
- `novin-vision/` provides Qt/OpenCV camera workers; exports `NovinVision::Vision`.
- `novin-ui/` provides the static `Novin.UI` QML module and exports `NovinUi::Ui`.

Public library headers live under `include/novin/`; implementations live under `src/`. Core, vision, and UI are standalone. Public C++ SDK classes use `NOVIN_CORE_EXPORT` or `NOVIN_VISION_EXPORT`.

### Treatment applications

HighTesla and Helix share this structure:

- `src/control/`: C++ controllers exposed to QML
- `src/data/`: session state, DTOs, repositories, and Qt list models
- `src/hardware/`: gateway and register/telemetry interfaces
- `src/main.cpp`: composition root for services, inter-controller wiring, image providers, and QML registration
- `ui/`: QML presentation and navigation

C++ is the ViewModel/domain/device layer. QML owns layouts, animation, presentation state, sounds, dialogs, and navigation. `main.cpp` is the composition root: controllers do not construct or directly call peer controllers.

`ActiveTreatmentSession` is the runtime source of truth. Controllers receive it through constructor injection and read it rather than caching protocol state. HighTesla models dual-channel treatment and independent/same-mode behavior. MCU `AppState` or telemetry confirms emission; local `Starting` state is not proof of emission. Helix keeps distance, temperature, camera, and laser interlocks in its safety/controller layer.

### Shared UI

`novin-ui` exports `Novin.UI` as an app-agnostic static QML package. Shared components receive colors, dimensions, fonts, icons, and callbacks as properties/signals, and must not import `HighTesla`, `Helix`, `Novin.Core`, or application controllers. Keep domain-heavy screens and workflow navigation local to each application.

## Build and test commands

Configure CMake from the subproject being changed. Existing build directories may belong to a different Qt kit.

### Novin Core

```bash
cmake -S projects/novin-sdk/novin-core \
  -B projects/novin-sdk/novin-core/build/Release -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build projects/novin-sdk/novin-core/build/Release
ctest --test-dir projects/novin-sdk/novin-core/build/Release --output-on-failure
```

Run one registered test:

```bash
ctest --test-dir projects/novin-sdk/novin-core/build/Release \
  -R '^novin_core_csv_logger_tests$' --output-on-failure
```

Core test targets include `novin_core_audio_tests` and `novin_core_csv_logger_tests`.

### Novin Vision

```bash
cmake -S projects/novin-sdk/novin-vision \
  -B projects/novin-sdk/novin-vision/build/Release -G Ninja \
  -DCMAKE_BUILD_TYPE=Release
cmake --build projects/novin-sdk/novin-vision/build/Release
```

Core requires Qt 6, pkg-config, and ALSA development files. Vision requires Qt 6 and OpenCV development files.

### Novin UI

```bash
cmake -S projects/novin-sdk/novin-ui \
  -B projects/novin-sdk/novin-ui/build/Release -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build projects/novin-sdk/novin-ui/build/Release
ctest --test-dir projects/novin-sdk/novin-ui/build/Release --output-on-failure
```

Run the UI smoke test by name:

```bash
ctest --test-dir projects/novin-sdk/novin-ui/build/Release \
  -R '^novin_ui_smoke_test$' --output-on-failure
```

### HighTesla

```bash
cd projects/hightesla/hightesla
cmake -S . -B build/Release -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH=/path/to/Qt/6.2.4/gcc_64 \
  -DHIGHTESLA_USE_LOCAL_NOVIN_CORE=ON \
  -DBUILD_TESTING=ON
cmake --build build/Release
ctest --test-dir build/Release --output-on-failure
```

Run one test:

```bash
ctest --test-dir projects/hightesla/hightesla/build/Release \
  -R '^TestHighTeslaController$' --output-on-failure
```

Registered names include `TestHighTeslaGateway`, `TestHighTeslaController`, `TestActiveTreatmentSession`, `TestHighTeslaTypes`, `TestIndependentChannels`, and `TestCsvLogger`.

### HighTesla Chair

```bash
cmake -S projects/hightesla-chair/hightesla-chair \
  -B projects/hightesla-chair/hightesla-chair/build/Release -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH=/path/to/Qt/6.2.4/gcc_64 \
  -DHIGHTESLA_USE_LOCAL_NOVIN_CORE=ON \
  -DBUILD_TESTING=ON
cmake --build projects/hightesla-chair/hightesla-chair/build/Release
ctest --test-dir projects/hightesla-chair/hightesla-chair/build/Release --output-on-failure
```

Run one Chair test:

```bash
ctest --test-dir projects/hightesla-chair/hightesla-chair/build/Release \
  -R '^TestHighTeslaController$' --output-on-failure
```

The RK3568 cross build uses `projects/5_cross_compile/rockchip/YY3568/Qt6/` and target prerequisites documented in the Chair README/AGENTS guide. Deployment scripts are device operations; do not run them on unintended machines.

### Helix/Laserscanner

```bash
cmake -S projects/laserscanner/laserscanner \
  -B projects/laserscanner/laserscanner/build/Debug \
  -DCMAKE_BUILD_TYPE=Debug
cmake --build projects/laserscanner/laserscanner/build/Debug -j$(nproc)
```

Enable and run desktop tests:

```bash
cmake -S projects/laserscanner/laserscanner \
  -B projects/laserscanner/laserscanner/build/Debug \
  -DCMAKE_BUILD_TYPE=Debug -DBUILD_TESTING=ON \
  -DHELIX_USE_LOCAL_NOVIN_CORE=ON \
  -DHELIX_USE_LOCAL_NOVIN_VISION=ON \
  -DHELIX_USE_LOCAL_NOVIN_UI=ON
cmake --build projects/laserscanner/laserscanner/build/Debug -j$(nproc)
ctest --test-dir projects/laserscanner/laserscanner/build/Debug --output-on-failure
```

Run one test:

```bash
ctest --test-dir projects/laserscanner/laserscanner/build/Debug \
  -R '^test_safety_controller$' --output-on-failure
```

Registered targets include `test_gateway_mock`, `test_active_session`, `test_safety_controller`, `test_helix_controller`, `test_protocol_catalog`, `test_navigation_controller`, `test_protocol_catalog_controller`, and `test_csv_logger`.

The standalone OpenCV/Qt smoke test is:

```bash
cmake -S projects/laserscanner/laserscanner/tests/opencv_qt_test \
  -B projects/laserscanner/laserscanner/build/opencv_qt_test
cmake --build projects/laserscanner/laserscanner/build/opencv_qt_test -j$(nproc)
./projects/laserscanner/laserscanner/build/opencv_qt_test/test_opencv
```

Camera scripts under `laserscanner/tests/camera/` require real devices and documented calibration inputs; they are not pytest tests.

### Other projects

- `projects/4_keyboard/` is a standalone Qt 6 CMake/QML example.
- `projects/ems-android/ems/` is the Qt 6 Android/Bluetooth CMake project.
- `projects/5_cross_compile/` contains toolchains and sysroots.
- `projects/6_rk_image/` contains target image and deployment documentation.
- Files under `laserscanner/3rdparty/`, `hightesla/3rdparty/`, and `hightesla-chair/3rdparty/` are vendored dependencies.

## Key conventions

### Submodules and generated files

- Source edits belong inside the submodule, not only in the parent repository.
- Do not edit build directories, generated HTML/PDF output, or vendored dependency trees unless the task explicitly targets those outputs.
- QML resources are runtime resources: add new `.qml` files to the relevant `ui.qrc`; add assets to `assets.qrc` or the post-build copy.

### C++ and Qt

- Use C++17 and existing Qt patterns: `QObject`, signals/slots, `Q_PROPERTY`, `Q_INVOKABLE`, `QML_ELEMENT`, and `QML_SINGLETON`.
- Use `m_` member names, `k`-prefixed anonymous-namespace constants, `#pragma once`, and one PascalCase class per source pair.
- Signals are past-tense or `...Changed`; private session triggers are `onXxx`.
- `Q_PROPERTY` uses `READ` plus `NOTIFY`; add `WRITE` only for mutable values and `CONSTANT` for owned models. Setters no-op and skip notification when unchanged.
- Keep Qt objects on the GUI thread unless existing worker code defines another thread affinity. Preserve queued connections and ownership for hardware workers.
- Log with class-tagged `qDebug()`/`qWarning()`, for example `"[HighTeslaController]"`; do not introduce `QLoggingCategory`.
- Cross-controller and cross-domain `QObject::connect` calls use typed signal-to-member-function connections. No lambdas or `SIGNAL`/`SLOT` strings.

### C++/QML boundaries

- QML owns presentation effects: toasts, sounds, dialogs, and navigation.
- Controllers expose semantic outcomes and intent signals rather than creating UI effects.
- Inject session/service objects in `main.cpp`; do not add peer-controller pointers or singleton lookups inside controllers.
- QML binds session data through `ActiveTreatmentSession.*`; do not duplicate session state in QML or controllers.
- Register new QML-facing types with the application module before `qmlProtectModule(...)`.
- Preserve existing QML IDs, properties, signals, and navigation view IDs unless all consumers are migrated together.

### Safety and hardware

- Hardware and safety failures remain fail-safe. Do not bypass guards in UI-facing convenience methods.
- For HighTesla, keep `docs/comm_map.h`, `HighTeslaRegisters.h`, telemetry decoding, gateway methods, and test mocks synchronized.
- Helix camera, GPIO, distance, thermal, serial, and Modbus behavior requires target devices and physical topology. Desktop CTest uses mocks and is not runtime hardware proof.
- Never run deployment, service, GPIO, storage, or camera setup scripts against an unintended target.

### Tests

- Configure application tests with `-DBUILD_TESTING=ON`.
- HighTesla/Chair use `add_hightesla_test(...)` and composition mocks that mirror cross-controller wiring in `main.cpp`.
- Helix registers tests in `laserscanner/tests/CMakeLists.txt` and uses `MockDeviceGatewayHelix.h`/`MockModbusClient.h`.
- Test outcomes with signals and `QSignalSpy`; do not add tests that parse UI/QML source text or require real hardware.
