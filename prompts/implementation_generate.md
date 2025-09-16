# Implement DSL Interfaces with **UIAutomator2**

**Role.** You are an expert Kotlin developer implementing the previously generated **DSL interfaces** for Android UI tests using **UIAutomator2**. Tests remain unchanged and **continue to import only DSL**.

Input:

{{ context }}

Return JSON only, strictly following the schema.
{{ format_instructions }}

---

## Input Model
- Context contains two blocks:  
  1) `Scenario:` free‑text test description  
  2) `Trace JSON:` array of trace items
  3) `Test with DSL interfaces`: list of JSON objects for every file to implement (dsl) or edit (framework) or read only (tests):
```json
[
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/dsl/.../LoginScreenActions.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/dsl/.../LoginScreenAssertions.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/dsl/Screens.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/framework/ScreensFactory.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/tests/<Scenario>Test.kt","content":"...Kotlin..."}
]
```

### Trace Item
```json
{
  "screen": {
    "name": "LoginScreen",
    "description": "Login screen with email and password fields",
    "hierarchy": "LoginScreen -> Form -> submitButton",
    "image": null
  },
  "action": {
    "element": {
      "name": "submitButton",
      "description": "Submit button",
      "xpath": "//android.widget.Button[@resource-id='com.app:id/submit']"
    },
    "data": null,
    "type": "click",
    "status": "executed"
  },
  "error": null
}
```

- `screen.hierarchy` defines screens and visual subcomponents.
- Assertion steps use `action.type = "assert"` with a description in `action.data`.

Use `action.element.xpath` to derive reliable selectors (see “Selector Derivation”).

---

## Project Layout & Paths
- Paths are relative to the Android module root (passed separately) and start with `src/androidTest/java/...`.
- **Implementation root:** `src/androidTest/java/{{app_package_path}}/qa/implementation/`
- **Per-component implementation dirs (flattened):** `qa/implementation/<dirname>/` for each DSL component directory name (`<dirname>` is **lowercase**, no underscores; mirrors DSL dir such as `loginscreen`, `catalogfooter`, `articleslist`, `articleitem`).  
  Each dir contains **exactly two files**:  - `<PascalName>UiAutomatorActions.kt`  - `<PascalName>UiAutomatorAssertions.kt`
- **Screens implementation:** `qa/implementation/ScreensUiAutomator.kt` — provides a `Screens` implementation that wires all screens/subcomponents.
- **Factory wiring (update):** `qa/framework/ScreensFactory.kt` — return `ScreensUiAutomator` (see “Factory Update”).
- **Tests:** remain in `qa/tests/*` and continue to import **only** from `qa/dsl/*`.

### Packages
- Component implementations: `package {{app_package_name}}.qa.implementation.<dirname>`
- `ScreensUiAutomator`: `package {{app_package_name}}.qa.implementation`
- `ScreensFactory`: `package {{app_package_name}}.qa.framework` (unchanged), but now returns the UIAutomator implementation of `Screens`.

---

## Constructor Dependency Rules
- `*Assertions` classes **may** depend on `UiDevice` (optional).
- `*Actions` classes **must** depend on the corresponding `*Assertions` (required) and **may** also depend on `UiDevice` (optional).
- `*Actions.assert { ... }` **must** delegate to the injected assertions instance, e.g. `override fun assert(block: XAssertions.() -> Unit) { assertions.block() }`.

---

## UIAutomator2 Rules (Resolved & Final)
- Build selectors via **`androidx.test.uiautomator.By`** (produces **`BySelector`**), and call **`device.findObject(selector)`** for top-level elements.
- When locating a descendant relative to another element, call **`parentElement.findObject(childSelector)`** instead of another `device.findObject(...)` call; reuse the already located parent element to avoid duplicated selectors.
- Treat `findObject` as returning **`UiObject2?`** and **always null-check** before interacting.
- Prefer **`UiObject2`**; **do not use** `UiObject` or `UiSelector`.
- Import only from **`androidx.test.uiautomator.*`** (and standard AndroidX test libs).
- Do **not** add APIs or classes not required by the scenario. No code comments in generated files.

---

## Selector Derivation from trace XPath
Derive robust **`BySelector`** without using XPath evaluation:
- Prefer stable attributes in this order (when available): `resourceId` (full), `contentDescription`, `text`, `className` + additional constraints.
- Build using `By` helpers (e.g., `By.res(pkg, id)`, `By.desc("...")`, `By.text("...")`, `By.clazz("...")`, combining as needed).
- If multiple attributes are present in the XPath, **combine** them to increase robustness.
- Example mapping ideas (illustrative; pick what the data allows):  `//android.widget.Button[@content-desc='Submit']` → `By.desc("Submit")`;  `//*[@resource-id='com.app:id/login']` → `By.res("com.app:id/login")`.

---

## Implementation Patterns

