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

import os
from collections import namedtuple
from dataclasses import replace
from pathlib import Path

import pytest
from lark import Token

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.device_deployment import *
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import PduTriggeringDeployment
from score.parsers.franca_parser.model.cdepl.port_deployments import (
    InterfaceMappingAttribute,
    InterfaceMappingBroadcast,
    InterfaceMappingMethod,
    ProvidedPortDeployment,
)
from score.parsers.franca_parser.model.fcdl.device import ECU as NODE
from score.parsers.franca_parser.model.fcdl.device import ComAdapter
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.interface_deployment import EventGroup, InterfaceDeployment
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.franca_file import ImportedNamespace

TestData = namedtuple("TestData", ["input", "expected_result"])

DEPL_SPEC_FQN = FullyQualifiedName(
    root=[ValidIdentifier(root="base"), ValidIdentifier(root="spec"), ValidIdentifier(root="someSpecification")]
)
DEPL_SPEC = DeploymentSpecification(name=FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")]))
ADAPTER_NAME = ValidIdentifier(root="some_adapter")
ADAPTER_FQN = FullyQualifiedName(root=[ADAPTER_NAME])
ADAPTER = ComAdapter(name=ADAPTER_NAME)
DEVICE = NODE(name=ValidIdentifier(root="theDevice"), adapters=[ADAPTER])
EGALL_NAME = ValidIdentifier(root="EgAll")
EG1_NAME = ValidIdentifier(root="Eg1")
INTERFACE_DEPL_NAME = FullyQualifiedName(root=[ValidIdentifier(root="someipInterfaceDeployment")])
INTERFACE_DEPL_WITHOUT_DEPL_ELEMENTS = InterfaceDeployment(
    name=INTERFACE_DEPL_NAME, target=None, deployment_elements=[]
)
INTERFACE_DEPL = InterfaceDeployment(
    name=INTERFACE_DEPL_NAME, target=None, deployment_elements=[EventGroup(name=EGALL_NAME), EventGroup(name=EG1_NAME)]
)
PORT_DEPL = ProvidedPortDeployment(name=ValidIdentifier(root="serverPort_Someip"), used_fd_interface=INTERFACE_DEPL)
UNMATCHED_SERVICE_DEPL_FQN = FullyQualifiedName(root=[ValidIdentifier(root="unmatchedServiceDepl")])
UNMATCHED_SERVICE_DEPL = ServiceDeployment(name=ValidIdentifier(root="unmatchedServiceDepl"))
SERVICE_DEPL_NAME = ValidIdentifier(root="someipServerDeployment")
SERVICE_DEPL_FQN = FullyQualifiedName(root=[SERVICE_DEPL_NAME])
DEVICE_DEPL_NAME = ValidIdentifier(root="SampleNode_Device")
DEVICE_DEPL_BASIC = DeviceDeployment(name=DEVICE_DEPL_NAME)
UNMATCHED_ADAPTER_DEPL_FQN = FullyQualifiedName(root=[ValidIdentifier(root="unmatched_adapter")])
ADAPTER_DEPL = AdapterDeployment(target=ADAPTER, container=DEVICE_DEPL_BASIC)
DEPL_PARAM_SET = [DeploymentParameter(name=ValidIdentifier(root="some_param"), value=10)]
BIND_PORT_FQN = FullyQualifiedName(root=[SERVICE_DEPL_NAME, ValidIdentifier(root="serverPort_Someip")])
BIND_PORT_DEPL = BindPortDeployment(port=BIND_PORT_FQN)
AEP_GROUP_DEPL_NAME = ValidIdentifier(root="SampleEndpointGroup")
AEP_GROUP_DEPL_FQN = FullyQualifiedName(root=[AEP_GROUP_DEPL_NAME])
AEP_GROUP_DEPL_PARAM_SET = [
    DeploymentParameter(
        name=ValidIdentifier(root="PduTunnelAepGroupCastType"), value=ValidIdentifier(root="MULTICAST")
    ),
    DeploymentParameter(name=ValidIdentifier(root="PduTunnelRxIpv4Address"), value="'239.192.255.2'"),
    DeploymentParameter(name=ValidIdentifier(root="PduTunnelUdpRxPort"), value=31338),
]
AEP_GROUP_DEPL = AEpGroupDeployment(
    specification=DEPL_SPEC, annotations=None, name=AEP_GROUP_DEPL_NAME, parameter_set=AEP_GROUP_DEPL_PARAM_SET
)
UNMATCHED_NWEP_DEPL_FQN = FullyQualifiedName(root=[ValidIdentifier(root="unmatched_nwep")])
NWEP_DEPL_NAME = ValidIdentifier(root="Internal_NWEP")
NWEP_DEPL = NetworkEndpointDeployment(
    name=NWEP_DEPL_NAME,
    application_endpoints=[
        ApplicationEndpointDeployment(aep_group=AEP_GROUP_DEPL, bindings=[BindPortDeployment(port=PORT_DEPL)])
    ],
)
NWEP_DEPL_PARAM_SET = [
    DeploymentParameter(name=ValidIdentifier(root="EthernetNetworkEndpointUnicastAddressIPv4"), value='"127.0.0.1"')
]
AEP_DEPL_PARAM_SET = [DeploymentParameter(name=ValidIdentifier(root="EthernetPortNumber"), value=12)]
AEP_DEPL = ApplicationEndpointDeployment(
    container=NWEP_DEPL,
    parameter_set=AEP_DEPL_PARAM_SET,
    annotations=None,
    name=ValidIdentifier(root="UDP_12"),
    specification=DEPL_SPEC,
    type=AEpType.PROVIDING,
    aep_group=AEP_GROUP_DEPL_FQN,
    bindings=[BIND_PORT_DEPL],
    parameter_overwrites=None,
)
AEP_DEPL_NO_SPEC_TRANSFORMED = replace(AEP_DEPL, name=ValidIdentifier(root="UDP_13"))
AEP_DEPL_NO_SPEC_TRANSFORMED_2 = replace(AEP_DEPL, name=ValidIdentifier(root="UDP_14"))
BUS_DEPL = BusDeployment(name=ValidIdentifier(root="some_bus"))
DEVICE_DEPL_PARAM_SET = [DeploymentParameter(name=ValidIdentifier(root="some_device"), value=10)]
DEVICE_DEPL = DeviceDeployment(
    specification=DEPL_SPEC,
    target=DEVICE,
    container=None,
    annotations=None,
    name=DEVICE_DEPL_NAME,
    use_definitions=[],
    parameter_set=DEVICE_DEPL_PARAM_SET,
    deployment_elements=[],
    extends=None,
    partitions=[SERVICE_DEPL_FQN],
    adapter_deployments=[ADAPTER_DEPL],
)
BIND_PORT_EVENT_GROUP_FQN = FullyQualifiedName(root=[*INTERFACE_DEPL_NAME.names, EGALL_NAME])
BIND_PORT_EVENT_GROUP_TRANSFORMED = {"bind_port_event_group": BIND_PORT_EVENT_GROUP_FQN}
BIND_PORT_TRIGGERING_FQN = FullyQualifiedName(root=[ValidIdentifier(root="triggering1")])
BIND_PORT_TRIGGERINGS_TRANSFORMED = {"fd_bind_port_triggerings": [BIND_PORT_TRIGGERING_FQN]}
UNMATCHED_AEP_GROUP_DEPL_FQN = FullyQualifiedName(root=[ValidIdentifier(root="unmatched_aep_group")])
UNMATCHED_CHANNEL_DEPL_FQN = FullyQualifiedName(root=[ValidIdentifier(root="unmatched_channel")])
CHANNEL_DEPL_NAME = ValidIdentifier(root="some_Channel")
CHANNEL_DEPL_FQN = FullyQualifiedName(root=[CHANNEL_DEPL_NAME])
CHANNEL_MEMBER = ChannelMember(channel=CHANNEL_DEPL_FQN, priority=7)
BUS_DEPL_FQN = FullyQualifiedName(root=[ValidIdentifier(root="test"), ValidIdentifier(root="some_bus")])
UNMATCHED_CLUSTER_DEPL_FQN = FullyQualifiedName(root=[ValidIdentifier(root="unmatched_cluster")])
CLUSTER_DEPL_NAME = ValidIdentifier(root="some_Cluster")
CLUSTER_DEPL_FQN = FullyQualifiedName(root=[CLUSTER_DEPL_NAME])
CLUSTER_DEPL = ClusterDeployment(name=CLUSTER_DEPL_NAME, channel_list=[CHANNEL_DEPL_FQN])
MAC_MULTICAST_GROUP = MacMulticastGroup(name=ValidIdentifier(root="SampleDetection"), address="01:00:5E:40:FF:E2")
ADAPTER_DEPL_RESOLVED = AdapterDeployment(
    target=ADAPTER,
    container=DEVICE_DEPL_BASIC,
    bindings=[
        BindPortDeployment(port=BIND_PORT_FQN, event_group=BIND_PORT_EVENT_GROUP_FQN),
        BindPortDeployment(port=BIND_PORT_FQN, event_group=FullyQualifiedName(root=[EG1_NAME])),
        BindPortDeployment(
            port=BIND_PORT_FQN,
            triggerings=[
                FullyQualifiedName(root=[ValidIdentifier(root="test"), ValidIdentifier(root="triggering1")]),
                FullyQualifiedName(root=[ValidIdentifier(root="test"), ValidIdentifier(root="triggering2")]),
            ],
        ),
    ],
    network_endpoints=[
        NetworkEndpointDeployment(
            name=NWEP_DEPL_NAME,
            application_endpoints=[
                ApplicationEndpointDeployment(
                    aep_group=AEP_GROUP_DEPL_FQN, bindings=[BindPortDeployment(port=BIND_PORT_FQN)]
                )
            ],
        )
    ],
    channel_membership=ChannelMembership(
        cluster=CLUSTER_DEPL_FQN, memberships=[ChannelMember(channel=CHANNEL_DEPL_FQN)]
    ),
)
PDU_TRIGGERING_DEPL_1 = PduTriggeringDeployment(
    name=ValidIdentifier(root="triggering1"),
)
PDU_TRIGGERING_DEPL_2 = PduTriggeringDeployment(
    name=ValidIdentifier(root="triggering2"),
)

CURRENT_DIR = Path(__file__).resolve().parent
BASE_SPEC_FILE_NAME = "../../service_deployment/test_data/test_model/base_spec.fdepl"
FCDL_FILE_NAME = "device.fcdl"
CDEPL_FILE_NAME = "../test_model/test.cdepl"
PDU_CDEPL_FILE_NAME = "../test_model/pdu_test.cdepl"
COMPONENT_CDEPL_FILE_NAME = "component.cdepl"
COMPONENT_CDEPL_FILE_NAME_DUPLICATED = "component_duplicated.cdepl"

BASE_SPEC_IMPORT_PATH = os.path.normpath(CURRENT_DIR / BASE_SPEC_FILE_NAME)
FCDL_IMPORT_PATH = os.path.normpath(CURRENT_DIR / FCDL_FILE_NAME)
CDEPL_IMPORT_PATH = os.path.normpath(CURRENT_DIR / CDEPL_FILE_NAME)
PDU_CDEPL_IMPORT_PATH = os.path.normpath(CURRENT_DIR / PDU_CDEPL_FILE_NAME)

BASE_SPEC_FILE = FDEPLFileModel(
    file_path=BASE_SPEC_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="base"), ValidIdentifier(root="spec")]),
    specifications=[DEPL_SPEC],
)
FCDL_FILE = FCDLFile(
    file_path=FCDL_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="application")]),
    devices=[DEVICE],
)
CDEPL_FILE = ComponentDeploymentModel(
    file_path=COMPONENT_CDEPL_FILE_NAME,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="application")]),
)
CDEPL_IMPORT = ComponentDeploymentModel(
    file_path=CDEPL_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="base"), ValidIdentifier(root="components")]),
    aep_group_deployments=[AEP_GROUP_DEPL],
    interface_deployments=[INTERFACE_DEPL],
)
PDU_CDEPL_IMPORT = PduCdeplFile(
    file_path=PDU_CDEPL_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="test")]),
    pdu_triggering_deployments={"test.triggering1": PDU_TRIGGERING_DEPL_1, "test.triggering2": PDU_TRIGGERING_DEPL_2},
    bus_deployments={"test.some_bus": BUS_DEPL},
)
CDEPL_IMPORT_WITH_INTERFACE_DEPL_WITHOUT_DEPL_ELEMENTS = ComponentDeploymentModel(
    file_path=CDEPL_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="base"), ValidIdentifier(root="components")]),
    interface_deployments=[INTERFACE_DEPL_WITHOUT_DEPL_ELEMENTS],
)
TRANSFORMED_TREES = {
    BASE_SPEC_IMPORT_PATH: BASE_SPEC_FILE,
    FCDL_IMPORT_PATH: FCDL_FILE,
    CDEPL_IMPORT_PATH: CDEPL_IMPORT,
    PDU_CDEPL_IMPORT_PATH: PDU_CDEPL_IMPORT,
}


