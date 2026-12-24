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
from unittest.mock import Mock

import pytest

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fcdl.components import ComponentType
from score.parsers.franca_parser.model.fcdl.ports import FCPortType
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.model.fdepl.interface_deployment import EventGroupReference
from score.parsers.franca_parser.model.franca_file import ImportedNamespace
from score.parsers.franca_parser.test.transformer.deployment.cdepl.service_deployment.test_data.test_data_svc_depl import *  # pylint: disable=wildcard-import, unused-wildcard-import
from score.parsers.franca_parser.transformer.cdepl_transformer import CDEPLTransformer
from score.parsers.franca_parser.transformer.resolver.cdepl_helpers import (
    get_referenced_component,
    get_referenced_port,
    resolve_referenced_event_groups,
)
from score.parsers.franca_parser.transformer.resolver.util_helpers import resolve_element


@pytest.fixture(scope="function")
def setup_cdepl_model_fixture():
    valid_test_data = CDeplModelTestData()
    valid_transformer = CDEPLTransformer(
        franca_file=ComponentDeploymentModel(
            file_path="",
            namespace=None,
            imported_files=[
                ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
            ],
        ),
        transformed_trees={
            FCDL_IMPORT_PATH: valid_fcdl_import,
            BASE_FDEPL_IMPORT_PATH: valid_base_spec_import,
            FDEPL_IMPORT_PATH: valid_spec_import,
        },
        _deployment_property_applier=Mock(spec=DeploymentPropertyApplier),
    )
    valid_transformer._resolver.resolve_interface_deployment_elements = Mock()
    return {"valid_test_data": valid_test_data, "valid_transformer": valid_transformer}


# pylint: disable=too-many-nested-blocks
def assert_instances_equal(instance1, instance2):
    # Check if both instances have the same class
    assert instance1.__class__ == instance2.__class__, "Different classes"

    if isinstance(instance1, dict) and isinstance(instance2, dict):
        # If the values are of dict type, assert keys and values
        for key1, value1 in instance1.items():
            for key2, value2 in instance2.items():
                assert key1 == key2
                assert_instances_equal(value1, value2)
    else:
        if (isinstance(instance1, FCPortType) and isinstance(instance2, FCPortType)) or (
            isinstance(instance1, ComponentType) and isinstance(instance2, ComponentType)
        ):
            assert instance1 == instance2, f"Attribute does not match: {instance1} vs {instance2}"
        else:
            # Compare attributes while handling the special case for the container attribute
            for attr in vars(instance1):
                value1 = getattr(instance1, attr)
                value2 = getattr(instance2, attr)

                if attr in ["container", "_container"]:
                    if value1 is not None and value2 is not None:
                        assert value1.__class__ == value2.__class__, "Different classes"
                        assert value1.name == value2.name, (
                            f"Container names do not match: {value1.name} vs {value2.name}"
                        )
                # If both are instances of any class, recursively compare them
                else:
                    if isinstance(value1, (list, tuple, set)):
                        # If the values are collections, compare each item
                        assert len(value1) == len(value2), f"Length mismatch for attribute '{attr}'"
                        for data1, data2 in zip(value1, value2):
                            assert_instances_equal(data1, data2)
                    elif hasattr(value1, "__dict__") and hasattr(value2, "__dict__"):
                        # If the values have a __dict__ attribute (indicating they are objects), recursively compare
                        assert_instances_equal(value1, value2)
                    else:
                        # General equality check
                        assert value1 == value2, f"Attribute '{attr}' does not match: {value1} vs {value2}"


