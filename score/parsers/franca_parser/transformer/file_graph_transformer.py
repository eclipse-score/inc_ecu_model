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

"""Import-first transformation over a graph of parsed Franca source files."""

import os
from pathlib import Path

from score.ecu_model.data_types.enum import EnumDataType
from score.ecu_model.parsed_file_graph import ParsedFileGraph
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.ecu_model_builder import EcuModelBuilder
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fidl.fidl_file import FIDLFileModel
from score.parsers.franca_parser.model.franca_file import (
    FrancaFileModel,
)
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.parsed_file import ParsedFile
from score.parsers.franca_parser.transformer.cdepl_transformer import CDEPLTransformer
from score.parsers.franca_parser.transformer.fcdl_transformer import FCDLTransformer
from score.parsers.franca_parser.transformer.fdepl_transformer import (
    FDEPLTransformer,
)
from score.parsers.franca_parser.transformer.fidl_transformer import (
    FIDLTransformer,
    infer_design_enum_backing_type,
)
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer
from score.parsers.franca_parser.transformer.resolver.cdepl_helpers import resolve_unresolved_pdu_cdepl_elements
from score.parsers.franca_parser.transformer.resolver.fdepl_resolver import (
    FDEPLResolver,
    PendingUseDefinition,
)
from score.parsers.franca_parser.transformer.resolver.fidl_datatype_resolver import (
    FIDLDataTypeResolver,
    PendingDatatypeReference,
)


def normalize_design_files(design_files: dict[Path, FIDLFileModel]) -> dict[Path, FIDLFileModel]:
    """Index preloaded design models by repository-relative identity, keeping the first match."""
    normalized: dict[Path, FIDLFileModel] = {}
    for path, model in design_files.items():
        identity = Path(os.path.normpath(model.file_path))
        if identity.is_absolute():
            raise ValueError(f"FIDL design path must be relative to its repository root: {identity}")
        if identity == Path(".") or identity.parts[0] == "..":
            raise ValueError(f"FIDL design path must stay within its repository root: {identity}")
        if identity.parts[0] in {"bazel-bin", "bazel-out", "external"}:
            raise ValueError(f"FIDL design path contains a Bazel path prefix: {identity}")
        if identity in normalized:
            continue
        model.file_path = identity
        normalized[identity] = model
    return normalized


