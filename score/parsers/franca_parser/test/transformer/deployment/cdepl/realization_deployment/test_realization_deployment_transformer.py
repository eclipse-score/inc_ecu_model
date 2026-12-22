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

import sys

import pytest
from lark.exceptions import VisitError

from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.realization_deployment import Realization
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fcdl.components import (
    Component,
    Prototype,
)
from score.parsers.franca_parser.test.transformer.deployment.cdepl.realization_deployment.test_data.realization_deployment_test_data import *  # pylint: disable=W0614,W0401
from score.parsers.franca_parser.transformer.cdepl_transformer import CDEPLTransformer
from score.parsers.franca_parser.transformer.fdepl_transformer import DeploymentSpecification


@pytest.fixture(scope="module")
def device_fixture():
    realization_depl_transformer = CDEPLTransformer(
        VALID_CDEPL_CURRENT_FILE,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )

    realization_depl_transformer.transformed_trees[str(TRANSFORMED_REALIZATION_FILE.file_path)] = (
        TRANSFORMED_REALIZATION_FILE
    )

    realization_depl_transformer.transformed_trees[str(TRANSFORMED_ARCH_SPEC_FILE.file_path)] = (
        TRANSFORMED_ARCH_SPEC_FILE
    )

    realization_depl_transformer.transformed_trees[str(TRANSFORMED_DEVICE_COMPONENT_FILE.file_path)] = (
        TRANSFORMED_DEVICE_COMPONENT_FILE
    )

    realization_depl_transformer.transformed_trees[str(TRANSFORMED_SERVICE_DEPL_IMPORTED_FILE.file_path)] = (
        TRANSFORMED_SERVICE_DEPL_IMPORTED_FILE
    )

    return realization_depl_transformer


class TestRealizationDeploymentTransformFunction:
    def test_whtbox_comp_with_fqn_success(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        device_fixture.transform(VALID_REALIZATION_DEPL_WITH_FQN_WHTBOX_TREE)
        transformed_realization_depls = device_fixture.franca_file.realization_deployments
        assert len(transformed_realization_depls) == 1
        whtbox_comp = transformed_realization_depls[0].whitebox_component
        assert isinstance(whtbox_comp, Realization)
        assert whtbox_comp.name.as_str == "etoken2000"

    def test_whtbox_comp_with_uqn_success(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        device_fixture.transform(VALID_REALIZATION_DEPL_WITH_UQN_WHTBOX_TREE)
        transformed_realization_depls = device_fixture.franca_file.realization_deployments
        assert len(transformed_realization_depls) == 1
        whtbox_comp = transformed_realization_depls[0].whitebox_component
        assert isinstance(whtbox_comp, Realization)
        assert whtbox_comp.name.as_str == "etoken2000"

    def test_spec_success(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        device_fixture.transform(VALID_REALIZATION_DEPL_WITH_FQN_WHTBOX_TREE)
        transformed_realization_depls = device_fixture.franca_file.realization_deployments
        assert len(transformed_realization_depls) == 1
        spec = transformed_realization_depls[0].specification
        assert isinstance(spec, DeploymentSpecification)
        assert spec.name.as_str == "test_deployment"

    def test_target_success(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        device_fixture.transform(VALID_REALIZATION_DEPL_WITH_FQN_WHTBOX_TREE)
        transformed_realization_depls = device_fixture.franca_file.realization_deployments
        assert len(transformed_realization_depls) == 1
        target = transformed_realization_depls[0].target
        assert isinstance(target, Prototype)
        assert target.name.as_str == "IntegrationNodeBlackbox"
        device_comp = target.component_instance
        assert isinstance(device_comp, Component)
        assert device_comp.name.as_str == "IntegrationNodeBlackbox"
        assert device_comp.type == "device"

    def test_resolve_service_depl_success(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        device_fixture.transform(VALID_REALIZATION_DEPL_WITH_FQN_WHTBOX_TREE)
        transformed_realization_depls = device_fixture.franca_file.realization_deployments
        assert len(transformed_realization_depls) == 1
        blkbox_service = transformed_realization_depls[0].blackbox_service
        assert isinstance(blkbox_service, ServiceDeployment)
        assert blkbox_service.name.as_str == "NodeBlackboxDeployment"

        services = transformed_realization_depls[0].services
        assert len(services) == 1
        service = services[0]
        assert isinstance(service, ServiceDeployment)
        assert service.name.as_str == "TestApplicationDeployment"

    def test_invalid_realization_depl_failure(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        with pytest.raises(VisitError) as excinfo:
            device_fixture.transform(INVALID_REALIZATION_DEPL_WITHOUT_WHTBOX_TREE)
        assert 'Error trying to process rule "fd_model":' in str(excinfo.value)

    def test_resolve_whtbox_comp_failure(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        with pytest.raises(VisitError) as excinfo:
            device_fixture.transform(INVALID_REALIZATION_DEPL_WITH_WHTBOX_NO_TARGET_TREE)
        assert "resolve whitebox component of realization deployment: TestAppRealizationDeployment failed." in str(
            excinfo.value
        )

    def test_resolve_spec_failure(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        with pytest.raises(VisitError) as excinfo:
            device_fixture.transform(INVALID_REALIZATION_DEPL_WITH_SPEC_NO_TARGET_TREE)
        assert "resolve specification of realization deployment: TestAppRealizationDeployment failed." in str(
            excinfo.value
        )

    def test_resolve_target_failure(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        with pytest.raises(VisitError) as excinfo:
            device_fixture.transform(INVALID_REALIZATION_DEPL_WITH_NO_DEVICE_COMP_TREE)
        assert "resolve target of realization deployment: TestAppRealizationDeployment failed." in str(excinfo.value)

    def test_resolve_service_depl_failure(self, device_fixture):
        device_fixture.franca_file.realization_deployments.clear()
        with pytest.raises(VisitError) as excinfo:
            device_fixture.transform(INVALID_REALIZATION_DEPL_WITH_SVC_DEPL_NO_TARGET_TREE)
        assert (
            "resolve service TestApplicationDeploymentFake of realization deployment: TestAppRealizationDeployment failed."
            in str(excinfo.value)
        )


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