@pytest.fixture
def service_depl_original():
    return ServiceDeployment(name=SERVICE_DEPL_NAME)


@pytest.fixture
def cdepl_file_not_resolved(service_depl_original):
    service_depl = service_depl_original
    service_depl.port_deployments = [PORT_DEPL]
    device_depl = DEVICE_DEPL_BASIC
    device_depl.adapter_deployments = [ADAPTER_DEPL_RESOLVED]
    device_depl.partitions = [SERVICE_DEPL_FQN]
    channel_depl = ChannelDeployment(name=CHANNEL_DEPL_NAME, target=BUS_DEPL_FQN)
    channel_depl.adapters = [ADAPTER_FQN]
    channel_depl.endpoints = [FullyQualifiedName(root=[NWEP_DEPL_NAME])]
    return ComponentDeploymentModel(
        file_path=COMPONENT_CDEPL_FILE_NAME,
        namespace=None,
        imported_files=[
            ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
            ImportedNamespace(file_path=CDEPL_IMPORT_PATH, namespace=None),
            ImportedNamespace(file_path=PDU_CDEPL_IMPORT_PATH, namespace=None),
        ],
        service_deployments=[service_depl],
        device_deployments=[device_depl],
        channel_deployments=[channel_depl],
        cluster_deployments=[CLUSTER_DEPL],
    )


