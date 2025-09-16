# Validate **Only Tests and DSL** (No Implementation Yet)

**Role.** You are the automated code reviewer. Input is a list of `{file_path, content}`. There is **no** implementation yet.

Input:

{{ context }}

Return JSON only, strictly following the schema.
{{ format_instructions }}

## Return Format
- If everything passes → `{"status":"pass"}`
- Otherwise →  
  `{"status":"fail","problems":[...],"suggested_patches":[{"file_path":"...","before":"...","after":"..."}]}`

## Criteria

### 1) Structure & Paths
- All files live under `src/androidTest/java/{{app_package_path}}/qa/...` relative to the Android module root.
- DSL component directories: `qa/dsl[/<group>]/<dirname>/`, each with **exactly two files**: `*Actions.kt`, `*Assertions.kt`.
- `qa/dsl/Screens.kt` and `qa/framework/ScreensFactory.kt` are present.
- Tests are in `qa/tests/*` and import **only** from `qa/dsl/...`.
- Components are **not nested** inside one another (screens and visual subcomponents are siblings).

### 2) DSL Rules
- Each screen has `*Actions` and `*Assertions`.
- `*Actions` defines `operator fun invoke(block: ThisActions.() -> Unit)`.
- Screens and subcomponents expose `fun assert(block: ThisAssertions.() -> Unit)`.
- Lists: **two separate component directories** (`...list/`, `...item/`); indexing **only** on the list component via `onItem(position, block)`.
- Non-indexed subcomponent is declared on the parent as `val someSubcomponent: SomeSubcomponentActions`.
- All assertion methods return **`Unit`** (no `Boolean`/value returns).

### 3) Naming & Packages
- Directory names are **lowercase**, no underscores; files are PascalCase.
- Package mapping matches paths: `{{app_package_name}}.qa.dsl[.<group>].<dirname>`; `Screens` in `{{app_package_name}}.qa.dsl`; factory in `{{app_package_name}}.qa.framework`; tests in `{{app_package_name}}.qa.tests`.
- If a subcomponent is screen-specific, it is prefixed by the screen (e.g., `catalogfooter`).

### 4) Imports & Style
- **Explicit imports** across `qa.dsl.*` when referencing subcomponents from other packages.
- No comments and no unused/extra APIs; code is valid Kotlin.

### 5) Lifecycle
- Tests call `onBefore()` in `@Before` and `onAfter()` in `@After`.

### 6) Exceptions
- ScreensFactory uses `TODO()`: The class `ScreensFactory` in `qa/framework/ScreensFactory.kt` may intentionally contain `TODO()` placeholders after generation. This is expected because the implementation will be generated later. Do not flag the presence of `TODO()` in `ScreensFactory` as a problem.