class FrancaFileGraphTransformer:
    """Transform parsed Franca source files in import-first order."""

    def __init__(
        self,
        parsed_files: dict[Path, ParsedFile],
        pdu_enabled: bool = False,
        design_files: dict[Path, FIDLFileModel] | None = None,
        *,
        interface_design_only: bool = False,
    ) -> None:
        self._parsed_files = parsed_files
        self._pdu_enabled = pdu_enabled
        self._transformed_files: dict[Path, FrancaFileModel] = {}
        self._transformed_files.update(normalize_design_files(design_files or {}))
        self._interface_design_only = interface_design_only
        # Files on the current DFS path, used to stop circular imports.
        self._visiting_files: set[Path] = set()
        # References deferred until all imported files have been transformed.
        self._pending_datatype_references: list[PendingDatatypeReference] = []
        self._pending_design_enums: list[EnumDataType] = []
        self._pending_use_definitions: list[PendingUseDefinition] = []
        self._unresolved_pdu_cdepl_elements: dict[Path, dict[str, list[object]]] = {}
        self._deployment_property_applier = DeploymentPropertyApplier()
        self._ecu_model_builder = EcuModelBuilder(self._deployment_property_applier)

    @property
    def transformed_files(self) -> dict[Path, FrancaFileModel]:
        """Return transformed file models indexed by source path."""
        return self._transformed_files

    def transform_files(self) -> None:
        """Transform all the Franca files, resolve deferred references, and validate interfaces. Entry point of this
        class."""
        # Transform parsed trees to models
        for file_path in self._parsed_files:
            self._process_file(file_path)

        # Resolve deferred references
        if self._pending_datatype_references:
            resolver = FIDLDataTypeResolver(self._transformed_files)
            resolver.resolve_pending_imports(self._pending_datatype_references)
        if self._pending_use_definitions:
            resolver = FDEPLResolver(self._transformed_files)
            resolver.resolve_pending_use_definitions(self._pending_use_definitions)
        if self._unresolved_pdu_cdepl_elements:
            resolve_unresolved_pdu_cdepl_elements(self._unresolved_pdu_cdepl_elements, self._transformed_files)

        for enum in self._pending_design_enums:
            if not infer_design_enum_backing_type(enum):
                raise ValueError(f"Unresolved enum inheritance: {enum.fully_qualified_name}")

        # Complete binding projection before model materialization.
        self._deployment_property_applier.apply_interface_deployments()
        self._ecu_model_builder.create_ecus(self._transformed_files)
        self._ecu_model_builder.create_service_interfaces()

    def preserve_design(self) -> None:
        """Retain the validated FIDL graph alongside its registered datatypes."""
        ParsedFileGraph(files=dict(self._transformed_files))

    def _process_file(self, file_path: Path) -> None:
        """Transform one Franca file from parsed tree to model.

        More files might be processed recursively due to imports.

        :returns: This method returns None. However, the transformed file model is written to `self._transformed_files`.
        """
        # 1. Handle the recursive processing
        # A Franca file may import other files, which need to be processed first. The following code lines handle this
        # recursive processing.
        if file_path in self._transformed_files:
            return
        parsed_file = self._parsed_files.get(file_path)
        if parsed_file is None:
            raise KeyError(f"Parsed Franca file is missing from the source graph: {file_path}")
        identity = parsed_file.file_path
        if identity in self._transformed_files or identity in self._visiting_files:
            return
        self._visiting_files.add(identity)
        imported_files = []
        for imported_file in parsed_file.imports:
            imported_identity = imported_file.file_path
            imported_files.append(
                type(imported_file)(
                    file_path=imported_identity,
                    namespace=imported_file.namespace,
                    is_wildcard=imported_file.is_wildcard,
                )
            )
            if imported_identity in self._transformed_files:
                continue
            self._process_file(imported_identity)
        parsed_file.imports = imported_files

        # 2. Process the current file
        try:
            if parsed_file.file_path.suffix == ".fidl":
                transformer = FIDLTransformer(
                    self._transformed_files,
                    parsed_file,
                    design_only=self._interface_design_only,
                )
                file_model = transformer.transform_file()
                self._pending_datatype_references.extend(transformer.pending_datatype_references)
                self._pending_design_enums.extend(transformer.pending_design_enums)
            elif parsed_file.file_path.suffix in {".fdepl", ".cdepl"} and self._pdu_enabled:
                file_model = PduCdeplFile(file_path=identity, namespace=None)
                file_model.imported_files = imported_files
                transformer = PduCdeplTransformer(
                    franca_file=file_model,
                    transformed_trees=self._transformed_files,
                    _deployment_property_applier=self._deployment_property_applier,
                )
                transformer.transform(parsed_file.parse_tree)
                self._unresolved_pdu_cdepl_elements[identity] = transformer.unresolved_pdu_cdepl_elements
            elif parsed_file.file_path.suffix == ".cdepl":
                file_model = ComponentDeploymentModel(file_path=identity, namespace=None)
                file_model.imported_files = imported_files
                transformer = CDEPLTransformer(
                    franca_file=file_model,
                    transformed_trees=self._transformed_files,
                    _deployment_property_applier=self._deployment_property_applier,
                )
                file_model = transformer.transform(parsed_file.parse_tree)
                self._pending_use_definitions.extend(transformer.pending_use_definitions)
            elif parsed_file.file_path.suffix == ".fdepl":
                transformer = FDEPLTransformer(
                    self._transformed_files,
                    parsed_file,
                    self._deployment_property_applier,
                )
                file_model = transformer.transform_file()
                self._pending_use_definitions.extend(transformer.pending_use_definitions)
            elif parsed_file.file_path.suffix in {".fcdl", ".fsdl"}:
                if parsed_file.file_path.suffix == ".fcdl":
                    file_model = FCDLFile(file_path=identity, namespace=None)
                    transformer = FCDLTransformer(file_model)
                else:
                    file_model = FSDLFile(file_path=identity, namespace=None)
                    transformer = FSDLTransformer(file_model)
                file_model.imported_files = imported_files
                transformer.transformed_trees = self._transformed_files
                transformer.transform(parsed_file.parse_tree)
            else:
                raise ValueError(f"Unsupported Franca source type: {parsed_file.file_path}")
        except Exception as error:
            error.add_note(f"while transforming Franca file: {parsed_file.file_path}")
            raise
        file_model.file_path = identity
        self._transformed_files[identity] = file_model
        self._visiting_files.remove(identity)