@pytest.fixture
def cdepl_file_resolved_extentions(cdepl_file_not_resolved):
    cdepl_file = cdepl_file_not_resolved
    cdepl_file.device_deployments[0].partitions = cdepl_file_not_resolved.service_deployments
    return cdepl_file


@pytest.fixture
def unresolved_adapter(cdepl_file_not_resolved):
    channel_depl = ChannelDeployment(name=ValidIdentifier(root="unresolved_Channel"))
    channel_depl.adapters = [ADAPTER_DEPL, UNMATCHED_ADAPTER_DEPL_FQN]
    return {cdepl_file_not_resolved.file_path: {"adapters": [channel_depl]}}


@pytest.fixture
def to_be_resolved_adapter(cdepl_file_not_resolved):
    channel_depl = ChannelDeployment(name=ValidIdentifier(root="to_be_resolved_channel"))
    channel_depl.adapters = [FullyQualifiedName(root=[DEVICE_DEPL_NAME, ADAPTER_NAME])]
    file = ComponentDeploymentModel(
        file_path="to_be_resolved_channel_file",
        namespace=None,
        imported_files=[ImportedNamespace(file_path=cdepl_file_not_resolved.file_path, namespace=None)],
        channel_deployments=[channel_depl],
    )
    return {file.file_path: {"adapters": [file.channel_deployments[0]]}}, file


