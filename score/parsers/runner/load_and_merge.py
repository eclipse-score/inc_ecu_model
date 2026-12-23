# *******************************************************************************
# Copyright (c) 2026 Contributors to the Eclipse Foundation
#
# See the NOTICE file(s) distributed with this work for additional
# information regarding copyright ownership.
#
# This program and the accompanying materials are made available under the
# terms of the Apache License Version 2.0 which is available at
# https://www.apache.org/licenses/LICENSE-2.0
#
# SPDX-License-Identifier: Apache-2.0
# *******************************************************************************

"""Load and merge model registry pickle outputs from individual parsers."""

from collections.abc import Sequence
from pathlib import Path
from uuid import UUID

from score.ecu_model.model import ModelRegistry, RegisteredModelElement


def load_and_merge(
    registry_pickle_files: Sequence[str], validate_model: bool = False
) -> dict[str, dict[UUID, RegisteredModelElement]]:
    """Merge parser registries into the category mappings consumed by generators."""
    seen_ids: set[UUID] = set()
    merged_datatypes: dict[UUID, RegisteredModelElement] = {}
    merged_service_interfaces: dict[UUID, RegisteredModelElement] = {}
    merged_parsed_file_graphs: dict[UUID, RegisteredModelElement] = {}

    for registry_path in registry_pickle_files:
        registry_file = Path(registry_path)
        if not registry_file.is_file():
            raise RuntimeError(f"Registry pickle file missing: {registry_file}")

        try:
            ModelRegistry.deserialize(registry_file.read_bytes(), validate_model=validate_model)
            parser_datatypes = ModelRegistry.get_all_datatypes()
            parser_service_interfaces = ModelRegistry.get_all_service_interfaces()
            parser_graphs = ModelRegistry.get_all_parsed_file_graphs()
            parser_elements = {**parser_datatypes, **parser_service_interfaces, **parser_graphs}
        except Exception as error:
            raise RuntimeError(f"Failed to load registry pickle {registry_file}: {error}") from error

        duplicate_ids = seen_ids & parser_elements.keys()
        if duplicate_ids:
            duplicate_id = min(duplicate_ids, key=str)
            raise RuntimeError(f"Duplicate model element ID {duplicate_id} in {registry_file}")
        seen_ids.update(parser_elements)
        merged_datatypes.update(parser_datatypes)
        merged_service_interfaces.update(parser_service_interfaces)
        merged_parsed_file_graphs.update(parser_graphs)

    ModelRegistry.elements.clear()
    ModelRegistry.elements[ModelRegistry.Category.DATA_TYPES.value] = merged_datatypes
    ModelRegistry.elements[ModelRegistry.Category.SERVICE_INTERFACES.value] = merged_service_interfaces
    if merged_parsed_file_graphs:
        ModelRegistry.elements[ModelRegistry.Category.PARSED_FILE_GRAPHS.value] = merged_parsed_file_graphs
    return ModelRegistry.elements
