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

# from lark.exceptions import VisitError
import pytest

from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    ActivePartialNetworkDeploymentSet,
    PartialNetworkDeploymentRef,
)
from score.parsers.franca_parser.model.cdepl.pdu.frame_deployment import FrameDeployment
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import PduNestedDeployment, PduTimingCyclicDeployment
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import SignalNestedDeployment
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.fsdl.frame import FSigFrame
from score.parsers.franca_parser.test.transformer.deployment.cdepl.frame_deployment.test_data.frame_depl_transformer_data import *  # pylint: disable=wildcard-import,unused-wildcard-import
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer


@pytest.fixture(scope="module")
def frame_depl_transformer_fixture():
    cdepl_file = copy.deepcopy(FRAME_DEPL_FILE)
    cdepl_transformer = PduCdeplTransformer(
        franca_file=cdepl_file,
        transformed_trees={
            SPEC_FILE_PATH: SPEC_FILE,
            PDU_DEPL_FILE_PATH: PDU_DEPL_FILE,
            FRAME_FILE_PATH: FRAME_FILE,
            PARTIAL_NETWORK_FILE_PATH: PARTIAL_NETWORK_FILE,
        },
        _deployment_property_applier=DeploymentPropertyApplier(),
    )
    cdepl_transformer.transform(FRAME_DEPL_FILE_TREE)
    return cdepl_file


# pylint: disable=R0915
def test_frame_depl_transform_success(frame_depl_transformer_fixture):
    assert isinstance(frame_depl_transformer_fixture, PduCdeplFile)
    frame_depls_list = list(frame_depl_transformer_fixture.frame_deployments.values())
    assert len(frame_depls_list) == 1

    frame_depl = frame_depls_list[0]
    assert isinstance(frame_depl, FrameDeployment)
    assert frame_depl.name.as_str == "frame0_token0"

    assert isinstance(frame_depl.specification, DeploymentSpecification)
    assert frame_depl.specification == DEPL_SPEC

    assert isinstance(frame_depl.target, FSigFrame)
    assert frame_depl.target == FRAME_0

    assert len(frame_depl.parameter_set) == 2
    assert isinstance(frame_depl.parameter_set[0], DeploymentParameter)
    assert frame_depl.parameter_set[0].name.as_str == "para110"
    assert frame_depl.parameter_set[0].value == 0
    assert isinstance(frame_depl.parameter_set[1], DeploymentParameter)
    assert frame_depl.parameter_set[1].name.as_str == "para111"
    assert frame_depl.parameter_set[1].value == '"frame_param_value1"'

    assert len(frame_depl.activations) == 1
    active_partial_network_set = frame_depl.activations[0]
    assert isinstance(active_partial_network_set, ActivePartialNetworkDeploymentSet)
    assert isinstance(active_partial_network_set.container, FrameDeployment)
    assert active_partial_network_set.container == frame_depl

    assert len(active_partial_network_set.partial_network_refs) == 1
    partial_network_ref = active_partial_network_set.partial_network_refs[0]
    assert isinstance(partial_network_ref, PartialNetworkDeploymentRef)
    assert partial_network_ref.name.as_str == "SAMPLE_READY_ON"

    assert len(frame_depl.pdus) == 1
    pdu_depl_nested = frame_depl.pdus[0]
    assert isinstance(pdu_depl_nested, PduNestedDeployment)
    assert pdu_depl_nested.container == frame_depl
    assert pdu_depl_nested.name.as_str == "pdu0_token0_nested"
    assert pdu_depl_nested.deploy == PDU_DEPL
    assert len(pdu_depl_nested.parameter_set) == 1
    assert isinstance(pdu_depl_nested.parameter_set[0], DeploymentParameter)
    assert pdu_depl_nested.parameter_set[0].name.as_str == "para117"
    assert pdu_depl_nested.parameter_set[0].value == '"pdu_param_value"'

    assert len(pdu_depl_nested.pdus) == 1
    pdu_depl_nested_nested = pdu_depl_nested.pdus[0]
    assert isinstance(pdu_depl_nested_nested, PduNestedDeployment)
    assert pdu_depl_nested_nested.container == pdu_depl_nested
    assert pdu_depl_nested_nested.name is None
    assert pdu_depl_nested_nested.deploy.name.as_str == "pdu1_token0"
    assert pdu_depl_nested_nested.deploy.specification == DEPL_SPEC
    assert pdu_depl_nested_nested.deploy.container == frame_depl_transformer_fixture

    assert len(pdu_depl_nested.triggerings) == 1
    triggering = pdu_depl_nested.triggerings[0]
    assert isinstance(triggering, PduTriggeringDeployment)
    assert triggering.container == pdu_depl_nested
    assert triggering.name.as_str == "pdu0_token0_Triggering_nested"

    assert len(triggering.parameter_set) == 1

    assert len(triggering.timings) == 1
    cyclic_nested = triggering.timings[0]
    assert isinstance(cyclic_nested, PduTimingCyclicDeployment)
    assert cyclic_nested.container == triggering
    assert cyclic_nested.name.as_str == "Cyclic_nested"
    assert len(cyclic_nested.parameter_set) == 1
    assert isinstance(cyclic_nested.parameter_set[0], DeploymentParameter)
    assert cyclic_nested.parameter_set[0].name.as_str == "para102"
    assert cyclic_nested.parameter_set[0].value == '"cyclic_param_value"'

    assert len(pdu_depl_nested.triggeringrefs) == 2
    triggering_ref_0 = pdu_depl_nested.triggeringrefs[0]
    assert isinstance(triggering_ref_0, PduTriggeringDeployment)
    assert triggering_ref_0 == PDU_TRIGGERING_DEPL
    triggering_ref_1 = pdu_depl_nested.triggeringrefs[1]
    assert isinstance(triggering_ref_1, PduTriggeringDeployment)
    assert triggering_ref_1.name.as_str == "pdu1_token0_Triggering"
    assert triggering_ref_1.specification == DEPL_SPEC
    assert triggering_ref_1.container == frame_depl_transformer_fixture

    assert len(pdu_depl_nested.nested) == 1
    signal_nested = pdu_depl_nested.nested[0]
    assert isinstance(signal_nested, SignalNestedDeployment)
    assert signal_nested.name.as_str == "signal0_token0_nested"
    assert signal_nested.container == pdu_depl_nested


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
