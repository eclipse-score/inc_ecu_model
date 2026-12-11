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

from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduTimingCyclicDeployment,
    PduTimingEventDeployment,
    PduTimingRequestDeployment,
)
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.test.transformer.design.frame.test_data.frame_test_data import *
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer


@pytest.fixture(scope="module")
def frame_fsdl_file_fixture():
    fsdl_file = copy.deepcopy(FRAME_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    fsdl_transformer.transformed_trees = {
        Path(PDU_FILE_PATH.name): PDU_FSDL_FILE,
        Path(SIGNAL_FILE_PATH.name): SIGNAL_FSDL_FILE,
        Path(SIGNAL_DEPL_FILE_PATH.name): SIGNAL_DEPL_CDEPL_FILE,
    }
    fsdl_transformer.transform(FRAME_FILE_TREE)
    return fsdl_file


def test_frame_transform_success(frame_fsdl_file_fixture):
    assert isinstance(frame_fsdl_file_fixture, FSDLFile)
    frames_list = list(frame_fsdl_file_fixture.frames.values())
    assert len(frames_list) == 2
    frame_0 = frames_list[0]
    assert id(frame_0.container) == id(frame_fsdl_file_fixture)
    assert frame_0.name.as_str == "frame0"
    assert len(frame_0.aliases) == 2
    assert frame_0.aliases[0].as_str == "frame0a"
    assert frame_0.aliases[1].as_str == "frame0b"
    assert frame_0.dynamicsender
    assert frame_0.bigendian
    assert frame_0.version.major == 1
    assert frame_0.version.minor == 1
    id_frame_0 = id(frame_0)
    assert len(frame_0.pdurefs) == 1
    pdu_ref_0 = frame_0.pdurefs[0]
    assert id(pdu_ref_0.container) == id_frame_0
    assert pdu_ref_0.offset == 4
    assert pdu_ref_0.pdu.name.as_str == "pdu0"
    assert len(frame_0.timings) == 3
    timing_cyclic = frame_0.timings[0]
    assert isinstance(timing_cyclic, PduTimingCyclicDeployment)
    assert id(timing_cyclic.container) == id_frame_0
    assert timing_cyclic.name.as_str == "TimingA"
    assert (timing_cyclic_param_set := timing_cyclic.parameter_set) is not None
    assert len(timing_cyclic_param_set) == 1
    assert timing_cyclic_param_set[0].name.as_str == "para06"
    assert timing_cyclic_param_set[0].value == 40
    timing_event = frame_0.timings[1]
    assert isinstance(timing_event, PduTimingEventDeployment)
    assert id(timing_event.container) == id_frame_0
    assert timing_event.name.as_str == "TimingB"
    assert (timing_event_param_set := timing_event.parameter_set) is not None
    assert len(timing_event_param_set) == 2
    assert timing_event_param_set[0].name.as_str == "para07"
    assert timing_event_param_set[0].value == 100
    assert timing_event_param_set[1].name.as_str == "para08"
    timing_event_trigger_activation_value = timing_event_param_set[1].value
    assert isinstance(timing_event_trigger_activation_value, list)
    assert len(timing_event_trigger_activation_value) == 2
    assert timing_event_trigger_activation_value[0].as_str == "value_a"
    assert timing_event_trigger_activation_value[1].as_str == "value_b"
    assert (sigalref_list := timing_event.signal_deployments) is not None
    assert len(sigalref_list) == 1
    assert sigalref_list[0].name.as_str == "SampleSignal_token0"
    assert (triger_list := timing_event.signals) is not None
    assert len(triger_list) == 1
    assert triger_list[0].name.as_str == "PayloadByte1"
    timing_request = frame_0.timings[2]
    assert isinstance(timing_request, PduTimingRequestDeployment)
    assert id(timing_request.container) == id_frame_0
    assert timing_request.name.as_str == "Request"
    assert (timing_request_param_set := timing_request.parameter_set) is not None
    assert len(timing_request_param_set) == 1
    assert timing_request_param_set[0].name.as_str == "para116"
    assert timing_request_param_set[0].value == 2
    frame_1 = frames_list[1]
    assert id(frame_1.container) == id(frame_fsdl_file_fixture)
    assert frame_1.name.as_str == "frame1"
    assert len(frame_1.aliases) == 0
    assert not frame_1.dynamicsender
    assert frame_1.bigendian
    assert len(frame_1.pdurefs) == 1
    pdu_ref_0 = frame_1.pdurefs[0]
    assert id(pdu_ref_0.container) == id(frame_1)
    assert pdu_ref_0.offset == 0
    assert pdu_ref_0.pdu.name.as_str == "local_pdu0"


def test_frame_resolve_pdu_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(FRAME_FSDL_FILE)
        fsdl_file.imported_files = [
            ImportedNamespace(file_path=Path(SIGNAL_FILE_PATH.name), namespace=None),
            ImportedNamespace(file_path=Path(SIGNAL_DEPL_FILE_PATH.name), namespace=None),
        ]
        fsdl_transformer = FSDLTransformer(fsdl_file)
        fsdl_transformer.transformed_trees = {
            Path(SIGNAL_FILE_PATH.name): SIGNAL_FSDL_FILE,
            Path(SIGNAL_DEPL_FILE_PATH.name): SIGNAL_DEPL_CDEPL_FILE,
        }
        fsdl_transformer.transform(FRAME_FILE_TREE)
    assert f"Referenced pdus pdu0 in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_frame_resolve_signal_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(FRAME_FSDL_FILE)
        fsdl_file.imported_files = [
            ImportedNamespace(file_path=Path(PDU_FILE_PATH.name), namespace=None),
            ImportedNamespace(file_path=Path(SIGNAL_DEPL_FILE_PATH.name), namespace=None),
        ]
        fsdl_transformer = FSDLTransformer(fsdl_file)
        fsdl_transformer.transformed_trees = {
            Path(PDU_FILE_PATH.name): PDU_FSDL_FILE,
            Path(SIGNAL_DEPL_FILE_PATH.name): SIGNAL_DEPL_CDEPL_FILE,
        }
        fsdl_transformer.transform(FRAME_FILE_TREE)
    expected_error_message = (
        'Error trying to process rule "fs_triggers":\n\n'
        f"Referenced signals PayloadByte1 in file {fsdl_file.file_path} not found"
    )
    assert expected_error_message in str(excinfo.value)


def test_frame_resolve_signal_deployment_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(FRAME_FSDL_FILE)
        fsdl_file.imported_files = [
            ImportedNamespace(file_path=Path(PDU_FILE_PATH.name), namespace=None),
            ImportedNamespace(file_path=Path(SIGNAL_FILE_PATH.name), namespace=None),
        ]
        fsdl_transformer = FSDLTransformer(fsdl_file)
        fsdl_transformer.transformed_trees = {
            Path(PDU_FILE_PATH.name): PDU_FSDL_FILE,
            Path(SIGNAL_FILE_PATH.name): SIGNAL_FSDL_FILE,
        }
        fsdl_transformer.transform(FRAME_FILE_TREE)
    expected_error_message = (
        'Error trying to process rule "fs_signalrefs":\n\n'
        "Referenced signal_deployments SampleSignal_token0 in file "
        f"{fsdl_file.file_path} not found"
    )
    assert expected_error_message in str(excinfo.value)


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
