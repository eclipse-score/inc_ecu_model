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
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduDeployment,
    PduTimingCyclicDeployment,
    PduTimingEventDeployment,
    PduTimingRequestDeployment,
    PduTriggeringDeployment,
    SignalDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.test.transformer.deployment.cdepl.pdu_deployment.test_data.pdu_depl_transformer_data import *  # pylint: disable=wildcard-import,unused-wildcard-import
from score.parsers.franca_parser.test.transformer.deployment.cdepl.pdu_deployment.test_data.pdu_triggering_depl_transformer_data import *  # pylint: disable=wildcard-import,unused-wildcard-import
from score.parsers.franca_parser.transformer.fdepl_transformer import *  # pylint: disable=W0614,W0401
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer


@pytest.fixture(scope="module")
def pdu_triggering_deployment_transformer_fixture():
    pdu_triggering_deployment_file = copy.deepcopy(PDU_TIMING_DEPL_FILE)
    pdu_transformer = PduCdeplTransformer(
        pdu_triggering_deployment_file,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    # resolve signal
    pdu_transformer.transformed_trees[str(SIGNAL_FILE.file_path)] = SIGNAL_FILE

    # resolve partial network
    pdu_transformer.transformed_trees[str(PARTIAL_NETWORK_FILE.file_path)] = PARTIAL_NETWORK_FILE

    # resolve imported signal deployment
    pdu_transformer.transformed_trees[str(SIGNAL_DEPL_OUTER_FILE.file_path)] = SIGNAL_DEPL_OUTER_FILE

    # resolve imported pdu deployment
    pdu_transformer.transformed_trees[str(OUTER_SRC_PDU_DEPL_FILE.file_path)] = OUTER_SRC_PDU_DEPL_FILE

    # resolve imported pdu
    pdu_transformer.transformed_trees[str(PDU_FILE.file_path)] = PDU_FILE

    # resolve spec
    pdu_transformer.transformed_trees[str(SPEC_FILE.file_path)] = SPEC_FILE

    pdu_transformer.transform(PDU_TIMING_DEPL_TREE)
    return pdu_triggering_deployment_file


# pylint: disable=R0915
def test_pdu_triggering_depl_transform_success(pdu_triggering_deployment_transformer_fixture):
    pdu_triggering_depls_list = list(pdu_triggering_deployment_transformer_fixture.pdu_triggering_deployments.values())
    assert len(pdu_triggering_depls_list) == 2

    pdu_triggering_deployment = pdu_triggering_depls_list[0]

    assert isinstance(pdu_triggering_deployment.container, PduCdeplFile)
    assert pdu_triggering_deployment.container.namespace.as_str == "example.sample.Pdus"
    assert pdu_triggering_deployment.container.file_path == "pdus_triggerings_token0.cdepl"

    assert isinstance(pdu_triggering_deployment.specification, DeploymentSpecification)
    assert pdu_triggering_deployment.specification.name.as_str == "token0"

    assert isinstance(pdu_triggering_deployment, PduTriggeringDeployment)
    assert pdu_triggering_deployment.name.as_str == "SamplePdu_Triggering_InSampleSystem_token0"
    assert isinstance(pdu_triggering_deployment.pduref, PduDeployment)
    assert pdu_triggering_deployment.pduref.name.as_str == "SamplePdu_token0"

    assert len(pdu_triggering_deployment.timings) == 3
    timing_cyclic = pdu_triggering_deployment.timings[0]
    assert isinstance(timing_cyclic, PduTimingCyclicDeployment)
    assert timing_cyclic.name.as_str == "TimingA"
    assert not timing_cyclic.conditional

    assert isinstance(timing_cyclic.container, PduTriggeringDeployment)
    assert timing_cyclic.container.name.as_str == "SamplePdu_Triggering_InSampleSystem_token0"

    assert len(timing_cyclic.parameter_set) == 1
    assert isinstance(timing_cyclic.parameter_set[0], DeploymentParameter)
    assert timing_cyclic.parameter_set[0].name.as_str == "para06"
    assert timing_cyclic.parameter_set[0].value == 40

    timing_event = pdu_triggering_deployment.timings[1]
    assert isinstance(timing_event, PduTimingEventDeployment)
    assert timing_event.name.as_str == "TimingB"

    assert isinstance(timing_event.container, PduTriggeringDeployment)
    assert timing_event.container.name.as_str == "SamplePdu_Triggering_InSampleSystem_token0"

    assert len(timing_event.parameter_set) == 1
    assert isinstance(timing_event.parameter_set[0], DeploymentParameter)
    assert timing_event.parameter_set[0].name.as_str == "para07"
    assert timing_event.parameter_set[0].value == 100

    assert len(timing_event.signal_deployments) == 3
    assert isinstance(timing_event.signal_deployments[0], SignalDeployment)
    assert timing_event.signal_deployments[0].name.as_str == "SampleConfigurationSignal_token0"
    assert timing_event.signal_deployments[1].name.as_str == "SampleLimitSignal_token0"
    assert timing_event.signal_deployments[2].name.as_str == "PayloadByte1_token0"

    assert len(timing_event.signals) == 3
    assert isinstance(timing_event.signals[0], FSigSignal)
    assert timing_event.signals[0].name.as_str == "PayloadByte1"
    assert timing_event.signals[1].name.as_str == "PayloadByte2"
    assert timing_event.signals[2].name.as_str == "PayloadByte3"

    assert len(timing_event.signal_deployments[2].activations) == 1
    assert timing_event.signal_deployments[2].activations[0].partial_network_set.name.as_str == "partialNetworks"

    signal_depls_list = list(pdu_triggering_deployment_transformer_fixture.signal_deployments.values())
    assert len(signal_depls_list) == 1
    signal_depl = signal_depls_list[0]
    assert signal_depl.name.as_str == "PayloadByte1_token0"
    assert len(signal_depl.activations) == 1
    assert signal_depl.activations[0].partial_network_set.name.as_str == "partialNetworks"

    timing_request = pdu_triggering_deployment.timings[2]
    assert isinstance(timing_request, PduTimingRequestDeployment)
    assert timing_request.name.as_str == "Request"

    assert isinstance(timing_request.container, PduTriggeringDeployment)
    assert timing_request.container.name.as_str == "SamplePdu_Triggering_InSampleSystem_token0"

    assert len(timing_request.parameter_set) == 1

    pdu_triggering_deployment = pdu_triggering_depls_list[1]
    assert pdu_triggering_deployment.name.as_str == "OUTER_Triggering_token0"
    assert isinstance(pdu_triggering_deployment.pduref, PduDeployment)
    assert pdu_triggering_deployment.pduref.name.as_str == "OUTER_token0"

    timing_cyclic = pdu_triggering_deployment.timings[0]
    assert isinstance(timing_cyclic, PduTimingCyclicDeployment)
    assert timing_cyclic.name.as_str == "TimingC"
    assert timing_cyclic.conditional


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
