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

"""Common Lark node transformations for Franca source files."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lark import Transformer, v_args

from score.ecu_model.data_types.identifier import Identifier, QualifiedName, SelectableIdentifier
from score.parsers.franca_parser.model.franca_file import Annotation, FrancaFileModel


def franca_identifier(name: object) -> Identifier:
    """Build an identifier from a Franca token, dropping the marker that escapes reserved keywords."""
    return Identifier(str(name).replace("^", ""))


def franca_integer(value: object) -> int:
    """Parse a Franca integer token using automatic base detection."""
    return int(str(value), 0)


@dataclass
class FrancaFileTransformer(Transformer):
    """Base Lark transformer for a single Franca source file."""

    franca_file: FrancaFileModel = field(default_factory=lambda: FrancaFileModel(file_path=Path(), namespace=None))
    transformed_trees: dict = field(default_factory=dict)
    unresolved_extensions: list[Any] = field(default_factory=list)
    unresolved_type_refs_dict: dict[str, list[Any]] = field(default_factory=dict)
    unresolved_args_type_refs: dict[str, list[Any]] = field(default_factory=dict)
    unresolved_ecu_elements: list[Any] = field(default_factory=list)
    unresolved_component_extensions: list[Any] = field(default_factory=list)
    unresolved_prototypes: list[Any] = field(default_factory=list)
    unresolved_delegates: list[Any] = field(default_factory=list)
    unresolved_assemblies: list[Any] = field(default_factory=list)
    unresolved_realization_targets: list[Any] = field(default_factory=list)
    unresolved_type_refs: list[Any] = field(default_factory=list)
    unresolved_pdu_cdepl_elements: dict[str, list[Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        super().__init__()

    @staticmethod
    def transform_fqn(valid_ids: list[Identifier]) -> QualifiedName:
        return QualifiedName(tuple(valid_ids))

    transform_valid_id = staticmethod(franca_identifier)

    @staticmethod
    def transform_selector_id(valid_ids: list[Identifier]) -> SelectableIdentifier:
        return SelectableIdentifier(":".join(str(name) for name in valid_ids))

    @staticmethod
    def transform_keyword(keyword: object) -> str:
        return keyword.value

    @staticmethod
    def consume_annotations(target: Any, elem: Any) -> bool:
        if isinstance(elem, list) and all(isinstance(item, Annotation) for item in elem):
            target.annotations.extend(elem)
            return True
        return False

    @staticmethod
    def f_annotation_block(toks: list[Any]) -> list[Annotation]:
        return list(toks)

    @staticmethod
    @v_args(inline=True)
    def f_annotation(raw_text: Any) -> Annotation:
        return Annotation(re.sub(r"\s+", " ", raw_text.value).strip())

    @staticmethod
    def fi_fqn(names: list[Identifier]) -> QualifiedName:
        """Build a Franca fully qualified name."""
        return QualifiedName(tuple(names))

    @staticmethod
    @v_args(inline=True)
    def f_valid_id(name: object) -> Identifier:
        """Build a validated Franca identifier."""
        return franca_identifier(name)

    @staticmethod
    @v_args(inline=True)
    def fi_keyword(keyword: object) -> None:
        """Reject escaped keywords separated from their escape marker."""
        raise ValueError(f"Escaped keyword '{keyword}' must immediately follow '^' without whitespace or comments")

    fd_keyword = fi_keyword
    franca_fidl__fi_keyword = fi_keyword