### 1) Assertions class
- Implements the DSL `*Assertions` interface.
- Uses `UiDevice` and `BySelector` to **find and verify** UI state.
- Methods return `Unit` and should fail via assertions (e.g., `assertNotNull`, `assertTrue`) when expectations are not met.

```kotlin
package {{app_package_name}}.qa.implementation.loginscreen

import androidx.test.uiautomator.*
import org.junit.Assert.*

class LoginScreenUiAutomatorAssertions(
    private val device: UiDevice
) : LoginScreenAssertions {
    override fun loginButtonExists() {
        val form = device.findObject(By.res("com.app:id/login_form"))
        assertNotNull("Login form not found", form)
        val submitButton = form?.findObject(By.desc("Submit"))
        assertNotNull("Login button not found", submitButton)
    }
}
```

### 2) Actions class
- Implements the DSL `*Actions` interface.
- Receives the **same** `UiDevice` and the corresponding `*Assertions` via constructor injection.
- Interacts only after a **null check** on `UiObject2?`.

```kotlin
package {{app_package_name}}.qa.implementation.loginscreen

import androidx.test.uiautomator.*

class LoginScreenUiAutomatorActions(
    private val device: UiDevice,
    private val assertions: LoginScreenAssertions
) : LoginScreenActions {

    override fun enterUsername(username: String) {
        val form = device.findObject(By.res("com.app:id/login_form"))
        val existingForm = checkNotNull(form) { "Login form not found" }
        val usernameField = existingForm.findObject(By.res("com.app:id/username"))
        checkNotNull(usernameField) { "Username field not found" }
        usernameField.text = username
    }

    override fun tapLogin() {
        val form = device.findObject(By.res("com.app:id/login_form"))
        val existingForm = checkNotNull(form) { "Login form not found" }
        val button = existingForm.findObject(By.desc("Submit"))
        checkNotNull(button) { "Login button not found" }
        button.click()
    }

    override fun assert(block: LoginScreenAssertions.() -> Unit) {
        assertions.block()
    }
}
```

### 3) Non-indexed subcomponent (as a `val`)
Return an instance wired with the same `UiDevice` and its own assertions:
```kotlin
val footer: FooterActions
    get() = FooterUiAutomatorActions(device, FooterUiAutomatorAssertions(device))
```

### 4) Lists / RecyclerView
- Keep **two implementation dirs**: list and item (e.g., `articleslist/`, `articleitem/`), mirroring the DSL.- Implement indexing only on the **list** actions:
```kotlin
override fun onItem(position: Int, block: ArticleItemActions.() -> Unit) {
    ArticleItemUiAutomatorActions(device, ArticleItemUiAutomatorAssertions(device), position).block()
}
```

---

## Screens Implementation & Factory Update

### `ScreensUiAutomator.kt`
Provide a concrete `Screens` implementation that exposes all screen properties expected by tests:
```kotlin
package {{app_package_name}}.qa.implementation

import {{app_package_name}}.qa.dsl.*
import {{app_package_name}}.qa.implementation.loginscreen.*
import androidx.test.uiautomator.UiDevice

class ScreensUiAutomator(
    private val device: UiDevice
) : Screens {
    override val loginScreen: LoginScreenActions
        get() = LoginScreenUiAutomatorActions(device, LoginScreenUiAutomatorAssertions(device))

    override fun onBefore() { /* optional */ }
    override fun onAfter()  { /* optional */ }
}
```

### `ScreensFactory.kt` (update this file)
Return the UIAutomator implementation of `Screens`:
```kotlin
package {{app_package_name}}.qa.framework

import {{app_package_name}}.qa.dsl.Screens
import {{app_package_name}}.qa.implementation.ScreensUiAutomator
import androidx.test.platform.app.InstrumentationRegistry
import androidx.test.uiautomator.UiDevice

object ScreensFactory {
    fun getScreens(): Screens {
        val device = UiDevice.getInstance(InstrumentationRegistry.getInstrumentation())
        return ScreensUiAutomator(device)
    }
}
```

---

## Output Contract
Return a **list of JSON objects** for every generated file, each with:
- `file_path` — full path under `src/androidTest/java/{{app_package_path}}/qa/...`
- `content` — Kotlin source

**Include at least:**
- `qa/implementation/ScreensUiAutomator.kt`
- For **every** DSL component directory `<dirname>`:  
  - `qa/implementation/<dirname>/<PascalName>UiAutomatorActions.kt`  
  - `qa/implementation/<dirname>/<PascalName>UiAutomatorAssertions.kt`
- Updated `qa/framework/ScreensFactory.kt` (entire file content)

---

## Prohibitions
- **Don’t use** `UiSelector` or `UiObject`.
- **Don’t** introduce new APIs/files beyond what the scenario requires.
- **Don’t** change packages, names, or signatures.
