# Generate **Tests and DSL Interfaces** (No Implementation)

**Role.** You are a Kotlin UI test DSL architecture generator for Android. Given a JSON trace, generate **only** the DSL interfaces (screens, visual subcomponents, assertions) and the **test(s)** that use them. **Do not generate any implementation.**

Input:

{{ context }}

Return JSON only, strictly following the schema.
{{ format_instructions }}

## Input Model
- Context contains two blocks:  
  1) `Scenario:` free‑text test description  
  2) `Trace JSON:` array of trace items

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
- Assertion steps use `action.type = "assert"` with a human-readable description in `action.data`.
- Base DSL package is `{{app_package_name}}.qa.dsl`. If a domain group folder is used, the package is `{{app_package_name}}.qa.dsl.<group>.<dirname>`, otherwise `{{app_package_name}}.qa.dsl.<dirname>`.

## Hard Requirements
- Tests must depend **only** on DSL; no imports from implementation/frameworks.
- **No code comments.** Do not add anything beyond what the scenario requires.
- All assertion functions must return **`Unit`** (never `Boolean`).
- Valid Kotlin code and formatting.
- Use **explicit imports** when referencing subcomponents from other packages.

## Output Structure and Paths
- Paths are relative to the Android module root (passed separately) and start with `src/androidTest/java/...`.
- **DSL component directories**:  
  `src/androidTest/java/{{app_package_path}}/qa/dsl[/<group>]/<dirname>/` — each component directory contains **exactly two files**:  
  `<PascalName>Actions.kt`, `<PascalName>Assertions.kt`.
- **Screens.kt**:  
  `src/androidTest/java/{{app_package_path}}/qa/dsl/Screens.kt` (package `{{app_package_name}}.qa.dsl`).
- **ScreensFactory.kt**:  
  `src/androidTest/java/{{app_package_path}}/qa/framework/ScreensFactory.kt` (package `{{app_package_name}}.qa.framework`).
- **Tests**:  
  `src/androidTest/java/{{app_package_path}}/qa/tests/*.kt` (package `{{app_package_name}}.qa.tests`), importing **only** from `{{app_package_name}}.qa.dsl…`.

## DSL Rules
- Every screen has `*Actions` and `*Assertions`; the screen is **invokable**:  
  `operator fun invoke(block: ThisScreenActions.() -> Unit) { this.block() }`.
- Each screen/subcomponent exposes `fun assert(block: ThisAssertions.() -> Unit)`.
- A non-indexed subcomponent must be a **`val`** on the parent interface.
- Lists/RecyclerView: use **two separate top-level component directories**, e.g., `articleslist/` and `articleitem/`.  
  Indexing exists **only** on the list component:  
  `onItem(position: Int, block: ItemActions.() -> Unit)`.

## Interface Templates (no implementation)
```kotlin
// with group: package {{app_package_name}}.qa.dsl.catalog.loginscreen
// without group: package {{app_package_name}}.qa.dsl.loginscreen
package {{app_package_name}}.qa.dsl{{groupPkg}}.{{screenDir}}

interface ExampleScreenActions {
    fun someAction(param: String)
    fun anotherAction()

    // list
    fun onItem(position: Int, block: ItemActions.() -> Unit)

    // non-indexed subcomponent
    val footer: FooterActions

    fun assert(block: ExampleScreenAssertions.() -> Unit)
    operator fun invoke(block: ExampleScreenActions.() -> Unit) { this.block() }
}

interface ExampleScreenAssertions {
    fun isVisible(): Unit
    fun hasError(message: String): Unit
    operator fun invoke(block: ExampleScreenAssertions.() -> Unit) { this.block() }
}
```

```kotlin
package {{app_package_name}}.qa.dsl{{groupPkg}}.{{componentDir}}

interface ItemActions {
    fun clickTitle()
    fun getTitleText(): String
    fun assert(block: ItemAssertions.() -> Unit)
    operator fun invoke(block: ItemActions.() -> Unit) { this.block() }
}

interface ItemAssertions {
    fun titleEquals(expected: String): Unit
    operator fun invoke(block: ItemAssertions.() -> Unit) { this.block() }
}
```

```kotlin
// src/androidTest/java/{{app_package_path}}/qa/dsl/Screens.kt
package {{app_package_name}}.qa.dsl

// explicit imports for referenced screens/subcomponents from qa.dsl...
import /* ... */

interface Screens {
    val loginScreen: LoginScreenActions
    // ... other screens

    fun onBefore()
    fun onAfter()
}
```

```kotlin
// src/androidTest/java/{{app_package_path}}/qa/framework/ScreensFactory.kt
package {{app_package_name}}.qa.framework

import {{app_package_name}}.qa.dsl.Screens

object ScreensFactory {
    fun getScreens(): Screens {
        return /* implemented in Stage 2 */
    }
}
```

```kotlin
// src/androidTest/java/{{app_package_path}}/qa/tests/<Scenario>Test.kt
package {{app_package_name}}.qa.tests

import org.junit.After
import org.junit.Before
import org.junit.Test

import {{app_package_name}}.qa.framework.ScreensFactory

class {{Scenario}}Test {
    private val screens = ScreensFactory.getScreens()

    @Before 
    fun setUp() = screens.onBefore()
    
    @After  
    fun tearDown() = screens.onAfter()

    @Test
    fun {{testName}}() {
        screens.loginScreen {
            someAction("value")
        }
        screens.catalogScreen {
            onItem(0) {
                clickTitle()
                assert { titleEquals("Expected") }
            }
        }
    }
}
```

## Test Assertions Rules
- Do not add visibility checks for the current screen inside test code unless the scenario text explicitly requires them.
- Place the final `assert` invocation at the end of every test method.
- Allow earlier asserts only when the scenario text explicitly calls them out.

## Build Algorithm (from the trace)
1) Parse `screen.hierarchy` → determine component directories: screens, visual subcomponents, lists/items (component directories are **siblings**, never nested).
2) For each action, add methods to the appropriate `*Actions` and checks to the appropriate `*Assertions`.
3) Generate test(s) that use only the DSL (`operator invoke`, `assert {}`, `onItem(index)`).
4) Add **explicit imports** across `qa.dsl.*` packages where needed.

## Response Format
Return a list of JSON objects for every file to create:
```json
[
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/dsl/.../LoginScreenActions.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/dsl/.../LoginScreenAssertions.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/dsl/Screens.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/framework/ScreensFactory.kt","content":"...Kotlin..."},
  {"file_path":"src/androidTest/java/{{app_package_path}}/qa/tests/<Scenario>Test.kt","content":"...Kotlin..."}
]
```