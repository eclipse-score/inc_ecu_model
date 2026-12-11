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
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal
from score.parsers.franca_parser.test.input_groups import make_parser

CURRENT_DIR = Path(__file__).resolve().parent
MODEL_FOLDER = CURRENT_DIR / "test_model"
PDU_FILE_PATH = MODEL_FOLDER / "pdu.fsdl"
PDU_IMPORTED_FILE_PATH = MODEL_FOLDER / "pdu_imported.fsdl"
SIGNAL_FILE_PATH = MODEL_FOLDER / "signal.fsdl"

PDU_FSDL_FILE = FSDLFile(
    file_path=Path(PDU_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("pdu"))),
    imported_files=[
        ImportedNamespace(file_path=Path(PDU_IMPORTED_FILE_PATH.name), namespace=None),
        ImportedNamespace(file_path=Path(SIGNAL_FILE_PATH.name), namespace=None),
    ],
)
STATIC_PDU = FSigPdu(name=ValidIdentifier("pduStatic"))
DYNAMIC_PDU = FSigPdu(name=ValidIdentifier("pduDynamic"))
PDU_IMPORTED_FSDL_FILE = FSDLFile(
    file_path=Path(PDU_IMPORTED_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("pdu"))),
    pdus={"example.pdu.pduStatic": STATIC_PDU, "example.pdu.pduDynamic": DYNAMIC_PDU},
)
CONTAINS_SIGNAL = FSigSignal(name=ValidIdentifier("SampleCounter"))
CRC_SIGNAL_0 = FSigSignal(name=ValidIdentifier("SampleCrc1"))
CRC_SIGNAL_1 = FSigSignal(name=ValidIdentifier("SampleCrc"))
CRC_SIGNAL_2 = FSigSignal(name=ValidIdentifier("SampleExtensionCrc"))
ALIVE_SIGNAL = FSigSignal(name=ValidIdentifier("SampleAlive"))
QUALIFIER_SIGNAL = FSigSignal(name=ValidIdentifier("SampleQualifier3"))
SIGNAL_FSDL_FILE = FSDLFile(
    file_path=Path(SIGNAL_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("signal"))),
    signals={"example.signal.SampleCounter": CONTAINS_SIGNAL},
    crc_signals={
        "example.signal.SampleCrc1": CRC_SIGNAL_0,
        "example.signal.SampleCrc": CRC_SIGNAL_1,
        "example.signal.SampleExtensionCrc": CRC_SIGNAL_2,
    },
    alive_signals={"example.signal.SampleAlive": ALIVE_SIGNAL},
    qualifier_signals={"example.signal.SampleQualifier3": QUALIFIER_SIGNAL},
)
PDU_FILE_TREE = make_parser([PDU_FILE_PATH], []).parse_files()[Path(PDU_FILE_PATH.name)].parse_tree