@pytest.fixture
def unresolved_endpoint(cdepl_file_not_resolved):
    channel_depl = ChannelDeployment(name=ValidIdentifier(root="unresolved_Channel"))
    channel_depl.endpoints = [FullyQualifiedName(root=[*UNMATCHED_NWEP_DEPL_FQN.names])]
    return {cdepl_file_not_resolved.file_path: {"endpoints": [channel_depl]}}


@pytest.fixture
def bind_port_depl_before_transform():
    return BindPortDeployment(annotations=None, port=BIND_PORT_FQN, event_group=BIND_PORT_EVENT_GROUP_FQN)


@pytest.fixture
def bind_port_depl_with_triggerings_before_transform():
    return BindPortDeployment(
        annotations=None, port=BIND_PORT_FQN, triggerings=[BIND_PORT_TRIGGERING_FQN], parameter_set=DEPL_PARAM_SET
    )


@pytest.fixture
def aep_depls_before_transform():
    aep_depl_no_spec = replace(AEP_DEPL, name=ValidIdentifier(root="UDP_13"), specification=None)
    aep_depl_no_spec_2 = replace(AEP_DEPL, name=ValidIdentifier(root="UDP_14"), specification=None)
    return {"aep_depl_no_spec": aep_depl_no_spec, "aep_depl_no_spec_2": aep_depl_no_spec_2}


