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

"""Shared state and common nodes for Franca format transformers."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from lark import v_args

from score.ecu_model.data_types.identifier import QualifiedName, SelectableIdentifier
from score.parsers.franca_parser.model.franca_file import Annotation, FrancaFileModel
from score.parsers.franca_parser.transformer.base_transformer import (
    FrancaFileTransformer as BaseFrancaFileTransformer,
)
from score.parsers.franca_parser.transformer.base_transformer import (
    franca_identifier,
)


@dataclass
class FrancaFileTransformer(BaseFrancaFileTransformer):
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
    unresolved_use_refs_in_fd_elem: list[Any] = field(default_factory=list)
    unresolved_pdu_cdepl_elements: dict[str, list[Any]] = field(default_factory=dict)

    @staticmethod
    def transform_fqn(valid_ids):
        return QualifiedName(tuple(valid_ids))

    transform_valid_id = staticmethod(franca_identifier)

    @staticmethod
    def transform_selector_id(valid_ids):
        return SelectableIdentifier(":".join(str(name) for name in valid_ids))

    @staticmethod
    def transform_keyword(keyword):
        return keyword.value

    @staticmethod
    def consume_annotations(target, elem):
        if isinstance(elem, list) and all(isinstance(item, Annotation) for item in elem):
            target.annotations.extend(elem)
            return True
        return False

    @staticmethod
    def f_annotation_block(toks):
        return list(toks)

    @staticmethod
    @v_args(inline=True)
    def f_annotation(raw_text):
        return Annotation(re.sub(r"\s+", " ", raw_text.value).strip())
