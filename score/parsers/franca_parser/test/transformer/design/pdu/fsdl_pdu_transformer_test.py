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
from score.parsers.franca_parser.model.fsdl.pdu import FSigCrcMethod
from score.parsers.franca_parser.test.transformer.design.pdu.test_data.pdu_test_data import *
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer


@pytest.fixture(scope="module")
def pdu_fsdl_file_fixture():
    fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    fsdl_transformer.transformed_trees = {
        Path(PDU_IMPORTED_FILE_PATH.name): PDU_IMPORTED_FSDL_FILE,
        Path(SIGNAL_FILE_PATH.name): SIGNAL_FSDL_FILE,
    }
    fsdl_transformer.transform(PDU_FILE_TREE)
    return fsdl_file


def test_pdu_transform_success(pdu_fsdl_file_fixture):
    assert isinstance(pdu_fsdl_file_fixture, FSDLFile)
    pdus_list = list(pdu_fsdl_file_fixture.pdus.values())
    assert len(pdus_list) == 8
    pdu_0 = pdus_list[0]
    assert id(pdu_0.container) == id(pdu_fsdl_file_fixture)
    assert pdu_0.name.as_str == "pdu0"
    assert pdu_0.pdu_id == 1102
    assert len(pdu_0.aliases) == 2
    assert pdu_0.aliases[0].as_str == "test_alias_str"
    assert pdu_0.aliases[1].as_str == "test_alias_id"
    assert pdu_0.crcmethod == FSigCrcMethod.CRC8H2F
    assert isinstance(pdu_0.crc, FSigSignal)
    assert pdu_0.crc.name.as_str == "SampleCrc1"
    assert pdu_0.crc_offset == 8
    assert len(pdu_0.signalrefs) == 2
    contains_signal_ref = pdu_0.signalrefs[0]
    assert id(contains_signal_ref.container) == id(pdu_0)
    assert contains_signal_ref.offset == 0
    assert contains_signal_ref.signal.name.as_str == "SampleCounter"
    qualifier_signal_ref = pdu_0.signalrefs[1]
    assert id(qualifier_signal_ref.container) == id(pdu_0)
    assert qualifier_signal_ref.offset == 24
    assert qualifier_signal_ref.signal.name.as_str == "SampleQualifier3"
    pdu_1 = pdus_list[1]
    assert id(pdu_1.container) == id(pdu_fsdl_file_fixture)
    assert pdu_1.name.as_str == "pdu1"
    assert pdu_1.crcmethod == FSigCrcMethod.CRC8
    assert isinstance(pdu_1.crc, FSigSignal)
    assert pdu_1.crc.name.as_str == "SampleCrc"
    assert pdu_1.crc_offset == 0
    assert pdu_1.crcmethod2 == FSigCrcMethod.NONE
    assert isinstance(pdu_1.crc2, FSigSignal)
    assert pdu_1.crc2.name.as_str == "SampleExtensionCrc"
    assert pdu_1.crc2_offset == 12
    assert isinstance(pdu_1.alive, FSigSignal)
    assert pdu_1.alive.name.as_str == "SampleAlive"
    assert pdu_1.alive_offset == 8
    assert pdu_1.bigendian
    pdu_2 = pdus_list[2]
    assert id(pdu_2.container) == id(pdu_fsdl_file_fixture)
    assert pdu_2.name.as_str == "pdu2"
    assert isinstance(pdu_2.alive, FSigSignal)
    assert pdu_2.alive.name.as_str == "SampleAlive"
    assert pdu_2.alive_offset == 8
    assert pdu_2.secured
    assert pdu_2.version.major == 1
    assert pdu_2.version.minor == 1
    pdu_static = pdu_2.static
    assert id(pdu_static.container) == id(pdu_2)
    assert pdu_static.name.as_str == "static"
    assert len(pdu_static.pdurefs) == 1
    pdu_ref = pdu_static.pdurefs[0]
    assert id(pdu_ref.container) == id(pdu_static)
    assert pdu_ref.pdu.name.as_str == "pduStatic"
    assert pdu_ref.offset == 20
    pdu_dynamic = pdu_2.dynamic
    assert id(pdu_dynamic.container) == id(pdu_2)
    assert pdu_dynamic.name.as_str == "dynamic"
    assert pdu_dynamic.offset == 10
    assert len(pdu_dynamic.pdurefs) == 1
    pdu_dynamic_ref = pdu_dynamic.pdurefs[0]
    assert id(pdu_dynamic_ref.container) == id(pdu_dynamic)
    assert pdu_dynamic_ref.pdu.name.as_str == "pduDynamic"
    assert pdu_dynamic_ref.index == 2


def test_local_resolve_pdu_members_success(pdu_fsdl_file_fixture):
    assert isinstance(pdu_fsdl_file_fixture, FSDLFile)
    pdus_list = list(pdu_fsdl_file_fixture.pdus.values())
    assert len(pdus_list) == 8
    pdu_3 = pdus_list[3]
    assert pdu_3.signalrefs[0].signal.name.as_str == "local_contains_signal_0"
    assert pdu_3.signalrefs[1].signal.name.as_str == "local_qualifier_signal_0"
    pdu_4 = pdus_list[4]
    assert pdu_4.crc.name.as_str == "local_crc_signal_0"
    assert pdu_4.crc2.name.as_str == "local_crc_signal_1"
    assert pdu_4.alive.name.as_str == "local_alive_signal_0"
    pdu_5 = pdus_list[5]
    assert pdu_5.static.pdurefs[0].pdu.name.as_str == "local_pduStatic"
    assert pdu_5.dynamic.pdurefs[0].pdu.name.as_str == "local_pduDynamic"


