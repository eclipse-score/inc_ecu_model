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
from score.parsers.franca_parser.test.transformer.design.bus.test_data.bus_test_data import *
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer


@pytest.fixture(scope="module")
def bus_fsdl_file_fixture():
    fsdl_file = copy.deepcopy(BUS_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    fsdl_transformer.transformed_trees = {Path(FRAME_FILE_PATH.name): FRAME_FSDL_FILE}
    fsdl_transformer.transform(BUS_FILE_TREE_0)
    return fsdl_file


def test_bus_transform_success(bus_fsdl_file_fixture):
    assert isinstance(bus_fsdl_file_fixture, FSDLFile)
    buses_list = list(bus_fsdl_file_fixture.buses.values())
    assert len(buses_list) == 2
    bus_0 = buses_list[0]
    assert id(bus_0.container) == id(bus_fsdl_file_fixture)
    assert bus_0.name.as_str == "bus0"
    assert len(bus_0.aliases) == 2
    assert bus_0.aliases[0].as_str == "bus0a"
    assert bus_0.aliases[1].as_str == "bus0b"
    assert bus_0.condition is not None
    assert bus_0.condition.conditions == {"SAMPLE25"}
    assert bus_0.annotations == []
    assert len(bus_0.framerefs) == 1
    frameref_0 = bus_0.framerefs[0]
    assert id(frameref_0.container) == id(bus_0)
    assert frameref_0.frame.name.as_str == "frame0"
    assert len(frameref_0.excluded_pdus) == 2
    assert frameref_0.excluded_pdus[0].name.as_str == "pdu0"
    assert frameref_0.excluded_pdus[1].name.as_str == "pdu1"
    bus_1 = buses_list[1]
    assert id(bus_1.container) == id(bus_fsdl_file_fixture)
    assert bus_1.name.as_str == "bus1"
    assert bus_1.condition is not None
    assert bus_1.condition.conditions == {"SAMPLE25"}
    assert len(bus_1.aliases) == 0
    assert len(bus_1.framerefs) == 1
    frameref_0 = bus_1.framerefs[0]
    assert id(frameref_0.container) == id(bus_1)
    assert frameref_0.frame.name.as_str == "local_frame0"
    assert len(frameref_0.excluded_pdus) == 1
    assert frameref_0.excluded_pdus[0].name.as_str == "local_pdu0"


def test_bus_resolve_frame_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(BUS_FSDL_FILE)
        fsdl_file.imported_files = []
        fsdl_transformer = FSDLTransformer(fsdl_file)
        fsdl_transformer.transform(BUS_FILE_TREE_0)
    assert f"Referenced frames frame0 in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_bus_resolve_excluded_pdu_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(BUS_FSDL_FILE)
        fsdl_file.imported_files = [ImportedNamespace(file_path=Path(FRAME_FILE_PATH.name), namespace=None)]
        fsdl_transformer = FSDLTransformer(fsdl_file)
        frame_file = copy.deepcopy(FRAME_FSDL_FILE)
        frame = copy.deepcopy(FRAME_0)
        frame.pdurefs = []
        frame_file.frames = {"example.frame.frame0": frame}
        fsdl_transformer.transformed_trees = {Path(FRAME_FILE_PATH.name): frame_file}
        fsdl_transformer.transform(BUS_FILE_TREE_0)
    assert "Could not find pdu pdu0 in FSigFrame frame0" in str(excinfo.value)


def test_bus_resolve_excluded_pdu_name_clash_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(BUS_FSDL_FILE)
        fsdl_file.imported_files = [ImportedNamespace(file_path=Path(FRAME_FILE_PATH.name), namespace=None)]
        fsdl_transformer = FSDLTransformer(fsdl_file)
        frame_file = copy.deepcopy(FRAME_FSDL_FILE)
        frame_file.frames = {"example.frame.frame1": FRAME_1}
        fsdl_transformer.transformed_trees = {Path(FRAME_FILE_PATH.name): frame_file}
        fsdl_transformer.transform(BUS_FILE_TREE_1)
    assert "Name clash for pdu pdu2 in FSigFrame frame1" in str(excinfo.value)


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
