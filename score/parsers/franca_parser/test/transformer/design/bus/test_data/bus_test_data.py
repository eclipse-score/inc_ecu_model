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
from score.parsers.franca_parser.model.fsdl.frame import FSigFrame
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu, FSigPduRef
from score.parsers.franca_parser.parser import FrancaParser

CURRENT_DIR = Path(__file__).resolve().parent
MODEL_FOLDER = CURRENT_DIR / "test_model"
BUS_FILE_PATH = MODEL_FOLDER / "bus_0.fsdl"
FRAME_FILE_PATH = MODEL_FOLDER / "frame.fsdl"
PDU_FILE_PATH = MODEL_FOLDER / "pdu.fsdl"

BUS_FSDL_FILE = FSDLFile(
    file_path=BUS_FILE_PATH,
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("bus"))),
    imported_files=[
        ImportedNamespace(file_path=FRAME_FILE_PATH, namespace=None),
        ImportedNamespace(file_path=PDU_FILE_PATH, namespace=None),
    ],
)
FRAME_0 = FSigFrame(
    name=ValidIdentifier("frame0"),
    pdurefs=[
        FSigPduRef(pdu=FSigPdu(name=ValidIdentifier("pdu0")), offset=0),
        FSigPduRef(pdu=FSigPdu(name=ValidIdentifier("pdu1")), offset=4),
    ],
)
FRAME_1 = FSigFrame(
    name=ValidIdentifier("frame1"),
    pdurefs=[
        FSigPduRef(
            pdu=FSigPdu(
                name=ValidIdentifier("pdu2"),
                container=FSDLFile(namespace=FullyQualifiedName((ValidIdentifier("a"),)), file_path=PDU_FILE_PATH),
            ),
            offset=0,
        ),
        FSigPduRef(
            pdu=FSigPdu(
                name=ValidIdentifier("pdu2"),
                container=FSDLFile(namespace=FullyQualifiedName((ValidIdentifier("b"),)), file_path=PDU_FILE_PATH),
            ),
            offset=4,
        ),
        FSigPduRef(
            pdu=FSigPdu(
                name=ValidIdentifier("pdu2"),
                container=FSDLFile(namespace=FullyQualifiedName((ValidIdentifier("c"),)), file_path=PDU_FILE_PATH),
            ),
            offset=8,
        ),
    ],
)
FRAME_FSDL_FILE = FSDLFile(
    file_path=FRAME_FILE_PATH,
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("frame"))),
    frames={"example.frame.frame0": FRAME_0},
)
BUS_FILE_TREE_0 = FrancaParser([BUS_FILE_PATH], []).parse_files()[BUS_FILE_PATH].parse_tree
BUS_FILE_TREE_1 = FrancaParser([MODEL_FOLDER / "bus_1.fsdl"], []).parse_files()[MODEL_FOLDER / "bus_1.fsdl"].parse_tree
