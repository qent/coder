from __future__ import annotations

from src.ai_agent.models import (
    DSLFiles,
    FileDescriptor,
    ImplementationFiles,
    ViewExtractionFiles,
)
from src.ai_agent.state import State


def run_combine_files_node(state: State) -> State:
    prioritized_descriptors_by_path: dict[str, tuple[int, int, FileDescriptor]] = {}
    sequence_counter = 0

    def process_group(
        descriptors: list[FileDescriptor],
        priority_rank: int,
    ) -> None:
        nonlocal sequence_counter
        for descriptor in descriptors:
            sequence_counter += 1
            prioritized_descriptors_by_path[descriptor.file_path] = (
                priority_rank,
                sequence_counter,
                descriptor,
            )

    dsl_descriptors: list[FileDescriptor] = state.get("generated_files", DSLFiles()).files
    implementation_descriptors: list[FileDescriptor] = state.get(
        "implementation_generated_files", ImplementationFiles()
    ).files
    view_extraction_descriptors: list[FileDescriptor] = state.get(
        "view_extraction_files", ViewExtractionFiles()
    ).files
    screens_ui_automator_descriptor: FileDescriptor | None = state.get(
        "screens_ui_automator_file"
    )

    process_group(dsl_descriptors, priority_rank=4)
    process_group(implementation_descriptors, priority_rank=3)
    process_group(view_extraction_descriptors, priority_rank=2)
    if screens_ui_automator_descriptor is not None:
        process_group([screens_ui_automator_descriptor], priority_rank=1)

    sorted_items = sorted(prioritized_descriptors_by_path.values(), key=lambda item: (item[0], item[1]))
    combined_descriptors = [descriptor for _, _, descriptor in sorted_items]
    all_files = DSLFiles(files=combined_descriptors)
    return {**state, "all_generated_files": all_files}
