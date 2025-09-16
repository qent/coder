import json

from src.ai_agent.config import ProjectConfig
from src.ai_agent.json_serialization import serialize_json_content


def _create_project_config(is_enabled: bool) -> ProjectConfig:
    return ProjectConfig(
        project_name="example",
        python="3.11",
        providers=[],
        app_package_name="com.test.app",
        raw={"app_package_name": "com.test.app"},
        is_prompt_context_compaction_enabled=is_enabled,
    )


def test_serialize_json_content_with_pretty_formatting() -> None:
    payload = {"alpha": 1, "beta": ["two", 3]}
    project_config = _create_project_config(is_enabled=False)
    expected = json.dumps(payload, ensure_ascii=False, indent=2)
    assert serialize_json_content(payload, project_config) == expected


def test_serialize_json_content_with_compaction() -> None:
    payload = {"alpha": 1, "beta": ["two", 3]}
    project_config = _create_project_config(is_enabled=True)
    expected = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    assert serialize_json_content(payload, project_config) == expected
