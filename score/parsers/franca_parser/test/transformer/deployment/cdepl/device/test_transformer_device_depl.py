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

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.device_deployment import *
from score.parsers.franca_parser.model.cdepl.realization_deployment import RealizationDeployment
from score.parsers.franca_parser.model.fdepl.interface_deployment import EventGroup
from score.parsers.franca_parser.model.franca_file import ImportedNamespace
from score.parsers.franca_parser.test.transformer.deployment.cdepl.device.test_data.test_data_device_depl import *
from score.parsers.franca_parser.transformer.cdepl_transformer import CDEPLTransformer
from score.parsers.franca_parser.transformer.resolver.cdepl_helpers import (
    get_referenced_bind_port,
    get_referenced_bind_port_event_group,
    resolve_adapter_depl_target,
    resolve_aep_group_and_bind_ports_of_aep_depls,
    resolve_channel_depl_elements,
    resolve_channel_membership_elements,
    resolve_cluster_channels,
    resolve_device_depl_extensions,
    resolve_unresolved_pdu_cdepl_elements,
)
from score.parsers.franca_parser.transformer.resolver.util_helpers import resolve_element


@pytest.fixture()
def setup_transformer():
    transformer = CDEPLTransformer(
        franca_file=ComponentDeploymentModel(
            file_path="", namespace=None, imported_files=[ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None)]
        ),
        transformed_trees=TRANSFORMED_TREES,
        _deployment_property_applier=DeploymentPropertyApplier(),
    )
    return transformer


def assert_instances_equal(instance1, instance2):
    # Check if both instances have the same class
    assert instance1.__class__ == instance2.__class__, "Different classes"

    if isinstance(instance1, dict) and isinstance(instance2, dict):
        # If the values are of dict type, assert keys and values
        for k1, v1 in instance1.items():
            for k2, v2 in instance2.items():
                assert k1 == k2
                assert_instances_equal(v1, v2)
    else:
        if isinstance(instance1, (DeploymentSpecification, NwEpType, AEpType, EventGroup)) and isinstance(
            instance2, (DeploymentSpecification, NwEpType, AEpType, EventGroup)
        ):
            assert instance1.name == instance2.name, f"Attribute  does not match: {instance1} vs {instance2}"
        else:
            # Compare attributes while handling the special case for the container attribute
            for attr in vars(instance1):
                value1 = getattr(instance1, attr)
                value2 = getattr(instance2, attr)

                if attr == "container" or attr == "_container":
                    if value1 is not None and value2 is not None:
                        assert value1.__class__ == value2.__class__, "Different classes"
                        if hasattr(value1, "namespace"):
                            assert value1.namespace == value2.namespace, (
                                f"Container namespaces do not match: {value1.name} vs {value2.name}"
                            )
                        else:
                            assert value1.name == value2.name, (
                                f"Container names do not match: {value1.name} vs {value2.name}"
                            )
                # If both are instances of any class, recursively compare them
                else:
                    if isinstance(value1, (list, tuple, set)) and isinstance(value2, (list, tuple, set)):
                        # If the values are collections, compare each item
                        assert len(value1) == len(value2), f"Length mismatch for attribute '{attr}'"
                        for v1, v2 in zip(value1, value2):
                            assert_instances_equal(v1, v2)
                    elif hasattr(value1, "__dict__") and hasattr(value2, "__dict__"):
                        # If the values have a __dict__ attribute (indicating they are objects), recursively compare
                        assert_instances_equal(value1, value2)
                    else:
                        # General equality check
                        assert value1 == value2, f"Attribute '{instance1} {attr}' does not match: {value1} vs {value2}"


