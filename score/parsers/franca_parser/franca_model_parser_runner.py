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

"""Bazel action entry point for producing a Franca model registry pickle."""

from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from score.ecu_model.model import ModelRegistry
from score.ecu_model.parsed_file_graph import ParsedFileGraph
from score.parsers.franca_parser.model.fidl.fidl_file import FIDLFileModel
from score.parsers.franca_parser.parser import FrancaParser
from score.parsers.franca_parser.transformer.file_graph_transformer import (
    FrancaFileGraphTransformer,
    normalize_design_files,
)


def main(arguments: Sequence[str] | None = None) -> None:
    argument_parser = argparse.ArgumentParser()
    argument_parser.add_argument(
        "--import-uri-prefix",
        action="append",
        default=[],
        help="URI prefix to strip; first match wins, must end with '/'.",
    )
    argument_parser.add_argument("--file-manifest", type=Path, required=True)
    argument_parser.add_argument("--output", required=True)
    argument_parser.add_argument("--json-output")
    argument_parser.add_argument("--defined", action="append", default=[])
    argument_parser.add_argument("--need-preprocessor", action="store_true")
    argument_parser.add_argument(
        "--interface-design-only",
        action="store_true",
        help="Produce a FIDL-only design pickle for datatype header generation.",
    )
    argument_parser.add_argument(
        "--interface-depl-only",
        action="store_true",
        help="Parse only deployment files using an existing FIDL design pickle.",
    )
    argument_parser.add_argument(
        "--model-pickles",
        type=Path,
        action="append",
        default=[],
        help="One existing model registry pickle required by --interface-depl-only.",
    )
    argument_parser.add_argument("--pdu_enabled", action="store_true")
    parsed_arguments = argument_parser.parse_args(arguments)

    try:
        manifest = json.loads(parsed_arguments.file_manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        argument_parser.error(f"cannot read file manifest {parsed_arguments.file_manifest}: {error}")
    if not isinstance(manifest, dict):
        argument_parser.error("file manifest must be a JSON object")

    def read_groups(name: str, required: bool) -> dict[str, list[str]]:
        if required and name not in manifest:
            argument_parser.error(f"file manifest must contain '{name}'")
        groups = manifest.get(name, {})
        if not isinstance(groups, dict) or not all(
            isinstance(prefix, str)
            and isinstance(paths, list)
            and all(isinstance(path, str) and path and not Path(path).is_absolute() for path in paths)
            for prefix, paths in groups.items()
        ):
            argument_parser.error(f"file manifest '{name}' must map prefixes to relative file-path lists")
        return {prefix: paths for prefix, paths in groups.items()}

    root_files = read_groups("srcs", required=True)
    dependency_files = read_groups("deps", required=False)

    if parsed_arguments.interface_design_only and parsed_arguments.interface_depl_only:
        argument_parser.error("--interface-design-only and --interface-depl-only cannot be used together")
    if parsed_arguments.interface_depl_only and len(parsed_arguments.model_pickles) != 1:
        argument_parser.error("--interface-depl-only requires exactly one model pickle")
    if not parsed_arguments.interface_depl_only and parsed_arguments.model_pickles:
        argument_parser.error("--model-pickles requires --interface-depl-only")
    if parsed_arguments.interface_design_only or parsed_arguments.interface_depl_only:
        if parsed_arguments.interface_design_only:
            suffixes = {".fidl"}
            mode = "--interface-design-only"
            source_type = "FIDL"
        else:
            suffixes = {".fdepl", ".cdepl"}
            mode = "--interface-depl-only"
            source_type = "FDEPL or CDEPL"
        root_files = {
            prefix: [path for path in paths if Path(path).suffix in suffixes] for prefix, paths in root_files.items()
        }
        dependency_files = {
            prefix: [path for path in paths if Path(path).suffix in suffixes]
            for prefix, paths in dependency_files.items()
        }
        root_files = {prefix: paths for prefix, paths in root_files.items() if paths}
        dependency_files = {prefix: paths for prefix, paths in dependency_files.items() if paths}
        if not any(root_files.values()):
            argument_parser.error(f"{mode} requires at least one {source_type} source")
    elif not any(root_files.values()):
        argument_parser.error("at least one source is required in the file manifest")

    ModelRegistry.elements.clear()
    design_files: dict[Path, FIDLFileModel] = {}
    if parsed_arguments.interface_depl_only:
        model_pickle = parsed_arguments.model_pickles[0]
        if not model_pickle.is_file():
            argument_parser.error(f"model pickle does not exist: {model_pickle}")
        try:
            ModelRegistry.deserialize(model_pickle.read_bytes(), validate_model=True)
        except Exception as error:
            argument_parser.error(f"cannot load model pickle {model_pickle}: {error}")
        snapshots = ModelRegistry.get_all_parsed_file_graphs()
        if not snapshots:
            argument_parser.error(
                f"model pickle {model_pickle} does not contain a parsed file graph; re-run the FIDL design parse"
            )
        for snapshot in snapshots.values():
            if not isinstance(snapshot, ParsedFileGraph):
                argument_parser.error(
                    f"model pickle {model_pickle} contains an unsupported parsed file graph: {type(snapshot).__name__}"
                )
            snapshot_design_files = {}
            for path, model in snapshot.files.items():
                if path != model.file_path:
                    argument_parser.error(
                        f"model pickle {model_pickle} has inconsistent file path {path} "
                        f"(model records {model.file_path})"
                    )
                if not isinstance(model, FIDLFileModel):
                    continue
                snapshot_design_files[path] = model
            try:
                normalized_snapshot = normalize_design_files(snapshot_design_files)
            except ValueError as error:
                argument_parser.error(f"{error} in {model_pickle}")
            snapshot.files = {
                **{path: model for path, model in snapshot.files.items() if not isinstance(model, FIDLFileModel)},
                **normalized_snapshot,
            }
            for path, model in normalized_snapshot.items():
                design_files[path] = model
        if not design_files:
            argument_parser.error(f"model pickle {model_pickle} contains no FIDL files in its parsed file graphs")

    parser = FrancaParser(
        root_files=root_files,
        dependency_files=dependency_files,
        defined=parsed_arguments.defined,
        need_preprocessor=parsed_arguments.need_preprocessor,
        import_uri_prefixes=parsed_arguments.import_uri_prefix,
        design_files=list(design_files),
        pdu_enabled=parsed_arguments.pdu_enabled,
    )
    parsed_files = parser.parse_files()
    graph = FrancaFileGraphTransformer(
        parsed_files,
        pdu_enabled=parsed_arguments.pdu_enabled,
        design_files=design_files,
        interface_design_only=parsed_arguments.interface_design_only,
    )
    graph.transform_files()
    if parsed_arguments.interface_design_only:
        graph.preserve_design()

    output_path = Path(parsed_arguments.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(ModelRegistry.serialize())
    if parsed_arguments.json_output:
        json_output_path = Path(parsed_arguments.json_output)
        json_output_path.parent.mkdir(parents=True, exist_ok=True)
        registry_json = {
            category: {
                str(element_id): element.model_dump(mode="json", serialize_as_any=True)
                for element_id, element in elements.items()
            }
            for category, elements in ModelRegistry.elements.items()
        }
        json_output_path.write_text(json.dumps(registry_json, indent=2, sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