@pytest.fixture
def network_endpoint_transformed(aep_depls_before_transform):
    nwep = NetworkEndpointDeployment(
        container=AdapterDeployment(target=ADAPTER_FQN, container=DEVICE_DEPL_BASIC),
        annotations=None,
        name=NWEP_DEPL_NAME,
        parameter_set=NWEP_DEPL_PARAM_SET,
        type=NwEpType.UNICAST,
        application_endpoints=[
            AEP_DEPL,
            aep_depls_before_transform["aep_depl_no_spec"],
            aep_depls_before_transform["aep_depl_no_spec_2"],
        ],
        parameter_overwrites=None,
    )
    nwep.unresolved_aep = [
        aep_depls_before_transform["aep_depl_no_spec"],
        aep_depls_before_transform["aep_depl_no_spec_2"],
    ]
    return nwep


@pytest.fixture
def get_adapter_depl_test_data(network_endpoint_transformed):
    test_adapter_depl = (
        None,
        None,
        ADAPTER_FQN,
        DEPL_SPEC_FQN,
        None,
        None,
        ("parameter_set", DEPL_PARAM_SET),
        (ChannelMembership(), BindPortDeployment()),
        network_endpoint_transformed,
    )

    expected_network_endpoint = NetworkEndpointDeployment(
        container=AdapterDeployment(target=ADAPTER_FQN, container=DEVICE_DEPL_BASIC),
        annotations=None,
        name=NWEP_DEPL_NAME,
        parameter_set=NWEP_DEPL_PARAM_SET,
        type=NwEpType.UNICAST,
        _vlan="default",
        application_endpoints=[AEP_DEPL, AEP_DEPL_NO_SPEC_TRANSFORMED, AEP_DEPL_NO_SPEC_TRANSFORMED_2],
        parameter_overwrites=None,
    )

    expected_adapter_deployment = AdapterDeployment(
        specification=DEPL_SPEC,
        target=ADAPTER_FQN,
        container=DEVICE_DEPL_BASIC,
        annotations=None,
        network_endpoints=[expected_network_endpoint],
        parameter_overwrites=None,
        parameter_set=DEPL_PARAM_SET,
        channel_membership=ChannelMembership(),
        bindings=[BindPortDeployment()],
    )

    return TestData(input=test_adapter_depl, expected_result=expected_adapter_deployment)


@pytest.fixture
def get_nwep_depl_test_data(aep_depls_before_transform, network_endpoint_transformed):
    test_nwep_depl = (
        None,
        None,
        "unicast",
        NWEP_DEPL_NAME,
        None,
        ("parameter_set", NWEP_DEPL_PARAM_SET),
        AEP_DEPL,
        aep_depls_before_transform["aep_depl_no_spec"],
        aep_depls_before_transform["aep_depl_no_spec_2"],
    )

    return TestData(input=test_nwep_depl, expected_result=network_endpoint_transformed)


