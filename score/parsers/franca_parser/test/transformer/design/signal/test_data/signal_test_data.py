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

import copy
from pathlib import Path

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.franca_file import ImportedNamespace
from score.parsers.franca_parser.model.fsdl.coding import FSigCoding
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal
from score.parsers.franca_parser.parser import FrancaParser
from score.parsers.franca_parser.test.transformer.design.signal_coding.test_data.signal_coding_test_data import (
    CODING_FSDL_FILE as SOURCE_CODING_FSDL_FILE,
)
from score.parsers.franca_parser.test.transformer.design.signal_coding.test_data.signal_coding_test_data import (
    SIGNAL_CODING_FILE_PATH,
)

CURRENT_DIR = Path(__file__).resolve().parent
MODEL_FOLDER = CURRENT_DIR / "test_model"
SIGNAL_FILE_PATH = MODEL_FOLDER / "signal.fsdl"
PDU_FILE_PATH = MODEL_FOLDER / "pdu.fsdl"
SIGNAL = FSigSignal(name=ValidIdentifier("unit0"))
CODING_FSDL_FILE = copy.deepcopy(SOURCE_CODING_FSDL_FILE)
CODING_FSDL_FILE.codings = {
    "example.signal_coding.string_type_0": FSigCoding(name=ValidIdentifier("string_type_0")),
    "example.signal_coding.string_type_1": FSigCoding(name=ValidIdentifier("string_type_1")),
    "example.signal_coding.byte_type_0": FSigCoding(name=ValidIdentifier("byte_type_0")),
    "example.signal_coding.float_type_0": FSigCoding(name=ValidIdentifier("float_type_0")),
}
SIGNAL_FSDL_FILE = FSDLFile(
    file_path=SIGNAL_FILE_PATH,
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("signals"))),
    imported_files=[
        ImportedNamespace(
            file_path=SIGNAL_CODING_FILE_PATH,
            namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("signal_coding"))),
            is_wildcard=True,
        )
    ],
)
PDU_FSDL_FILE = FSDLFile(
    file_path=PDU_FILE_PATH,
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("pdus"))),
    imported_files=[ImportedNamespace(file_path=SIGNAL_FILE_PATH, namespace=None)],
)
SIGNAL_FILE_TREE = FrancaParser([SIGNAL_FILE_PATH], []).parse_files()[SIGNAL_FILE_PATH].parse_tree
PDU_FILE_TREE = FrancaParser([PDU_FILE_PATH], []).parse_files()[PDU_FILE_PATH].parse_tree
