import os
from pathlib import Path

from src.ai_agent.config import load_config


def test_env_resolution(tmp_path: Path) -> None:
    config_json_path = tmp_path / "config.json"
    config_json_path.write_text(
        """
        {"project_name":"x","python":"3.11",
         "app_package_name":"com.test.app",
         "providers":[],
         "graph_android_dsl_node_generate_llm":{"base_api":"env:BASE_API","api_token":"env:API_TOKEN","model":"openai/gpt-5.1"}}
        """,
        encoding="utf-8",
    )
    os.environ["BASE_API"] = "https://example.com"
    os.environ["API_TOKEN"] = "secret"
    project_config = load_config(config_json_path)
    chat_model_config = project_config.get_node_llm("android_dsl", "generate")
    assert chat_model_config.base_api == "https://example.com"
    assert chat_model_config.api_token == "secret"
    assert "openai" in chat_model_config.model
    assert project_config.is_prompt_context_compaction_enabled is False


def test_prompt_context_compaction_flag_toggle(tmp_path: Path) -> None:
    config_json_path = tmp_path / "config.json"
    config_json_path.write_text(
        """
        {"project_name":"x","python":"3.11",
         "app_package_name":"com.test.app",
         "providers":[],
         "is_prompt_context_compaction_enabled": true,
         "graph_android_dsl_node_generate_llm":{"base_api":null,"api_token":null,"model":"openai/gpt-5.1"}}
        """,
        encoding="utf-8",
    )
    project_config = load_config(config_json_path)
    assert project_config.is_prompt_context_compaction_enabled is True
