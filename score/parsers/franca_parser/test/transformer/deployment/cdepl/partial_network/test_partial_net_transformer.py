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
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    PartialNetworkBasicDeployment,
    PartialNetworkFunctionalDeployment,
)
from score.parsers.franca_parser.test.transformer.deployment.cdepl.partial_network.test_data.partial_net_transformer_data import *  # pylint: disable=W0614,W0401
from score.parsers.franca_parser.transformer.cdepl_transformer import CDEPLTransformer
from score.parsers.franca_parser.transformer.fdepl_transformer import *  # pylint: disable=W0614,W0401


@pytest.fixture(scope="module")
def partial_network_transformer_fixture():
    cdepl_file = copy.deepcopy(CDEPL_FILE)
    cdepl_transformer = CDEPLTransformer(cdepl_file, _deployment_property_applier=DeploymentPropertyApplier())
    cdepl_transformer.transform(PARTIAL_NET_CDEPL)
    return cdepl_file


# pylint: disable=R0915
def test_partial_net_transform_success(partial_network_transformer_fixture):
    assert len(partial_network_transformer_fixture.partial_network_sets) == 1

    partial_set = partial_network_transformer_fixture.partial_network_sets[0]
    assert partial_set.name.as_str == "partialNetworks"
    assert len(partial_set.members) == 4

    assert isinstance(partial_set.members[0], PartialNetworkBasicDeployment)
    assert partial_set.members[0].name.as_str == "token8"
    assert partial_set.members[0].value == 2

    assert isinstance(partial_set.members[1], PartialNetworkBasicDeployment)
    assert partial_set.members[1].name.as_str == "token9"
    assert not partial_set.members[1].value

    assert isinstance(partial_set.members[2], PartialNetworkFunctionalDeployment)
    assert partial_set.members[2].name.as_str == "token10"
    assert not partial_set.members[2].value

    assert isinstance(partial_set.members[3], PartialNetworkFunctionalDeployment)
    assert partial_set.members[3].name.as_str == "token11"
    assert partial_set.members[3].value == 8


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
