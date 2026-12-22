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

import pytest

from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.pdu.bus_deployment import (
    BusDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.frame_deployment import (
    FrameNestedDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduNestedDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.test.transformer.deployment.cdepl.bus_deployment.test_data.bus_depl_transformer_data import *  # pylint: disable=wildcard-import,unused-wildcard-import
from score.parsers.franca_parser.transformer.fdepl_transformer import *  # pylint: disable=W0614,W0401
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer


@pytest.fixture(scope="module")
def bus_deployment_transformer_fixture():
    bus_deployment_file = copy.deepcopy(BUS_DEPL_FILE)
    bus_transformer = PduCdeplTransformer(
        bus_deployment_file,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    # resolve imported bus
    bus_transformer.transformed_trees[str(BUS_FILE.file_path)] = BUS_FILE

    # resolve imported frame
    bus_transformer.transformed_trees[str(FRAME_FILE.file_path)] = FRAME_FILE

    # resolve imported pdu deployment
    bus_transformer.transformed_trees[str(PDU_DEPL_FILE.file_path)] = PDU_DEPL_FILE

    # resolve imported frame deployment
    bus_transformer.transformed_trees[str(FRAME_DEPL_FILE.file_path)] = FRAME_DEPL_FILE

    # resolve spec
    bus_transformer.transformed_trees[str(SPEC_FILE.file_path)] = SPEC_FILE

    bus_transformer.transform(BUS_DEPL_TREE)
    return bus_deployment_file


# pylint: disable=R0915
def test__depl_transform_success(bus_deployment_transformer_fixture):
    bus_depls_list = list(bus_deployment_transformer_fixture.bus_deployments.values())
    assert len(bus_depls_list) == 1

    bus_deployment = bus_depls_list[0]
    assert isinstance(bus_deployment, BusDeployment)
    assert bus_deployment.name.as_str == "InSampleSystem_token0"
    assert bus_deployment.annotations == EXPECTED_BUS_DEPLOYMENT_ANNOTATIONS

    assert isinstance(bus_deployment.specification, DeploymentSpecification)
    assert bus_deployment.specification.name.as_str == "token0"

    assert isinstance(bus_deployment.target, FSigBus)
    assert bus_deployment.target.name.as_str == "InSampleSystem"

    assert isinstance(bus_deployment.container, PduCdeplFile)
    assert bus_deployment.container.namespace.as_str == "example.SampleNetwork.Channels"
    assert bus_deployment.container.file_path == "SampleNetwork_token0_token0.cdepl"

    assert len(bus_deployment.parameter_set) == 1
    assert isinstance(bus_deployment.parameter_set[0], DeploymentParameter)
    assert bus_deployment.parameter_set[0].name.as_str == "para01"
    assert bus_deployment.parameter_set[0].value.as_str == "increasing"

    assert len(bus_deployment.frames) == 3
    frame_nested_depl = bus_deployment.frames[0]
    assert isinstance(frame_nested_depl, FrameNestedDeployment)
    assert frame_nested_depl.name.as_str == "SampleFrame_token0_nested"

    assert isinstance(frame_nested_depl.container, BusDeployment)
    assert frame_nested_depl.container.name.as_str == "InSampleSystem_token0"

    assert isinstance(frame_nested_depl.deploy, FrameDeployment)
    assert frame_nested_depl.deploy.name.as_str == "SampleFrame_token0"

    assert len(frame_nested_depl.nested) == 1
    pdu_nested_depl = frame_nested_depl.nested[0]
    assert isinstance(pdu_nested_depl, PduNestedDeployment)

    assert isinstance(pdu_nested_depl.container, FrameNestedDeployment)
    assert pdu_nested_depl.container.name.as_str == "SampleFrame_token0_nested"

    assert isinstance(pdu_nested_depl.deploy, PduDeployment)
    assert pdu_nested_depl.name.as_str == "SampleFrame_token0_nested1"
    assert pdu_nested_depl.deploy.name.as_str == "SampleFrame_token01"

    assert len(pdu_nested_depl.triggeringrefs) == 1
    assert isinstance(pdu_nested_depl.triggeringrefs[0], PduTriggeringDeployment)
    assert pdu_nested_depl.triggeringrefs[0].name.as_str == "SampleFrame_Triggering_InSampleSystem_token0"

    frame_nested_depl = bus_deployment.frames[1]
    assert isinstance(frame_nested_depl, FrameNestedDeployment)
    assert frame_nested_depl.name.as_str == "Payload_token0_nested"

    assert isinstance(frame_nested_depl.container, BusDeployment)
    assert frame_nested_depl.container.name.as_str == "InSampleSystem_token0"

    assert isinstance(frame_nested_depl.deploy, FrameDeployment)
    assert frame_nested_depl.deploy.name.as_str == "Payload_token0"

    assert len(frame_nested_depl.parameter_set) == 1
    assert isinstance(frame_nested_depl.parameter_set[0], DeploymentParameter)
    assert frame_nested_depl.parameter_set[0].name.as_str == "para114"
    assert frame_nested_depl.parameter_set[0].value == 2

    assert len(frame_nested_depl.nested) == 1
    pdu_nested_depl = frame_nested_depl.nested[0]
    assert isinstance(pdu_nested_depl, PduNestedDeployment)

    assert isinstance(pdu_nested_depl.container, FrameNestedDeployment)
    assert pdu_nested_depl.container.name.as_str == "Payload_token0_nested"

    assert isinstance(pdu_nested_depl.deploy, PduDeployment)
    assert pdu_nested_depl.name.as_str == "Payload_token0_nested1"
    assert pdu_nested_depl.deploy.name.as_str == "Payload_token01"

    assert len(pdu_nested_depl.triggeringrefs) == 1
    assert isinstance(pdu_nested_depl.triggeringrefs[0], PduTriggeringDeployment)
    assert pdu_nested_depl.triggeringrefs[0].name.as_str == "Payload_Triggering_InSampleSystem_token0"

    frame_nested_depl = bus_deployment.frames[2]
    assert isinstance(frame_nested_depl, FrameNestedDeployment)
    assert frame_nested_depl.name.as_str == "local_frame_nested"

    assert isinstance(frame_nested_depl.deploy, FrameDeployment)
    assert frame_nested_depl.deploy.name.as_str == "local_frame"


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