def test_pdu_resolve_crc_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
        fsdl_transformer = FSDLTransformer(fsdl_file)
        signal_fsdl_file = copy.deepcopy(SIGNAL_FSDL_FILE)
        signal_fsdl_file.crc_signals.clear()
        fsdl_transformer.transformed_trees = {
            Path(PDU_IMPORTED_FILE_PATH.name): PDU_IMPORTED_FSDL_FILE,
            Path(SIGNAL_FILE_PATH.name): signal_fsdl_file,
        }
        fsdl_transformer.transform(PDU_FILE_TREE)
    assert f"Referenced crc_signals SampleCrc1 in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_pdu_resolve_crc2_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
        fsdl_transformer = FSDLTransformer(fsdl_file)
        signal_fsdl_file = copy.deepcopy(SIGNAL_FSDL_FILE)
        signal_fsdl_file.crc_signals = {
            "example.signal.SampleCrc1": CRC_SIGNAL_0,
            "example.signal.SampleCrc": CRC_SIGNAL_1,
        }
        fsdl_transformer.transformed_trees = {
            Path(PDU_IMPORTED_FILE_PATH.name): PDU_IMPORTED_FSDL_FILE,
            Path(SIGNAL_FILE_PATH.name): signal_fsdl_file,
        }
        fsdl_transformer.transform(PDU_FILE_TREE)
    assert f"Referenced crc_signals SampleExtensionCrc in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_pdu_resolve_alive_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
        fsdl_transformer = FSDLTransformer(fsdl_file)
        signal_fsdl_file = copy.deepcopy(SIGNAL_FSDL_FILE)
        signal_fsdl_file.alive_signals.clear()
        fsdl_transformer.transformed_trees = {
            Path(PDU_IMPORTED_FILE_PATH.name): PDU_IMPORTED_FSDL_FILE,
            Path(SIGNAL_FILE_PATH.name): signal_fsdl_file,
        }
        fsdl_transformer.transform(PDU_FILE_TREE)
    assert f"Referenced alive_signals SampleAlive in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_pdu_resolve_contains_signal_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
        fsdl_transformer = FSDLTransformer(fsdl_file)
        signal_fsdl_file = copy.deepcopy(SIGNAL_FSDL_FILE)
        signal_fsdl_file.signals.clear()
        fsdl_transformer.transformed_trees = {
            Path(PDU_IMPORTED_FILE_PATH.name): PDU_IMPORTED_FSDL_FILE,
            Path(SIGNAL_FILE_PATH.name): signal_fsdl_file,
        }
        fsdl_transformer.transform(PDU_FILE_TREE)
    assert f"Referenced signals SampleCounter in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_pdu_resolve_qualifier_signal_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
        fsdl_transformer = FSDLTransformer(fsdl_file)
        signal_fsdl_file = copy.deepcopy(SIGNAL_FSDL_FILE)
        signal_fsdl_file.qualifier_signals.clear()
        fsdl_transformer.transformed_trees = {
            Path(PDU_IMPORTED_FILE_PATH.name): PDU_IMPORTED_FSDL_FILE,
            Path(SIGNAL_FILE_PATH.name): signal_fsdl_file,
        }
        fsdl_transformer.transform(PDU_FILE_TREE)
    assert f"Referenced qualifier_signals SampleQualifier3 in file {fsdl_file.file_path} not found" in str(
        excinfo.value
    )


def test_pdu_resolve_static_pdu_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
        fsdl_transformer = FSDLTransformer(fsdl_file)
        pdu_imported_fsdl_file = copy.deepcopy(PDU_IMPORTED_FSDL_FILE)
        pdu_imported_fsdl_file.pdus.clear()
        fsdl_transformer.transformed_trees = {
            Path(PDU_IMPORTED_FILE_PATH.name): pdu_imported_fsdl_file,
            Path(SIGNAL_FILE_PATH.name): SIGNAL_FSDL_FILE,
        }
        fsdl_transformer.transform(PDU_FILE_TREE)
    assert f"Referenced pdus pduStatic in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_pdu_resolve_dynamic_pdu_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(PDU_FSDL_FILE)
        fsdl_transformer = FSDLTransformer(fsdl_file)
        pdu_imported_fsdl_file = copy.deepcopy(PDU_IMPORTED_FSDL_FILE)
        pdu_imported_fsdl_file.pdus = {"example.pdu.pduStatic": STATIC_PDU}
        fsdl_transformer.transformed_trees = {
            Path(PDU_IMPORTED_FILE_PATH.name): pdu_imported_fsdl_file,
            Path(SIGNAL_FILE_PATH.name): SIGNAL_FSDL_FILE,
        }
        fsdl_transformer.transform(PDU_FILE_TREE)
    assert f"Referenced pdus pduDynamic in file {fsdl_file.file_path} not found" in str(excinfo.value)


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
