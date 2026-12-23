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

from pathlib import Path

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.franca_file import ImportedNamespace
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.unit import FSigUnit
from score.parsers.franca_parser.test.input_groups import make_parser

CURRENT_DIR = Path(__file__).resolve().parent
MODEL_FOLDER = CURRENT_DIR / "test_model"
SIGNAL_CODING_FILE_PATH = MODEL_FOLDER / "signal_coding.fsdl"
UNIT_FILE_PATH = MODEL_FOLDER / "signal_unit.fsdl"
UNIT = FSigUnit(name=ValidIdentifier("unit0"))
UNIT_FILE = FSDLFile(
    file_path=Path(UNIT_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("unit"))),
    units={"example.unit.unit0": UNIT},
)
CODING_FSDL_FILE = FSDLFile(
    file_path=Path(SIGNAL_CODING_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("signal_coding"))),
    imported_files=[ImportedNamespace(file_path=Path(UNIT_FILE_PATH.name), namespace=None)],
)
UNIT_FSDL_FILE = FSDLFile(
    file_path=Path(UNIT_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("unit"))),
)
SIGNAL_CODING_FILE_TREE = (
    make_parser([SIGNAL_CODING_FILE_PATH], []).parse_files()[Path(SIGNAL_CODING_FILE_PATH.name)].parse_tree
)
SIGNAL_UNIT_FILE_TREE = make_parser([UNIT_FILE_PATH], []).parse_files()[Path(UNIT_FILE_PATH.name)].parse_tree
