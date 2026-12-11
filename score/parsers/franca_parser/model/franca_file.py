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

"""Shared parser models for Franca source files."""

from dataclasses import dataclass, field
from enum import IntFlag
from pathlib import Path

from score.ecu_model.common.version import Version
from score.ecu_model.data_types.identifier import Identifier, QualifiedName, SelectableIdentifier
from score.ecu_model.parsed_file_graph import ParsedFileGraphFile


class SpecFlags(IntFlag):
    IPC_SPEC = 1 << 0
    SOMEIP_SPEC = 1 << 1
    PERSISTENCY_SPEC = 1 << 2
    DIAG_EVENT_SPEC = 1 << 3
    DIAG_JOB_SPEC = 1 << 4
    DIAG_MONITOR_SPEC = 1 << 5
    DIAG_SERVICE_SPEC = 1 << 6
    DIAG_GENERAL_SPEC = 1 << 7


@dataclass
class Annotation:
    """Raw text of a Franca annotation."""

    raw_text: str


@dataclass
class ConditionSet:
    """Named conditions attached to a Franca declaration."""

    conditions: set[str] = field(default_factory=set)


@dataclass
class FrancaModelElement:
    """Common metadata for a declaration in a Franca source model."""

    name: Identifier | QualifiedName | SelectableIdentifier
    annotations: list[Annotation] = field(default_factory=list)
    condition: ConditionSet | None = None
    version: Version | None = None
    container: object | None = None
    explicit_deployment_properties: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class ImportedNamespace:
    """Resolved Franca import and its optional namespace filter."""

    file_path: Path
    namespace: QualifiedName | None
    is_wildcard: bool = False


@dataclass
class FrancaFileModel(ParsedFileGraphFile):
    """Common transformed result for a Franca source file."""

    namespace: QualifiedName | None
    imported_files: list[ImportedNamespace] = field(default_factory=list)