def get_aep_depl_test_data():
    test_aep_depl = (
        None,
        None,
        "providing",
        ValidIdentifier(root="UDP_12"),
        DEPL_SPEC_FQN,
        None,
        ("parameter_set", AEP_DEPL_PARAM_SET),
        AEP_GROUP_DEPL_FQN,
        BIND_PORT_DEPL,
    )

    return TestData(input=test_aep_depl, expected_result=AEP_DEPL)


@pytest.fixture
def test_device_depl():
    return (
        None,
        None,
        DEPL_SPEC_FQN,
        FullyQualifiedName(root=[ValidIdentifier(root="application"), ValidIdentifier(root="theDevice")]),
        DEVICE_DEPL_NAME,
        None,
        [SERVICE_DEPL_FQN],
        ("parameter_set", DEVICE_DEPL_PARAM_SET),
        AdapterDeployment(target=ADAPTER_FQN, container=DEVICE_DEPL_BASIC),
    )


@pytest.fixture
def get_device_depl_test_data(test_device_depl):
    return TestData(input=test_device_depl, expected_result=DEVICE_DEPL)


@pytest.fixture
def get_device_depl_without_param_set_test_data(test_device_depl):
    return TestData(
        input=(*test_device_depl[:7], None, *test_device_depl[8:]),
        expected_result=replace(DEVICE_DEPL, parameter_set=[]),
    )


def get_channel_membership_without_param_set_test_data():
    test_channel_membership = (CLUSTER_DEPL_FQN, None, None, *(CHANNEL_MEMBER,))

    return TestData(
        input=test_channel_membership,
        expected_result=ChannelMembership(cluster=CLUSTER_DEPL_FQN, default_channel=None, memberships=[CHANNEL_MEMBER]),
    )


def get_channel_membership_test_data():
    test_channel_membership = (
        CLUSTER_DEPL_FQN,
        CHANNEL_DEPL_FQN,
        ("parameter_set", DEPL_PARAM_SET),
        *(CHANNEL_MEMBER,),
    )
    return TestData(
        input=test_channel_membership,
        expected_result=ChannelMembership(
            cluster=CLUSTER_DEPL_FQN,
            default_channel=CHANNEL_DEPL_FQN,
            parameter_set=DEPL_PARAM_SET,
            memberships=[CHANNEL_MEMBER],
        ),
    )


def get_channel_member_without_param_set_test_data():
    test_channel_member = (None, CHANNEL_DEPL_FQN, Token("E_INTEGER", "7"), None)
    return TestData(input=test_channel_member, expected_result=CHANNEL_MEMBER)


def get_channel_member_test_data():
    test_channel_member = (None, CHANNEL_DEPL_FQN, Token("E_INTEGER", "7"), ("parameter_set", DEPL_PARAM_SET))
    return TestData(input=test_channel_member, expected_result=replace(CHANNEL_MEMBER, parameter_set=DEPL_PARAM_SET))


@pytest.fixture
def get_bind_port_test_data(bind_port_depl_before_transform):
    test_bind_port = (None, None, BIND_PORT_FQN, BIND_PORT_EVENT_GROUP_TRANSFORMED, None)

    return TestData(input=test_bind_port, expected_result=bind_port_depl_before_transform)


@pytest.fixture
def get_bind_port_with_triggerings_test_data(bind_port_depl_with_triggerings_before_transform):
    test_bind_port = (None, None, BIND_PORT_FQN, BIND_PORT_TRIGGERINGS_TRANSFORMED, ("parameter_set", DEPL_PARAM_SET))

    return TestData(input=test_bind_port, expected_result=bind_port_depl_with_triggerings_before_transform)


def get_aep_group_depl_test_data():
    test_aep_group_depl = (None, DEPL_SPEC_FQN, AEP_GROUP_DEPL_NAME, ("parameter_set", AEP_GROUP_DEPL_PARAM_SET))
    return TestData(input=test_aep_group_depl, expected_result=AEP_GROUP_DEPL)