class TestCdeplHelpers:
    def test_resolve_aep_group_and_bind_ports_of_aep_depls(self, cdepl_file_resolved_extentions):
        resolve_aep_group_and_bind_ports_of_aep_depls(cdepl_file_resolved_extentions, TRANSFORMED_TREES)
        assert len(cdepl_file_resolved_extentions.device_deployments) == 1
        assert len(cdepl_file_resolved_extentions.device_deployments[0].adapter_deployments) == 1
        adapter_depl = cdepl_file_resolved_extentions.device_deployments[0].adapter_deployments[0]
        assert len(adapter_depl.bindings) == 3
        assert_instances_equal(adapter_depl.bindings[0].port, PORT_DEPL)
        assert_instances_equal(adapter_depl.bindings[0].event_group, INTERFACE_DEPL.deployment_elements[0])
        assert_instances_equal(adapter_depl.bindings[1].port, PORT_DEPL)
        assert_instances_equal(adapter_depl.bindings[1].event_group, INTERFACE_DEPL.deployment_elements[1])
        assert_instances_equal(adapter_depl.bindings[2].port, PORT_DEPL)
        assert len(adapter_depl.bindings[2].triggerings) == 2
        assert_instances_equal(adapter_depl.bindings[2].triggerings[0], PDU_TRIGGERING_DEPL_1)
        assert_instances_equal(adapter_depl.bindings[2].triggerings[1], PDU_TRIGGERING_DEPL_2)

    def test_get_referenced_bind_port_errors(self, cdepl_file_resolved_extentions, bind_port_depl_before_transform):
        franca_file = cdepl_file_resolved_extentions
        franca_file.device_deployments = [
            DeviceDeployment(adapter_deployments=[AdapterDeployment(bindings=[bind_port_depl_before_transform])])
        ]
        franca_file.device_deployments[0].partitions = [UNMATCHED_SERVICE_DEPL]
        franca_file.realization_deployments = [RealizationDeployment(blackbox_service=UNMATCHED_SERVICE_DEPL)]
        with pytest.raises(ValueError) as ctx:
            get_referenced_bind_port(BIND_PORT_FQN, franca_file.device_deployments[0], franca_file)
        assert f"Referenced partition {BIND_PORT_FQN.names[-2].as_str} in bind port not found" in str(ctx)

        franca_file.device_deployments[0].partitions = [ServiceDeployment(name=SERVICE_DEPL_NAME)]
        with pytest.raises(ValueError) as ctx:
            get_referenced_bind_port(BIND_PORT_FQN, franca_file.device_deployments[0], franca_file)
        assert f"Referenced bind port {BIND_PORT_FQN} not found" in str(ctx)

    def test_get_referenced_bind_port_event_group_return_none(self, cdepl_file_resolved_extentions):
        franca_file = cdepl_file_resolved_extentions
        imports = TRANSFORMED_TREES
        # event_group_fqn is not a FullyQualifiedName instance
        bind_port = BindPortDeployment(port=ProvidedPortDeployment(name=ValidIdentifier(root="serverPort_Someip")))
        result = get_referenced_bind_port_event_group(bind_port, franca_file, imports)
        assert result is None

        # event_group_fqn is empty
        bind_port.event_group = FullyQualifiedName(root=[])
        result = get_referenced_bind_port_event_group(bind_port, franca_file, imports)
        assert result is None

        # event_group_fqn does not include interface_depl name and port_depl is not a PortDeployment instance
        bind_port = BIND_PORT_DEPL
        bind_port.event_group = FullyQualifiedName(root=[ValidIdentifier(root="EgTest")])
        result = get_referenced_bind_port_event_group(bind_port, franca_file, imports)
        assert result is None

    def test_get_referenced_bind_port_event_group_errors(self, cdepl_file_resolved_extentions):
        franca_file = cdepl_file_resolved_extentions
        imports = TRANSFORMED_TREES
        bind_port = BindPortDeployment(port=ProvidedPortDeployment(name=ValidIdentifier(root="serverPort_Someip")))
        bind_port.event_group = FullyQualifiedName(root=[EGTEST_NAME])
        with pytest.raises(ValueError) as ctx:
            get_referenced_bind_port_event_group(bind_port, franca_file, imports)
        assert (
            f"Can't resolve eventgroup {EGTEST_NAME.as_str} of bind port {bind_port.port.name.as_str} "
            f"as neither used_fd_interface nor interface_depl_name is defined."
        ) in str(ctx)

        bind_port.event_group = BIND_PORT_EVENT_GROUP_FQN
        with pytest.raises(ValueError) as ctx:
            get_referenced_bind_port_event_group(bind_port, franca_file, {})
        assert (
            f"Referenced interface_deployments {FullyQualifiedName(bind_port.event_group.names[:-1]).as_str} in file {franca_file.file_path} not found"
        ) in str(ctx)

        with pytest.raises(ValueError) as ctx:
            get_referenced_bind_port_event_group(
                bind_port, franca_file, {str(CDEPL_IMPORT_PATH): CDEPL_IMPORT_WITH_INTERFACE_DEPL_WITHOUT_DEPL_ELEMENTS}
            )
        assert (f"Referenced event group {bind_port.event_group.as_str} of bind port not found.") in str(ctx)

    def test_resolve_device_depl_extensions(self, cdepl_file_not_resolved):
        resolve_device_depl_extensions(cdepl_file_not_resolved, TRANSFORMED_TREES)
        assert len(cdepl_file_not_resolved.device_deployments[0].partitions) == 1
        assert isinstance(cdepl_file_not_resolved.device_deployments[0].partitions[0], ServiceDeployment)

    def test_resolve_device_depl_extensions_errors(self, cdepl_file_resolved_extentions):
        cdepl_file = cdepl_file_resolved_extentions
        cdepl_file.device_deployments[0].partitions = [UNMATCHED_SERVICE_DEPL_FQN]
        with pytest.raises(ValueError) as ctx:
            resolve_device_depl_extensions(cdepl_file, TRANSFORMED_TREES)
        assert f"Referenced extension(service deployment) {UNMATCHED_SERVICE_DEPL_FQN} not found." in str(ctx)

    def test_resolve_adapter_depl_target_not_found(self):
        unmatched_adapter_fqn = FullyQualifiedName(root=[ValidIdentifier(root="unmatched_adapter")])
        with pytest.raises(ValueError) as ctx:
            resolve_adapter_depl_target(
                replace(ADAPTER_DEPL, target=unmatched_adapter_fqn), replace(DEVICE, adapters=[])
            )
        assert f"Target {unmatched_adapter_fqn.names} of adapter deployment not found" in str(ctx)

    def test_get_referenced_aep_group_not_found(self, cdepl_file_resolved_extentions):
        cdepl_file = replace(cdepl_file_resolved_extentions, aep_group_deployments=[AEP_GROUP_DEPL])
        with pytest.raises(ValueError) as ctx:
            resolve_element(
                UNMATCHED_AEP_GROUP_DEPL_FQN, cdepl_file, TRANSFORMED_TREES, ["cdepl"], "aep_group_deployments", True
            )
        assert (
            f"Referenced aep_group_deployments {UNMATCHED_AEP_GROUP_DEPL_FQN.as_str} in file {cdepl_file.file_path} not found"
            in str(ctx)
        )

    def test_resolve_channel_depl_elements(self, cdepl_file_resolved_extentions):
        resolve_channel_depl_elements(cdepl_file_resolved_extentions, TRANSFORMED_TREES)
        assert_instances_equal(cdepl_file_resolved_extentions.channel_deployments[0].adapters[0], ADAPTER_DEPL_RESOLVED)
        assert_instances_equal(cdepl_file_resolved_extentions.channel_deployments[0].endpoints[0], NWEP_DEPL)
        assert_instances_equal(cdepl_file_resolved_extentions.channel_deployments[0].target, BUS_DEPL)

    def test_resolve_cluster_channels(self, cdepl_file_resolved_extentions):
        resolve_cluster_channels(cdepl_file_resolved_extentions, TRANSFORMED_TREES)
        assert_instances_equal(
            cdepl_file_resolved_extentions.cluster_deployments[0].channel_list[0],
            cdepl_file_resolved_extentions.channel_deployments[0],
        )

    def test_resolve_channel_membership_elements(self, cdepl_file_resolved_extentions):
        resolve_channel_membership_elements(cdepl_file_resolved_extentions, TRANSFORMED_TREES)
        assert_instances_equal(
            cdepl_file_resolved_extentions.device_deployments[0].adapter_deployments[0].channel_membership.cluster,
            CLUSTER_DEPL,
        )

    def test_resolve_unresolved_pdu_cdepl_elements(self, to_be_resolved_adapter, cdepl_file_not_resolved):
        to_be_resolved_dict = to_be_resolved_adapter[0]
        to_be_resolved_adapter_file = to_be_resolved_adapter[1]
        TRANSFORMED_TREES = {
            cdepl_file_not_resolved.file_path: cdepl_file_not_resolved,
            to_be_resolved_adapter_file.file_path: to_be_resolved_adapter_file,
        }
        resolve_unresolved_pdu_cdepl_elements(to_be_resolved_dict, TRANSFORMED_TREES)
        assert isinstance(to_be_resolved_adapter_file.channel_deployments[0].adapters[0], AdapterDeployment)

    def test_resolve_unresolved_pdu_cdepl_elements_file_not_found_errors(self, unresolved_adapter):
        with pytest.raises(NameError) as ctx:
            resolve_unresolved_pdu_cdepl_elements(unresolved_adapter, {})
        assert f"File path: {list(unresolved_adapter.keys())[0]} does not exist." in str(ctx)

    def test_get_referenced_adapter_deployment_errors(self, unresolved_adapter, cdepl_file_not_resolved):
        TRANSFORMED_TREES[cdepl_file_not_resolved.file_path] = cdepl_file_not_resolved
        with pytest.raises(ValueError) as ctx:
            resolve_unresolved_pdu_cdepl_elements(unresolved_adapter, TRANSFORMED_TREES)
        assert (
            f"Reference of {UNMATCHED_ADAPTER_DEPL_FQN.as_str} in channel deployment(unresolved_Channel) not found."
            in str(ctx)
        )

    def test_get_referenced_nw_ep_deployment_errors(self, unresolved_endpoint):
        with pytest.raises(ValueError) as ctx:
            resolve_unresolved_pdu_cdepl_elements(unresolved_endpoint, TRANSFORMED_TREES)
        assert (
            f"Reference of {UNMATCHED_NWEP_DEPL_FQN.as_str} in channel deployment(unresolved_Channel) not found."
            in str(ctx)
        )

    def test_get_cluster_errors(self, cdepl_file_resolved_extentions):
        with pytest.raises(ValueError) as ctx:
            resolve_element(
                UNMATCHED_CLUSTER_DEPL_FQN,
                cdepl_file_resolved_extentions,
                TRANSFORMED_TREES,
                ["cdepl"],
                "cluster_deployments",
                True,
            )
        assert (
            f"Referenced cluster_deployments {UNMATCHED_CLUSTER_DEPL_FQN.as_str} in file {cdepl_file_resolved_extentions.file_path} not found"
            in str(ctx)
        )

    def test_get_channel_errors(self, cdepl_file_resolved_extentions):
        with pytest.raises(ValueError) as ctx:
            resolve_element(
                UNMATCHED_CHANNEL_DEPL_FQN,
                cdepl_file_resolved_extentions,
                TRANSFORMED_TREES,
                ["cdepl"],
                "channel_deployments",
                True,
            )
        assert (
            f"Referenced channel_deployments {UNMATCHED_CHANNEL_DEPL_FQN.as_str} in file {cdepl_file_resolved_extentions.file_path} not found"
            in str(ctx)
        )


