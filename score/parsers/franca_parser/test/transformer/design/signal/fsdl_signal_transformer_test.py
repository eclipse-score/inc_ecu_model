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

# ruff: noqa: F403, F405

import copy
import sys
from pathlib import Path

import pytest
from lark.exceptions import VisitError

from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.pdu import FSigContainsSignalRef, FSigQualifierSignalRef
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal, FSigSignalModifier
from score.parsers.franca_parser.test.transformer.design.signal.test_data.signal_test_data import *
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer


@pytest.fixture(scope="module")
def signal_transformer_fixture():
    fsdl_file = copy.deepcopy(SIGNAL_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    fsdl_transformer.transformed_trees = {
        Path(SIGNAL_CODING_FILE_PATH.name): CODING_FSDL_FILE,
    }
    fsdl_transformer.transform(SIGNAL_FILE_TREE)
    return fsdl_file


@pytest.fixture(scope="module")
def pdu_transformer_fixture(signal_transformer_fixture):
    fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    fsdl_transformer.transformed_trees = {Path(SIGNAL_FILE_PATH.name): signal_transformer_fixture}
    fsdl_transformer.transform(PDU_FILE_TREE)
    return fsdl_file


def test_signal_transform_success(signal_transformer_fixture):
    assert isinstance(signal_transformer_fixture, FSDLFile)
    signals_list = list(signal_transformer_fixture.signals.values())
    assert len(signals_list) == 1
    signal = signals_list[0]
    assert isinstance(signal, FSigSignal)
    assert signal.modifier == FSigSignalModifier.SIGNAL
    assert isinstance(signal.coding, FSigCoding)
    assert signal.coding.name.as_str == "string_type_0"
    assert len(signal.aliases) == 0
    assert signal.container == signal_transformer_fixture
    alive_signals_list = list(signal_transformer_fixture.alive_signals.values())
    assert len(alive_signals_list) == 2
    alive_signal_0 = alive_signals_list[0]
    assert isinstance(alive_signal_0, FSigSignal)
    assert alive_signal_0.modifier == FSigSignalModifier.ALIVE
    assert isinstance(alive_signal_0.coding, FSigCoding)
    assert alive_signal_0.coding.name.as_str == "string_type_1"
    assert len(alive_signal_0.aliases) == 1
    assert alive_signal_0.aliases[0].as_str == "dtoken1001"
    assert alive_signal_0.container == signal_transformer_fixture
    assert alive_signals_list[1].coding.name.as_str == "string_type_2"
    crc_signals_list = list(signal_transformer_fixture.crc_signals.values())
    assert len(crc_signals_list) == 1
    crc_signal = crc_signals_list[0]
    assert isinstance(crc_signal, FSigSignal)
    assert crc_signal.modifier == FSigSignalModifier.CRC
    assert isinstance(crc_signal.coding, FSigCoding)
    assert crc_signal.coding.name.as_str == "byte_type_0"
    assert len(crc_signal.aliases) == 2
    assert crc_signal.aliases[0].as_str == "crc_byte"
    assert crc_signal.aliases[1].as_str == "crc_byte_type_0"
    assert crc_signal.container == signal_transformer_fixture
    qualifier_signals_list = list(signal_transformer_fixture.qualifier_signals.values())
    assert len(qualifier_signals_list) == 2
    qualifier_signal = qualifier_signals_list[0]
    assert isinstance(qualifier_signal, FSigSignal)
    assert qualifier_signal.modifier == FSigSignalModifier.QUALIFIER
    assert isinstance(qualifier_signal.coding, FSigCoding)
    assert qualifier_signal.coding.name.as_str == "float_type_0"
    assert len(qualifier_signal.aliases) == 0
    assert qualifier_signal.container == signal_transformer_fixture


def test_signal_resolve_coding_not_found_error():
    fsdl_file = copy.deepcopy(SIGNAL_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    with pytest.raises(VisitError) as excinfo:
        fsdl_transformer.transform(SIGNAL_FILE_TREE)
    assert f"Referenced codings string_type_0 in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_pdu_transform_success(signal_transformer_fixture, pdu_transformer_fixture):
    assert isinstance(pdu_transformer_fixture, FSDLFile)
    pdus_list = list(pdu_transformer_fixture.pdus.values())
    assert len(pdus_list) == 1
    pdu = pdus_list[0]
    assert len(pdu.signalrefs) == 3
    contains_signal_ref = pdu.signalrefs[0]
    assert isinstance(contains_signal_ref, FSigContainsSignalRef)
    assert contains_signal_ref.offset == 0
    assert contains_signal_ref.signal == list(signal_transformer_fixture.signals.values())[0]
    qualifier_signal_ref = pdu.signalrefs[1]
    assert isinstance(qualifier_signal_ref, FSigQualifierSignalRef)
    assert qualifier_signal_ref.signal == list(signal_transformer_fixture.qualifier_signals.values())[0]
    assert qualifier_signal_ref.offset == 8


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
