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
    PduMultiplexDeployment,
    PduSecuredDeployment,
    SignalDeployment,
    SignalNestedDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.test.transformer.deployment.cdepl.pdu_deployment.test_data.pdu_depl_transformer_data import *  # pylint: disable=wildcard-import,unused-wildcard-import
from score.parsers.franca_parser.test.transformer.deployment.cdepl.pdu_deployment.test_data.pdu_triggering_depl_transformer_data import (
    SIGNAL_FILE,
)
from score.parsers.franca_parser.transformer.fdepl_transformer import *  # pylint: disable=W0614,W0401
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer


@pytest.fixture(scope="module")
def pdu_deployment_transformer_fixture():
    pdu_deployment_file = copy.deepcopy(PDU_DEPL_FILE)
    pdu_transformer = PduCdeplTransformer(
        pdu_deployment_file,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    # resolve imported pdu deployment
    pdu_transformer.transformed_trees[str(SIGNAL_DEPL_FILE.file_path)] = SIGNAL_DEPL_FILE

    # resolve imported pdu
    pdu_transformer.transformed_trees[str(PDU_FILE.file_path)] = PDU_FILE

    # resolve imported signal
    pdu_transformer.transformed_trees[str(SIGNAL_FILE.file_path)] = SIGNAL_FILE

    # resolve imported pdu deployment
    pdu_transformer.transformed_trees[str(OUTER_SRC_PDU_DEPL_FILE.file_path)] = OUTER_SRC_PDU_DEPL_FILE

    # resolve spec
    pdu_transformer.transformed_trees[str(SPEC_FILE.file_path)] = SPEC_FILE

    pdu_transformer.transform(PDU_DEPL_TREE)
    return {
        "pdu_deployments": list(pdu_deployment_file.pdu_deployments.values()),
        "pdu_multiplex_deployments": list(pdu_deployment_file.pdu_multiplex_deployments.values()),
        "pdu_secured_deployments": list(pdu_deployment_file.pdu_secured_deployments.values()),
    }


# pylint: disable=R0915
def test_pdu_depl_transform_success(pdu_deployment_transformer_fixture):
    assert len(pdu_deployment_transformer_fixture["pdu_deployments"]) == 1

    pdu_deployment = pdu_deployment_transformer_fixture["pdu_deployments"][0]
    assert isinstance(pdu_deployment, PduDeployment)
    assert pdu_deployment.name.as_str == "SamplePdu_token0"

    assert isinstance(pdu_deployment.specification, DeploymentSpecification)
    assert pdu_deployment.specification.name.as_str == "token0"

    assert isinstance(pdu_deployment.target, FSigPdu)
    assert pdu_deployment.target.name.as_str == "Payload"

    assert isinstance(pdu_deployment.container, PduCdeplFile)
    assert pdu_deployment.container.namespace.as_str == "example.sample.Pdus"
    assert pdu_deployment.container.file_path == "pdus_token0.cdepl"

    assert len(pdu_deployment.parameter_set) == 3
    assert isinstance(pdu_deployment.parameter_set[0], DeploymentParameter)
    assert pdu_deployment.parameter_set[0].name.as_str == "para02"
    assert pdu_deployment.parameter_set[0].value == 29

    assert isinstance(pdu_deployment.parameter_set[1], DeploymentParameter)
    assert pdu_deployment.parameter_set[1].name.as_str == "para04"
    assert pdu_deployment.parameter_set[1].value == 6

    assert isinstance(pdu_deployment.parameter_set[2], DeploymentParameter)
    assert pdu_deployment.parameter_set[2].name.as_str == "para05"
    assert pdu_deployment.parameter_set[2].value.as_str == "profile_1a"

    assert len(pdu_deployment.signal_deployments) == 1
    signal_nested_depl = pdu_deployment.signal_deployments[0]
    assert isinstance(signal_nested_depl, SignalNestedDeployment)
    assert signal_nested_depl.name.as_str == "SignalNestedDepl1"

    assert signal_nested_depl.container.name.as_str == "SamplePdu_token0"

    assert len(signal_nested_depl.parameter_set) == 1
    assert signal_nested_depl.parameter_set[0].name.as_str == "para1"
    assert signal_nested_depl.parameter_set[0].value == '"value1"'

    assert isinstance(signal_nested_depl.deploy, SignalDeployment)
    assert signal_nested_depl.deploy.name.as_str == "PayloadByte1_token0"


# pylint: disable=R0915
def test_pdu_multiplex_depl_transform_success(pdu_deployment_transformer_fixture):
    assert len(pdu_deployment_transformer_fixture["pdu_multiplex_deployments"]) == 1
    pdu_multiplex_depl = pdu_deployment_transformer_fixture["pdu_multiplex_deployments"][0]
    assert isinstance(pdu_multiplex_depl, PduMultiplexDeployment)
    assert pdu_multiplex_depl.name.as_str == "SampleStatusSignal1_token0"

    assert isinstance(pdu_multiplex_depl.specification, DeploymentSpecification)
    assert pdu_multiplex_depl.specification.name.as_str == "token0"

    assert isinstance(pdu_multiplex_depl.target, FSigPdu)
    assert pdu_multiplex_depl.target.name.as_str == "SampleStatusSignal1"

    assert isinstance(pdu_multiplex_depl.container, PduCdeplFile)
    assert pdu_multiplex_depl.container.namespace.as_str == "example.sample.Pdus"
    assert pdu_multiplex_depl.container.file_path == "pdus_token0.cdepl"

    assert len(pdu_multiplex_depl.parameter_set) == 1
    assert isinstance(pdu_multiplex_depl.parameter_set[0], DeploymentParameter)
    assert pdu_multiplex_depl.parameter_set[0].name.as_str == "para03"
    assert pdu_multiplex_depl.parameter_set[0].value == 64

    assert len(pdu_multiplex_depl.pdurefs) == 2
    assert isinstance(pdu_multiplex_depl.pdurefs[0], PduDeployment)
    assert pdu_multiplex_depl.pdurefs[0].name.as_str == "SamplePdu_token0"

    assert isinstance(pdu_multiplex_depl.pdurefs[1], PduDeployment)
    assert pdu_multiplex_depl.pdurefs[1].name.as_str == "OUTER_token0"


# pylint: disable=R0915
def test_pdu_secured_depl_transform_success(pdu_deployment_transformer_fixture):
    assert len(pdu_deployment_transformer_fixture["pdu_secured_deployments"]) == 2
    cur_pdu_secured_depl = pdu_deployment_transformer_fixture["pdu_secured_deployments"][0]
    assert isinstance(cur_pdu_secured_depl, PduSecuredDeployment)

    assert cur_pdu_secured_depl.name.as_str == "SampleCounterMessage_token0"

    assert isinstance(cur_pdu_secured_depl.secpayload, PduDeployment)
    assert cur_pdu_secured_depl.secpayload.name.as_str == "SamplePdu_token0"

    assert len(cur_pdu_secured_depl.parameter_set) == 1
    assert isinstance(cur_pdu_secured_depl.parameter_set[0], DeploymentParameter)
    assert cur_pdu_secured_depl.parameter_set[0].name.as_str == "para09"
    assert cur_pdu_secured_depl.parameter_set[0].value.as_str == "other"

    assert len(cur_pdu_secured_depl.signal_deployments) == 1
    signal_nested_depl = cur_pdu_secured_depl.signal_deployments[0]
    assert isinstance(signal_nested_depl, SignalNestedDeployment)
    assert signal_nested_depl.name.as_str == "SignalNestedDepl2"

    assert signal_nested_depl.container.name.as_str == "SampleCounterMessage_token0"

    assert len(signal_nested_depl.parameter_set) == 1
    assert signal_nested_depl.parameter_set[0].name.as_str == "para2"
    assert signal_nested_depl.parameter_set[0].value == '"value2"'

    assert isinstance(signal_nested_depl.deploy, SignalDeployment)
    assert signal_nested_depl.deploy.name.as_str == "PayloadByte1_token0"

    cur_pdu_secured_depl = pdu_deployment_transformer_fixture["pdu_secured_deployments"][1]
    assert isinstance(cur_pdu_secured_depl, PduSecuredDeployment)
    assert cur_pdu_secured_depl.name.as_str == "SampleCounterMessage_token02"

    assert isinstance(cur_pdu_secured_depl.secpayload, PduDeployment)
    assert cur_pdu_secured_depl.secpayload.name.as_str == "OUTER_token0"


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