class TestDeviceDeployment:
    def test_device_depl(self, setup_transformer, get_device_depl_test_data):
        test_data = get_device_depl_test_data
        annotation, condition, specification, *device_elements = test_data.input
        device = setup_transformer.fd_device(*device_elements)
        result = setup_transformer.fd_general(annotation, condition, specification, device)
        assert_instances_equal(test_data.expected_result, result)

    def test_device_without_param_set_depl(self, setup_transformer, get_device_depl_without_param_set_test_data):
        test_data = get_device_depl_without_param_set_test_data
        annotation, condition, specification, *device_elements = test_data.input
        device = setup_transformer.fd_device(*device_elements)
        result = setup_transformer.fd_general(annotation, condition, specification, device)
        assert_instances_equal(test_data.expected_result, result)


class TestAdapterDeployment:
    def test_adapter_deployment(self, setup_transformer, get_adapter_depl_test_data):
        test_data = get_adapter_depl_test_data
        result = setup_transformer.fd_com_adapter(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)
        assert id(result.channel_membership.container) == id(result)

    def test_interface_mapping_attribute(self, setup_transformer):
        test_data = get_interface_mapping_attribute()
        result = setup_transformer.fd_interface_mapping_attribute(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_interface_mapping_broadcast(self, setup_transformer):
        test_data = get_interface_mapping_broadcast()
        result = setup_transformer.fd_interface_mapping_broadcast(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_interface_mapping_method(self, setup_transformer):
        test_data = get_interface_mapping_method()
        result = setup_transformer.fd_interface_mapping_method(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)


class TestNetworkEnpointDeployment:
    def test_network_endpoint_deployment(self, setup_transformer, get_nwep_depl_test_data):
        test_data = get_nwep_depl_test_data
        result = setup_transformer.fd_network_endpoint(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)


class TestApplicationEndpointDeployment:
    def test_application_endpoint_deployment(self, setup_transformer):
        test_data = get_aep_depl_test_data()
        result = setup_transformer.fd_application_endpoint(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)


class TestChannelmembership:
    def test_channel_membership_deployment(self, setup_transformer):
        test_data = get_channel_membership_test_data()
        result = setup_transformer.fd_channel_membership(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_channel_membership_without_param_set_deployment(self, setup_transformer):
        test_data = get_channel_membership_without_param_set_test_data()
        result = setup_transformer.fd_channel_membership(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)
        assert id(result.memberships[0].container) == id(result)

    def test_channel_member_deployment(self, setup_transformer):
        test_data = get_channel_member_test_data()
        result = setup_transformer.fd_channel_member(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_channel_member_without_param_set_deployment(self, setup_transformer):
        test_data = get_channel_member_without_param_set_test_data()
        result = setup_transformer.fd_channel_member(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)


class TestBindPortDeployment:
    def test_bind_port_event_group(self, setup_transformer):
        result = setup_transformer.fd_bind_port_event_group(BIND_PORT_EVENT_GROUP_FQN)
        assert result == BIND_PORT_EVENT_GROUP_TRANSFORMED

    def test_bind_port_deployment(self, setup_transformer, get_bind_port_test_data):
        test_data = get_bind_port_test_data
        result = setup_transformer.fd_bind_port(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)

    def test_bind_port_with_triggerings(self, setup_transformer, get_bind_port_with_triggerings_test_data):
        test_data = get_bind_port_with_triggerings_test_data
        result = setup_transformer.fd_bind_port(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)


class TestApplicationEndpointGroup:
    def test_aep_group_deployment(self, setup_transformer):
        test_data = get_aep_group_depl_test_data()
        annotation, specification, *elements = test_data.input
        deployment = setup_transformer.fd_aep_group(*elements)
        result = setup_transformer.fd_general(annotation, None, specification, deployment)
        assert_instances_equal(test_data.expected_result, result)


class TestClusterDeployment:
    def test_cluster_deployment(self, setup_transformer):
        test_data = get_cluster_depl_test_data()
        annotation, condition, specification, *elements = test_data.input
        deployment = setup_transformer.fd_cluster(*elements)
        result = setup_transformer.fd_general(annotation, condition, specification, deployment)
        assert_instances_equal(test_data.expected_result, result)
        assert id(MAC_MULTICAST_GROUP.container) == id(result)

    def test_cluster_without_param_set_deployment(self, setup_transformer):
        test_data = get_cluster_depl_test_data_without_param_set()
        annotation, condition, specification, *elements = test_data.input
        deployment = setup_transformer.fd_cluster(*elements)
        result = setup_transformer.fd_general(annotation, condition, specification, deployment)
        assert_instances_equal(test_data.expected_result, result)

    def test_mac_multicast_group(self, setup_transformer):
        test_data = get_mac_multicast_group_test_data()
        result = setup_transformer.fd_mac_multicast_group(*test_data.input)
        assert_instances_equal(test_data.expected_result, result)


class TestChannelDeployment:
    def test_channel_deployment(self, setup_transformer):
        test_data = get_channel_depl_test_data()
        annotation, condition, specification, *elements = test_data.input
        deployment = setup_transformer.fd_channel(*elements)
        result = setup_transformer.fd_general(annotation, condition, specification, deployment)
        assert_instances_equal(test_data.expected_result, result)

    def test_resolve_channel_depl_elements_not_found_adapter(self, cdepl_file_not_resolved):
        cdepl_file = cdepl_file_not_resolved
        cdepl_file.device_deployments = []
        unresolved = resolve_channel_depl_elements(cdepl_file, {PDU_CDEPL_IMPORT_PATH: PDU_CDEPL_IMPORT})
        assert len(unresolved) == 2
        assert unresolved["adapters"] == cdepl_file.channel_deployments
        assert unresolved["endpoints"] == cdepl_file.channel_deployments

    def test_name_clash_for_adapter(self, cdepl_file_not_resolved, cdepl_file_resolved_extentions):
        transformed_trees = {
            PDU_CDEPL_IMPORT_PATH: PDU_CDEPL_IMPORT,
            COMPONENT_CDEPL_FILE_NAME: cdepl_file_resolved_extentions,
        }
        cdepl_file = cdepl_file_not_resolved
        cdepl_file.imported_files.append(ImportedNamespace(file_path=COMPONENT_CDEPL_FILE_NAME, namespace=None))
        with pytest.raises(RuntimeError) as ctx:
            resolve_channel_depl_elements(cdepl_file, transformed_trees)
        assert (
            f"Name clash for referenced adapter {cdepl_file.channel_deployments[0].adapters[0].as_str} "
            f"with file {cdepl_file.file_path}, {COMPONENT_CDEPL_FILE_NAME}" in str(ctx)
        )

    def test_name_clash_for_adapter_in_imports(self, cdepl_file_resolved_extentions):
        component_duplicated_file = copy.deepcopy(cdepl_file_resolved_extentions)
        component_duplicated_file.file_path = COMPONENT_CDEPL_FILE_NAME_DUPLICATED
        transformed_trees = {
            PDU_CDEPL_IMPORT_PATH: PDU_CDEPL_IMPORT,
            COMPONENT_CDEPL_FILE_NAME: cdepl_file_resolved_extentions,
            COMPONENT_CDEPL_FILE_NAME_DUPLICATED: component_duplicated_file,
        }
        cdepl_file = copy.deepcopy(CDEPL_FILE)
        cdepl_file.imported_files = [
            ImportedNamespace(file_path=PDU_CDEPL_IMPORT_PATH, namespace=None),
            ImportedNamespace(file_path=COMPONENT_CDEPL_FILE_NAME, namespace=None),
            ImportedNamespace(file_path=COMPONENT_CDEPL_FILE_NAME_DUPLICATED, namespace=None),
        ]
        cdepl_file.channel_deployments = [
            ChannelDeployment(
                name=CHANNEL_DEPL_NAME, target=BUS_DEPL_FQN, adapters=[FullyQualifiedName(root=[ADAPTER_NAME])]
            )
        ]
        with pytest.raises(RuntimeError) as ctx:
            resolve_channel_depl_elements(cdepl_file, transformed_trees)
        assert (
            f"Name clash for referenced adapter {cdepl_file.channel_deployments[0].adapters[0].as_str} "
            f"with file {COMPONENT_CDEPL_FILE_NAME}, {COMPONENT_CDEPL_FILE_NAME_DUPLICATED}" in str(ctx)
        )

    def test_name_clash_for_adapter_in_local(self):
        transformed_trees = {PDU_CDEPL_IMPORT_PATH: PDU_CDEPL_IMPORT}
        cdepl_file = copy.deepcopy(CDEPL_FILE)
        cdepl_file.imported_files = [ImportedNamespace(file_path=PDU_CDEPL_IMPORT_PATH, namespace=None)]
        cdepl_file.channel_deployments = [
            ChannelDeployment(
                name=CHANNEL_DEPL_NAME, target=BUS_DEPL_FQN, adapters=[FullyQualifiedName(root=[ADAPTER_NAME])]
            )
        ]
        adaper_depl = copy.deepcopy(ADAPTER_DEPL_RESOLVED)
        adaper_depl_dupliated = copy.deepcopy(ADAPTER_DEPL_RESOLVED)
        cdepl_file.device_deployments = [
            DeviceDeployment(name=DEVICE_DEPL_NAME, adapter_deployments=[adaper_depl, adaper_depl_dupliated])
        ]
        with pytest.raises(RuntimeError) as ctx:
            resolve_channel_depl_elements(cdepl_file, transformed_trees)
        assert (
            f"Name clash for referenced adapter {cdepl_file.channel_deployments[0].adapters[0].as_str} "
            f"with file {cdepl_file.file_path}, {cdepl_file.file_path}" in str(ctx)
        )

    def test_name_clash_for_endpoint(self, cdepl_file_not_resolved, cdepl_file_resolved_extentions):
        transformed_trees = {
            PDU_CDEPL_IMPORT_PATH: PDU_CDEPL_IMPORT,
            COMPONENT_CDEPL_FILE_NAME: cdepl_file_resolved_extentions,
        }
        cdepl_file = cdepl_file_not_resolved
        cdepl_file.channel_deployments[0].adapters = []
        cdepl_file.imported_files.append(ImportedNamespace(file_path=COMPONENT_CDEPL_FILE_NAME, namespace=None))
        with pytest.raises(RuntimeError) as ctx:
            resolve_channel_depl_elements(cdepl_file, transformed_trees)
        assert (
            f"Name clash for referenced endpoint {cdepl_file.channel_deployments[0].endpoints[0].as_str} "
            f"with file {cdepl_file.file_path}, {COMPONENT_CDEPL_FILE_NAME}" in str(ctx)
        )

    def test_name_clash_for_endpoint_in_local(self):
        transformed_trees = {PDU_CDEPL_IMPORT_PATH: PDU_CDEPL_IMPORT}
        cdepl_file = copy.deepcopy(CDEPL_FILE)
        cdepl_file.imported_files = [ImportedNamespace(file_path=PDU_CDEPL_IMPORT_PATH, namespace=None)]
        cdepl_file.channel_deployments = [
            ChannelDeployment(
                name=CHANNEL_DEPL_NAME, target=BUS_DEPL_FQN, endpoints=[FullyQualifiedName(root=[NWEP_DEPL_NAME])]
            )
        ]
        adaper_depl = copy.deepcopy(ADAPTER_DEPL_RESOLVED)
        adaper_depl_dupliated = copy.deepcopy(ADAPTER_DEPL_RESOLVED)
        cdepl_file.device_deployments = [
            DeviceDeployment(name=DEVICE_DEPL_NAME, adapter_deployments=[adaper_depl, adaper_depl_dupliated])
        ]
        with pytest.raises(RuntimeError) as ctx:
            resolve_channel_depl_elements(cdepl_file, transformed_trees)
        assert (
            f"Name clash for referenced endpoint {cdepl_file.channel_deployments[0].endpoints[0].as_str} "
            f"with file {cdepl_file.file_path}, {cdepl_file.file_path}" in str(ctx)
        )


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
