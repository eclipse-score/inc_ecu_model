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
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import SignalDeployment
from score.parsers.franca_parser.model.franca_file import ImportedNamespace
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal
from score.parsers.franca_parser.test.input_groups import make_parser

CURRENT_DIR = Path(__file__).resolve().parent
MODEL_FOLDER = CURRENT_DIR / "test_model"
FRAME_FILE_PATH = MODEL_FOLDER / "frame.fsdl"
PDU_FILE_PATH = MODEL_FOLDER / "pdu.fsdl"
SIGNAL_FILE_PATH = MODEL_FOLDER / "signals.fsdl"
SIGNAL_DEPL_FILE_PATH = MODEL_FOLDER / "signals.cdepl"

FRAME_FSDL_FILE = FSDLFile(
    file_path=Path(FRAME_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("frame"))),
    imported_files=[
        ImportedNamespace(file_path=Path(PDU_FILE_PATH.name), namespace=None),
        ImportedNamespace(file_path=Path(SIGNAL_FILE_PATH.name), namespace=None),
        ImportedNamespace(file_path=Path(SIGNAL_DEPL_FILE_PATH.name), namespace=None),
    ],
)
PDU_FSDL_FILE = FSDLFile(
    file_path=Path(PDU_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("pdu"))),
    pdus={"example.pdu.pdu0": FSigPdu(name=ValidIdentifier("pdu0"))},
)
SIGNAL_FSDL_FILE = FSDLFile(
    file_path=Path(SIGNAL_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("frame"))),
    signals={"example.frame.PayloadByte1": FSigSignal(name=ValidIdentifier("PayloadByte1"))},
)
SIGNAL_DEPL_CDEPL_FILE = PduCdeplFile(
    file_path=Path(SIGNAL_DEPL_FILE_PATH.name),
    namespace=FullyQualifiedName((ValidIdentifier("example"), ValidIdentifier("frame"))),
    signal_deployments={
        "example.frame.SampleSignal_token0": SignalDeployment(name=ValidIdentifier("SampleSignal_token0")),
    },
)
FRAME_FILE_TREE = (
    make_parser(
        [FRAME_FILE_PATH],
        list(MODEL_FOLDER.glob("*")),
        pdu_enabled=True,
    )
    .parse_files()[Path(FRAME_FILE_PATH.name)]
    .parse_tree
)
