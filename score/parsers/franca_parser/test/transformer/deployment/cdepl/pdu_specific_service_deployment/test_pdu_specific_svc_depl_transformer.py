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

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.port_deployments import (
    SignalReceivePortDeployment,
    SignalSendPortDeployment,
)
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.test.transformer.deployment.cdepl.pdu_specific_service_deployment.test_data.pdu_specific_svc_depl_test_data import *  # pylint: disable=wildcard-import,unused-wildcard-import
from score.parsers.franca_parser.transformer.pdu_cdepl_transformer import PduCdeplTransformer


@pytest.fixture(scope="module")
def svc_depl_transformer_fixture():
    svc_depl_file = copy.deepcopy(SVC_DEPL_FILE)
    pdu_transformer = PduCdeplTransformer(
        franca_file=svc_depl_file,
        transformed_trees={
            str(SPEC_FILE.file_path): SPEC_FILE,
            str(token0_SPEC_FILE.file_path): token0_SPEC_FILE,
            str(DVC_COMP_FILE.file_path): DVC_COMP_FILE,
        },
        _deployment_property_applier=DeploymentPropertyApplier(),
    )
    pdu_transformer.transform(SVC_DEPL_FILE_TREE)
    return svc_depl_file


def test_svc_depl_with_signal_port_transform_success(svc_depl_transformer_fixture):
    svc_depl_transformer_fixture: PduCdeplFile
    assert len(svc_depl_transformer_fixture.service_deployments) == 1
    svc_depl: ServiceDeployment = svc_depl_transformer_fixture.service_deployments[0]

    assert svc_depl.specification.name.as_str == "test_deployment"
    assert svc_depl.name.as_str == "SampleNode_Service"

    assert len(svc_depl.port_deployments) == 2
    send_port_depl = svc_depl.port_deployments[0]
    assert isinstance(send_port_depl, SignalSendPortDeployment)
    assert send_port_depl.name.as_str == "Testtoken0_Tx_01_TxPort_token0"
    assert send_port_depl.target.name.as_str == "Testtoken0_Tx_01_TxPort"
    assert send_port_depl.container.name.as_str == "SampleNode_Service"
    assert len(send_port_depl.parameter_set) == 1
    assert send_port_depl.parameter_set[0].name.as_str == "para139"
    assert send_port_depl.parameter_set[0].value == '"someValue"'
    assert len(send_port_depl.signal_mappings) == 1
    assert send_port_depl.signal_mappings[0].signal == "test_signal_1"
    assert len(send_port_depl.signal_mappings[0].parameter_set) == 1
    assert send_port_depl.signal_mappings[0].parameter_set[0].name.as_str == "para139"
    assert send_port_depl.signal_mappings[0].parameter_set[0].value == '"someValue"'

    receive_port_depl = svc_depl.port_deployments[1]
    assert isinstance(receive_port_depl, SignalReceivePortDeployment)
    assert receive_port_depl.name.as_str == "Testtoken0_Rx_01_RxPort_token0"
    assert receive_port_depl.target.name.as_str == "Testtoken0_Rx_01_RxPort"
    assert receive_port_depl.container.name.as_str == "SampleNode_Service"
    assert len(receive_port_depl.parameter_set) == 1
    assert receive_port_depl.parameter_set[0].name.as_str == "para139"
    assert receive_port_depl.parameter_set[0].value == '"someValue"'
    assert len(receive_port_depl.pdu_mappings) == 1
    assert receive_port_depl.pdu_mappings[0].pdu == "test_pdu_1"
    assert len(receive_port_depl.pdu_mappings[0].parameter_set) == 1
    assert receive_port_depl.pdu_mappings[0].parameter_set[0].name.as_str == "para139"
    assert receive_port_depl.pdu_mappings[0].parameter_set[0].value == '"someValue"'


def test_signal_port_depl_target_resolve_error():
    dvc_comp = copy.deepcopy(DVC_COMP)
    dvc_comp.ports.clear()
    root_comp = copy.deepcopy(ROOT_COMP)
    root_comp.prototypes[0].component_instance = dvc_comp
    dvc_comp_file = copy.deepcopy(DVC_COMP_FILE)
    dvc_comp_file.components = [dvc_comp, root_comp]
    svc_depl_file = copy.deepcopy(SVC_DEPL_FILE)
    pdu_transformer = PduCdeplTransformer(
        franca_file=svc_depl_file,
        transformed_trees={
            str(SPEC_FILE.file_path): SPEC_FILE,
            str(token0_SPEC_FILE.file_path): token0_SPEC_FILE,
            str(DVC_COMP_FILE.file_path): dvc_comp_file,
        },
        _deployment_property_applier=DeploymentPropertyApplier(),
    )
    with pytest.raises(VisitError) as excinfo:
        invalid_port = FullyQualifiedName(root=[ValidIdentifier(root="Testtoken0_Tx_01_TxPort")])
        pdu_transformer.transform(SVC_DEPL_FILE_TREE)
    assert f"Referenced port {invalid_port} not found" in str(excinfo.value)


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
