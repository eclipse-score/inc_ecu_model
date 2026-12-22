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

from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.ecu_model_builder import EcuModelBuilder
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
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
)
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer
from score.parsers.franca_parser.transformer.resolver.fdepl_resolver import (
    FDEPLResolver,
    PendingUseDefinition,
)
from score.parsers.franca_parser.transformer.resolver.fidl_datatype_resolver import (
    FIDLDataTypeResolver,
    PendingDatatypeReference,
)


class FrancaFileGraphTransformer:
    """Transform parsed Franca source files in import-first order."""

    def __init__(self, parsed_files: dict[object, ParsedFile], pdu_enabled: bool = False) -> None:
        self._parsed_files = parsed_files
        self._pdu_enabled = pdu_enabled
        self._transformed_files: dict[object, FrancaFileModel] = {}
        # Files on the current DFS path, used to stop circular imports.
        self._visiting_files: set[object] = set()
        # References deferred until all imported files have been transformed.
        self._pending_datatype_references: list[PendingDatatypeReference] = []
        self._pending_use_definitions: list[PendingUseDefinition] = []
        self._deployment_property_applier = DeploymentPropertyApplier()
        self._ecu_model_builder = EcuModelBuilder(self._deployment_property_applier)

    @property
    def transformed_files(self) -> dict[object, FrancaFileModel]:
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

        # Complete binding projection before model materialization.
        self._deployment_property_applier.apply_interface_deployments()
        self._ecu_model_builder.create_service_interfaces()

    def _process_file(self, file_path: object) -> None:
        """Transform one Franca file from parsed tree to model.

        More files might be processed recursively due to imports.

        :returns: This method returns None. However, the transformed file model is written to `self._transformed_files`.
        """
        # 1. Handle the recursive processing
        # A Franca file may import other files, which need to be processed first. The following code lines handle this
        # recursive processing.
        if file_path in self._transformed_files or file_path in self._visiting_files:
            return
        self._visiting_files.add(file_path)
        parsed_file = self._parsed_files[file_path]
        for imported_file in parsed_file.imports:
            self._process_file(imported_file.file_path)

        # 2. Process the current file
        try:
            if parsed_file.file_path.suffix == ".fidl":
                transformer = FIDLTransformer(self._transformed_files, parsed_file)
                file_model = transformer.transform_file()
                self._pending_datatype_references.extend(transformer.pending_datatype_references)
            elif parsed_file.file_path.suffix in {".fdepl", ".cdepl"} and self._pdu_enabled:
                file_model = PduCdeplFile(file_path=parsed_file.file_path, namespace=None)
                file_model.imported_files = list(parsed_file.imports)
                transformer = PduCdeplTransformer(
                    franca_file=file_model,
                    transformed_trees=self._transformed_files,
                    _deployment_property_applier=self._deployment_property_applier,
                )
                transformer.transform(parsed_file.parse_tree)
            elif parsed_file.file_path.suffix == ".cdepl":
                file_model = ComponentDeploymentModel(file_path=parsed_file.file_path, namespace=None)
                file_model.imported_files = list(parsed_file.imports)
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
                    file_model = FCDLFile(file_path=parsed_file.file_path, namespace=None)
                    transformer = FCDLTransformer(file_model)
                else:
                    file_model = FSDLFile(file_path=parsed_file.file_path, namespace=None)
                    transformer = FSDLTransformer(file_model)
                file_model.imported_files = list(parsed_file.imports)
                transformer.transformed_trees = self._transformed_files
                transformer.transform(parsed_file.parse_tree)
            else:
                raise ValueError(f"Unsupported Franca source type: {parsed_file.file_path}")
        except Exception as error:
            error.add_note(f"while transforming Franca file: {parsed_file.file_path}")
            raise
        self._transformed_files[file_path] = file_model
        self._visiting_files.remove(file_path)