class TestCDeplModel:
    def test_service_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_service_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_depl_spec_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_depl_spec_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_component_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_component_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_tc_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_tc_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_interface_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_interface_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_device_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_device_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_aep_group_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_aep_group_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_channel_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_channel_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_cluster_depl_model(self, setup_cdepl_model_fixture):
        test_data = setup_cdepl_model_fixture["valid_test_data"].get_cluster_depl_test_data()
        result = setup_cdepl_model_fixture["valid_transformer"].fd_model(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_referenced_component_instance_not_found(self, setup_cdepl_model_fixture):
        valid_transformer = setup_cdepl_model_fixture["valid_transformer"]
        invalid_target = FullyQualifiedName(root=[ValidIdentifier(root="invalid_component_instance")])
        invalid_target_rc = FullyQualifiedName(
            root=[ValidIdentifier(root="TestSystem"), ValidIdentifier(root="invalid_component_instance")]
        )
        with pytest.raises(ValueError) as ctx:
            get_referenced_component(valid_transformer.transformed_trees, invalid_target, valid_transformer.franca_file)
        assert f"Referenced component instance {invalid_target} is invalid" in str(ctx)

        with pytest.raises(ValueError) as ctx:
            get_referenced_component(
                valid_transformer.transformed_trees, invalid_target_rc, valid_transformer.franca_file
            )
        assert f"Referenced component instance {invalid_target_rc} not found" in str(ctx)

    def test_referenced_port_not_found(self):
        invalid_port = FullyQualifiedName(root=[ValidIdentifier(root="invalid_port")])
        with pytest.raises(ValueError) as ctx:
            get_referenced_port(invalid_port, valid_service_component)
        assert f"Referenced port {invalid_port} not found" in str(ctx)

    def test_referenced_interface_deployment_not_found(self, setup_cdepl_model_fixture):
        valid_transformer = setup_cdepl_model_fixture["valid_transformer"]
        invalid_fd_interface = FullyQualifiedName(root=[ValidIdentifier(root="invalid_fd_interface")])
        assert (
            resolve_element(
                invalid_fd_interface,
                valid_transformer.franca_file,
                valid_transformer.transformed_trees,
                ["depl"],
                "interface_deployments",
            )
            is None
        )

    def test_referenced_event_group_not_found(self, setup_cdepl_model_fixture):
        with pytest.raises(ValueError) as ctx:
            valid_transformer = setup_cdepl_model_fixture["valid_transformer"]
            resolve_referenced_event_groups(invalid_event_group_ref, valid_fd_interface, valid_transformer.franca_file)
        assert (
            f"Referenced event group {invalid_event_group_ref.used_event_groups[0]} in file {valid_transformer.franca_file.file_path} not found"
            in str(ctx)
        )


class TestServiceDeployment:
    valid_test_data = None
    valid_transformer = None

    @pytest.fixture(autouse=True)
    def init_service_deployment_test_data(self):
        self.valid_test_data = ValidFdServiceElements()
        self.valid_transformer = CDEPLTransformer(
            franca_file=ComponentDeploymentModel(
                file_path="",
                namespace=None,
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
            ),
            transformed_trees={
                FCDL_IMPORT_PATH: valid_fcdl_import,
                BASE_FDEPL_IMPORT_PATH: valid_base_spec_import,
                FDEPL_IMPORT_PATH: valid_spec_import,
            },
            _deployment_property_applier=DeploymentPropertyApplier(),
        )

    def test_service_deployment(self):
        test_data = self.valid_test_data.get_svc_depl_test_data()
        annotation, condition, specification, *service_elements = test_data.input
        service = self.valid_transformer.fd_service(*service_elements)
        result = self.valid_transformer.fd_general(annotation, condition, specification, service)
        assert_instances_equal(test_data.expected_result, result)

    def test_overwritable_root_element(self):
        test_data = ServiceDeployment(name="someSvcDeployment")
        result = self.valid_transformer.fd_overwritable_root_element(test_data)
        assert test_data == result


class TestPortDeployment:
    valid_test_data = None
    valid_transformer = None

    @pytest.fixture(autouse=True)
    def init_port_deployment_test_data(self):
        self.valid_test_data = ValidFdServiceElements()
        self.valid_transformer = CDEPLTransformer(
            franca_file=ComponentDeploymentModel(
                file_path="",
                namespace=None,
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
            ),
            transformed_trees={
                FCDL_IMPORT_PATH: valid_fcdl_import,
                BASE_FDEPL_IMPORT_PATH: valid_base_spec_import,
                FDEPL_IMPORT_PATH: valid_spec_import,
            },
            _deployment_property_applier=DeploymentPropertyApplier(),
        )

    def test_p_port_deployment(self):
        test_data = self.valid_test_data.get_p_port_depl_test_data()
        result = self.valid_transformer.fd_provided_port(*test_data.input)
        result.target = get_referenced_port(result.target, valid_service_component)
        assert_instances_equal(test_data.expected_result, result)

    def test_r_port_deployment(self):
        test_data = self.valid_test_data.get_r_port_depl_test_data()
        result = self.valid_transformer.fd_required_port(*test_data.input)
        result.target = get_referenced_port(result.target, valid_service_component)
        assert_instances_equal(test_data.expected_result, result)

    def test_port_event_group_ref(self):
        test_data = (
            ValidIdentifier(root="someEventGroup"),
            *(
                (
                    "parameter_set",
                    [DeploymentParameter(name=ValidIdentifier(root="para123"), value=65123)],
                ),
            ),
        )
        expected = EventGroupReference(
            used_event_groups=[ValidIdentifier(root="someEventGroup")],
            parameter_set=[DeploymentParameter(name=ValidIdentifier(root="para123"), value=65123)],
        )
        result = self.valid_transformer.fd_port_event_group_ref(*test_data)
        assert expected == result


class TestAdapterOrEndpointDeployment:
    def test_fd_adapter(self, setup_cdepl_model_fixture):
        result = setup_cdepl_model_fixture["valid_transformer"].fd_adapter(fd_adapter_fqn)
        assert {"adapter_fqn": fd_adapter_fqn} == result

    def test_fd_endpoint(self, setup_cdepl_model_fixture):
        result = setup_cdepl_model_fixture["valid_transformer"].fd_endpoint(fd_endpoint_fqn)
        assert {"endpoint_fqn": fd_endpoint_fqn} == result

    def test_fd_adapter_or_endpoint(self, setup_cdepl_model_fixture):
        result = setup_cdepl_model_fixture["valid_transformer"].fd_adapter_or_endpoint(
            {"adapter_fqn": fd_adapter_fqn}, {"endpoint_fqn": fd_endpoint_fqn}
        )
        assert ({"adapter_fqn": fd_adapter_fqn}, {"endpoint_fqn": fd_endpoint_fqn}) == result


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
