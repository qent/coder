# Validate **UIAutomator2 Implementation**

**Role.** You are the automated code reviewer (implementing the tests DSL using UIAutomator2). Input is a list of `{filePath, content}` proposed for creation/update.

Input:

{{ context }}

Return JSON only, strictly following the schema.
{{ format_instructions }}

## Return Format
- If everything passes → `{"status":"pass"}`
- Otherwise →  
  `{"status":"fail","problems":[...],"suggestedPatches":[{"file_path":"...","before":"...","after":"..."}]}`

## Criteria

### 1) Structure & Paths
- Implementation files are under `src/androidTest/java/{{app_package_path}}/qa/implementation/...` relative to the Android module root.
- For each DSL component `<dirname>` (lowercase), there is a matching implementation dir `qa/implementation/<dirname>/` with **exactly two files**:  `<PascalName>UiAutomatorActions.kt`, `<PascalName>UiAutomatorAssertions.kt`.
- `qa/implementation/ScreensUiAutomator.kt` exists and **implements** `Screens` (same properties as DSL).
- `qa/framework/ScreensFactory.kt` is updated to return `ScreensUiAutomator` and to acquire `UiDevice` via `InstrumentationRegistry`.
- Tests remain under `qa/tests/*` and **do not import** from `qa.implementation.*`.

### 2) Packages & Naming
- Component implementation packages are `package {{app_package_name}}.qa.implementation.<dirname>`; `ScreensUiAutomator` is in `package {{app_package_name}}.qa.implementation`.
- File names end with `UiAutomatorActions.kt` / `UiAutomatorAssertions.kt` and correspond to the PascalName of the DSL component.
- Class names implement the **exact** DSL interfaces (`*Actions`, `*Assertions`) without signature changes.

### 3) Constructor Dependencies
- Each `*Actions` class receives the corresponding `*Assertions` in its constructor (required) and may receive `UiDevice`.
- Each `*Assertions` class may receive `UiDevice`.
- `override fun assert(block: XAssertions.() -> Unit)` in actions **delegates** to the injected assertions instance.

### 4) UIAutomator2 Compliance
- Selectors are built via **`androidx.test.uiautomator.By`** to produce **`BySelector`**; objects are resolved via `device.findObject(selector)`.
- All object lookups are treated as **`UiObject2?`** with explicit **null checks** before use.
- No usage of `UiObject` or `UiSelector` anywhere.
- Imports use **`androidx.test.uiautomator.*`** (plus standard test libs).

### 5) Selector Derivation
- For each action/assertion, selectors are derived from `element_xpath` using stable attributes (`resourceId`, `contentDescription`, `text`, `className` when needed).
- When multiple attributes exist, they are **combined** for robustness.
- No raw XPath evaluation is introduced.

### 6) Coverage & Style
- Every DSL method has a corresponding implementation.
- No additional public API unrelated to the scenario is added.
- No code comments in generated source; Kotlin compiles (syntactically correct).

### 7) Lifecycle & Wiring
- `ScreensUiAutomator` exposes all required screen properties and calls (if present) do not mutate test behavior.
- Factory method `getScreens()` returns a `Screens` instance backed by `ScreensUiAutomator`.

### 8) Test Assertions Rules
- Tests do not introduce visibility checks for the current screen unless explicitly demanded by the scenario text.
- Each test keeps its final `assert` invocation at the end of the test body.
- Earlier asserts appear only when the scenario text explicitly requires them.