def get_cluster_depl_test_data():
    test_cluster = (
        None,
        None,
        DEPL_SPEC_FQN,
        CLUSTER_DEPL_NAME,
        ("parameter_set", DEPL_PARAM_SET),
        *({"channel_list": [CHANNEL_DEPL_FQN]}, {"mac_multicast_groups": [MAC_MULTICAST_GROUP]}),
    )

    return TestData(
        input=test_cluster,
        expected_result=ClusterDeployment(
            specification=DEPL_SPEC,
            annotations=None,
            name=CLUSTER_DEPL_NAME,
            parameter_set=DEPL_PARAM_SET,
            channel_list=[CHANNEL_DEPL_FQN],
            mac_multicast_groups=[MAC_MULTICAST_GROUP],
        ),
    )


def get_cluster_depl_test_data_without_param_set():
    test_cluster = (
        None,
        None,
        DEPL_SPEC_FQN,
        CLUSTER_DEPL_NAME,
        None,
        *({"channel_list": [CHANNEL_DEPL_FQN]}, {"mac_multicast_groups": [MAC_MULTICAST_GROUP]}),
    )

    return TestData(
        input=test_cluster,
        expected_result=ClusterDeployment(
            specification=DEPL_SPEC,
            annotations=None,
            name=CLUSTER_DEPL_NAME,
            channel_list=[CHANNEL_DEPL_FQN],
            mac_multicast_groups=[MAC_MULTICAST_GROUP],
        ),
    )


def get_mac_multicast_group_test_data():
    test_mac_multicast_group = (
        None,
        ValidIdentifier(root="SampleDetection"),
        Token("ESCAPED_STRING", '"01:00:5E:40:FF:E2"'),
    )

    return TestData(
        input=test_mac_multicast_group,
        expected_result=MacMulticastGroup(name=ValidIdentifier(root="SampleDetection"), address="01:00:5E:40:FF:E2"),
    )


def get_channel_depl_test_data():
    test_channel_depl = (
        None,
        None,
        DEPL_SPEC_FQN,
        CHANNEL_DEPL_NAME,
        BUS_DEPL_FQN,
        (
            {"adapter_fqn": FullyQualifiedName(root=[DEVICE_DEPL_NAME, ADAPTER_NAME])},
            {"endpoint_fqn": FullyQualifiedName(root=[DEVICE_DEPL_NAME, ADAPTER_NAME, NWEP_DEPL_NAME])},
        ),
        ("parameter_set", DEPL_PARAM_SET),
    )

    return TestData(
        input=test_channel_depl,
        expected_result=ChannelDeployment(
            specification=DEPL_SPEC,
            annotations=None,
            name=CHANNEL_DEPL_NAME,
            parameter_set=DEPL_PARAM_SET,
            deployment_elements=[],
            adapters=[FullyQualifiedName(root=[DEVICE_DEPL_NAME, ADAPTER_NAME])],
            endpoints=[FullyQualifiedName(root=[DEVICE_DEPL_NAME, ADAPTER_NAME, NWEP_DEPL_NAME])],
            target=BUS_DEPL_FQN,
        ),
    )


def get_interface_mapping_attribute():
    test_interface_mapping_attribute = ("test_interface_mapping_attribute", ("parameter_set", DEPL_PARAM_SET))
    return TestData(
        input=test_interface_mapping_attribute,
        expected_result=InterfaceMappingAttribute(
            attribute="test_interface_mapping_attribute", parameter_set=DEPL_PARAM_SET
        ),
    )


def get_interface_mapping_broadcast():
    test_interface_mapping_broadcast = ("test_interface_mapping_broadcast", ("parameter_set", DEPL_PARAM_SET))
    return TestData(
        input=test_interface_mapping_broadcast,
        expected_result=InterfaceMappingBroadcast(
            broadcast="test_interface_mapping_broadcast", parameter_set=DEPL_PARAM_SET
        ),
    )


def get_interface_mapping_method():
    test_interface_mapping_method = ("test_interface_mapping_method", ("parameter_set", DEPL_PARAM_SET))
    return TestData(
        input=test_interface_mapping_method,
        expected_result=InterfaceMappingMethod(method="test_interface_mapping_method", parameter_set=DEPL_PARAM_SET),
    )
