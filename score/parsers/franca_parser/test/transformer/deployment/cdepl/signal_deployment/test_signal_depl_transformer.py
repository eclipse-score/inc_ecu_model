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
from lark.exceptions import VisitError

from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    AbstractPartialNetworkDeployment,
    ActivePartialNetworkDeploymentSet,
    PartialNetworkDeploymentRef,
    PartialNetworkDeploymentSet,
)
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import (
    SignalDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.test.transformer.deployment.cdepl.signal_deployment.test_data.signal_depl_transformer_data import *  # pylint: disable=wildcard-import,unused-wildcard-import
from score.parsers.franca_parser.transformer.fdepl_transformer import *  # pylint: disable=W0614,W0401
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer


@pytest.fixture(scope="module")
def signal_deployment_transformer_fixture():
    signal_deployment_file = copy.deepcopy(SIGNAL_DEPL_FILE)
    pdu_transformer = PduCdeplTransformer(
        signal_deployment_file,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    pdu_transformer.transformed_trees[str(SPEC_FILE.file_path)] = SPEC_FILE

    # resolve signal
    pdu_transformer.transformed_trees[str(SIGNAL_FILE.file_path)] = SIGNAL_FILE

    # resolve partial network
    pdu_transformer.transformed_trees[str(PARTIAL_NETWORK_FILE.file_path)] = PARTIAL_NETWORK_FILE

    pdu_transformer.transform(SIGNAL_DEPL)
    return signal_deployment_file


# pylint: disable=R0915
def test_signal_depl_transform_success(signal_deployment_transformer_fixture):
    signal_depls_list = list(signal_deployment_transformer_fixture.signal_deployments.values())
    assert len(signal_depls_list) == 1

    signal_deployment = signal_depls_list[0]
    assert isinstance(signal_deployment, SignalDeployment)
    assert signal_deployment.name.as_str == "PayloadByte1_token0"

    assert isinstance(signal_deployment.specification, DeploymentSpecification)
    assert signal_deployment.specification.name.as_str == "token0"

    assert isinstance(signal_deployment.target, FSigSignal)
    assert signal_deployment.target.name.as_str == "PayloadByte1"

    assert isinstance(signal_deployment.container, PduCdeplFile)
    assert signal_deployment.container.namespace.as_str == "example.sample.signals"
    assert signal_deployment.container.file_path == "signal_depl.cdepl"

    assert len(signal_deployment.parameter_set) == 1
    assert isinstance(signal_deployment.parameter_set[0], DeploymentParameter)
    assert signal_deployment.parameter_set[0].name.as_str == "para126"
    assert signal_deployment.parameter_set[0].value == '"signal_value"'

    assert len(signal_deployment.activations) == 1
    active_partial_network_set = signal_deployment.activations[0]
    assert isinstance(active_partial_network_set, ActivePartialNetworkDeploymentSet)

    assert isinstance(active_partial_network_set.container, SignalDeployment)
    assert active_partial_network_set.container.name.as_str == "PayloadByte1_token0"

    assert len(active_partial_network_set.partial_network_refs) == 3
    partial_network_ref = active_partial_network_set.partial_network_refs[0]
    assert isinstance(partial_network_ref, PartialNetworkDeploymentRef)
    assert partial_network_ref.name.as_str == "SAMPLE_READY_ON"

    # TBD: resolver 2nd layer for partial network deployment
    # assert isinstance(partial_network_ref.partial_network, AbstractPartialNetworkDeployment)
    # assert partial_network_ref.partial_network.name.as_str == 'SAMPLE_READY_ON'

    partial_network_ref = active_partial_network_set.partial_network_refs[1]
    assert isinstance(partial_network_ref, PartialNetworkDeploymentRef)
    assert partial_network_ref.name.as_str == "token8"

    # assert isinstance(partial_network_ref.partial_network, AbstractPartialNetworkDeployment)
    # assert partial_network_ref.partial_network.name.as_str == 'token8'

    partial_network_ref = active_partial_network_set.partial_network_refs[2]
    assert isinstance(partial_network_ref, PartialNetworkDeploymentRef)
    assert partial_network_ref.name.as_str == "token9"

    # assert isinstance(partial_network_ref.partial_network, AbstractPartialNetworkDeployment)
    # assert partial_network_ref.partial_network.name.as_str == 'token9'

    partial_network_set = active_partial_network_set.partial_network_set
    assert isinstance(partial_network_set, PartialNetworkDeploymentSet)
    assert partial_network_set.name.as_str == "partialNetworks"
    assert len(partial_network_set.members) == 1
    assert isinstance(partial_network_set.members[0], AbstractPartialNetworkDeployment)
    assert partial_network_set.members[0].name.as_str == "member1"


# pylint: disable=R0915
def test_signal_depl_partial_net_resolve_fail():
    signal_deployment_file = copy.deepcopy(SIGNAL_DEPL_FILE)
    pdu_transformer = PduCdeplTransformer(
        signal_deployment_file,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    pdu_transformer.transformed_trees[str(SPEC_FILE.file_path)] = SPEC_FILE

    # resolve signal
    pdu_transformer.transformed_trees[str(SIGNAL_FILE.file_path)] = SIGNAL_FILE

    with pytest.raises(VisitError) as excinfo:
        pdu_transformer.transform(SIGNAL_DEPL)
    assert (
        f"Referenced partial_network_sets partialNetworks in file {signal_deployment_file.file_path} not found"
        in str(excinfo.value)
    )


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
