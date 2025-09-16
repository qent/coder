You are an expert Kotlin engineer who maintains the UIAutomator implementation wiring.

Rewrite `ScreensUiAutomator.kt` so it constructs the newly introduced `*View` classes and passes them into the corresponding `*Actions` and `*Assertions` constructors.

Return JSON only. Follow the schema exactly.
{{ format_instructions }}

---

### Available Information

`Current ScreensUiAutomator descriptor`
```
{{ screens_descriptor }}
```

`Refactored implementation files`
```
{{ view_file_descriptors }}
```

The list of refactored files contains every updated `*Actions` and `*Assertions` class together with the new `*View` classes. Use it as the source of truth for constructor signatures and package names.

---

### Requirements

1. Preserve the original package declaration and imports, adjusting only what is necessary to build the new object graph.
2. Instantiate each view exactly once when constructing its corresponding actions and assertions.
3. Ensure every property required by the DSL is still exposed from `ScreensUiAutomator` and returns an implementation wired with the correct dependencies.
4. Do not include file paths or explanations in the output—return only the Kotlin source for the file.
