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
from score.parsers.franca_parser.model.cdepl.device_deployment import *
from score.parsers.franca_parser.test.transformer.deployment.cdepl.pdu_migration_deployment.test_data.pdu_device_depl_data import *
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer


@pytest.fixture(scope="module")
def pdu_device_transformer_fixture():
    pdu_deployment_file = copy.deepcopy(DEPL_FILE)
    pdu_transformer = PduCdeplTransformer(
        pdu_deployment_file,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    # resolve imported pdu deployment
    pdu_transformer.transformed_trees[str(FCDL_FILE.file_path)] = FCDL_FILE

    # resolve spec
    pdu_transformer.transformed_trees[str(SPEC_FILE.file_path)] = SPEC_FILE

    pdu_transformer.transform(DEPL_TREE)
    return pdu_deployment_file


@pytest.fixture(scope="module")
def pdu_spec_transformer_fixture():
    pdu_spec_file = copy.deepcopy(DEPL_FILE)
    spec_transformer = PduCdeplTransformer(
        pdu_spec_file,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    spec_transformer.transform(SPEC_TREE)
    return pdu_spec_file


class TestDeviceDeployment:
    def test_device_depl(self, pdu_device_transformer_fixture):
        assert len(pdu_device_transformer_fixture.device_deployments) == 1
        assert isinstance(pdu_device_transformer_fixture.device_deployments[0], DeviceDeployment)
        assert pdu_device_transformer_fixture.device_deployments[0].name.as_str == "SampleNode_Device"
        device_depl = pdu_device_transformer_fixture.device_deployments[0]
        assert len(device_depl.adapter_deployments) == 1

    def test_service_depl(self, pdu_device_transformer_fixture):
        assert len(pdu_device_transformer_fixture.service_deployments) == 1
        assert isinstance(pdu_device_transformer_fixture.service_deployments[0], ServiceDeployment)
        assert pdu_device_transformer_fixture.service_deployments[0].name.as_str == "SampleServerAppDeployment"

    def test_aep_group_deployments(self, pdu_device_transformer_fixture):
        assert len(pdu_device_transformer_fixture.aep_group_deployments) == 1
        assert isinstance(pdu_device_transformer_fixture.aep_group_deployments[0], AEpGroupDeployment)
        assert pdu_device_transformer_fixture.aep_group_deployments[0].name.as_str == "SampleEndpointGroup"

    def test_cluster_deployments(self, pdu_device_transformer_fixture):
        assert len(pdu_device_transformer_fixture.cluster_deployments) == 1
        assert isinstance(pdu_device_transformer_fixture.cluster_deployments[0], ClusterDeployment)
        assert pdu_device_transformer_fixture.cluster_deployments[0].name.as_str == "some_Cluster"

    def test_channel_deployments(self, pdu_device_transformer_fixture):
        assert len(pdu_device_transformer_fixture.channel_deployments) == 1
        assert isinstance(pdu_device_transformer_fixture.channel_deployments[0], ChannelDeployment)
        assert pdu_device_transformer_fixture.channel_deployments[0].name.as_str == "some_Channel"

    def test_spec(self, pdu_spec_transformer_fixture):
        assert len(pdu_spec_transformer_fixture.specifications) == 2
        assert isinstance(pdu_spec_transformer_fixture.specifications[0], DeploymentSpecification)
        assert pdu_spec_transformer_fixture.specifications[0].name.as_str == "test_deployment"


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
