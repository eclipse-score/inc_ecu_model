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

import os
from collections import namedtuple
from dataclasses import dataclass
from pathlib import Path

from score.ecu_model.common.version import Version
from score.ecu_model.communication.service_interface import InterfaceDefinition
from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.component_deployment import ComponentDeployment
from score.parsers.franca_parser.model.cdepl.device_deployment import (
    AdapterDeployment,
    AEpGroupDeployment,
    ChannelDeployment,
    ClusterDeployment,
    DeviceDeployment,
)
from score.parsers.franca_parser.model.cdepl.port_deployments import (
    ProvidedPortDeployment,
    RequiredPortDeployment,
)
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fcdl.components import (
    Component,
    ComponentType,
    Prototype,
)
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fcdl.ports import FCPort, FCPortType
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.interface_deployment import (
    EventGroup,
    EventGroupReference,
    InterfaceDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.fdepl.type_collection_deployment import TypeCollectionDeployment
from score.parsers.franca_parser.model.fidl.fidl_file import FIDLFileModel as FIDLFile
from score.parsers.franca_parser.model.franca_file import ImportedNamespace

TestData = namedtuple("TestData", ["input", "expected_result"])
TestData.__test__ = False

CURRENT_DIR = Path(__file__).resolve().parent
FCDL_FILE = "../test_model/base_components.fcdl"
FIDL_FILE = "../test_model/base_interface.fidl"
FDEPL_FILE = "../test_model/base_interface_depl.fdepl"
BASE_FDEPL_FILE = "../test_model/base_spec.fidl"

FIDL_IMPORT_PATH = os.path.normpath(CURRENT_DIR / FIDL_FILE)
FCDL_IMPORT_PATH = os.path.normpath(CURRENT_DIR / FCDL_FILE)
BASE_FDEPL_IMPORT_PATH = os.path.normpath(CURRENT_DIR / BASE_FDEPL_FILE)
FDEPL_IMPORT_PATH = os.path.normpath(CURRENT_DIR / FDEPL_FILE)


# pylint: disable=too-many-instance-attributes
@dataclass
class CDeplModelTestData:
    _service_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="service"), ValidIdentifier(root="deployments")]
        ),
        *(ServiceDeployment(name="svcDeployment"),),
    )

    _depl_spec_test_data = (
        FullyQualifiedName(
            root=[
                ValidIdentifier(root="test"),
                ValidIdentifier(root="deployment"),
                ValidIdentifier(root="specification"),
            ]
        ),
        *(
            DeploymentSpecification(
                name=FullyQualifiedName(root=[ValidIdentifier(root="deploymentSpecification")]),
                base_specifications=[FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")])],
            ),
        ),
    )

    _component_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="component"), ValidIdentifier(root="deployments")]
        ),
        *(ComponentDeployment(name="componentDeployment"),),
    )

    _tc_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="tc"), ValidIdentifier(root="deployments")]
        ),
        *(TypeCollectionDeployment(name="tcDeployment", target=None),),
    )

    _interface_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="interface"), ValidIdentifier(root="deployments")]
        ),
        *(InterfaceDeployment(name="interfaceDeployment", target=None),),
    )

    _device_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="device"), ValidIdentifier(root="deployments")]
        ),
        *(
            DeviceDeployment(
                name="deviceDeployment", adapter_deployments=[AdapterDeployment(name="adapterDeployment")]
            ),
        ),
    )

    _aep_group_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="aep_group"), ValidIdentifier(root="deployments")]
        ),
        *(AEpGroupDeployment(name="aepGroupDeployment"),),
    )

    _channel_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="channel"), ValidIdentifier(root="deployments")]
        ),
        *(ChannelDeployment(name="channelDeployment"),),
    )

    _cluster_depl_test_data = (
        FullyQualifiedName(
            root=[ValidIdentifier(root="test"), ValidIdentifier(root="cluster"), ValidIdentifier(root="deployments")]
        ),
        *(ClusterDeployment(name="clusterDeployment"),),
    )

    def get_service_depl_test_data(self) -> TestData:
        return TestData(
            input=self._service_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="service"),
                        ValidIdentifier(root="deployments"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                service_deployments=[ServiceDeployment(name="svcDeployment")],
            ),
        )

    def get_depl_spec_test_data(self) -> TestData:
        return TestData(
            input=self._depl_spec_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="deployment"),
                        ValidIdentifier(root="specification"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                specifications=[
                    DeploymentSpecification(
                        name=FullyQualifiedName(root=[ValidIdentifier(root="deploymentSpecification")]),
                        base_specifications=[
                            DeploymentSpecification(
                                name=FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")])
                            )
                        ],
                    )
                ],
            ),
        )

    def get_component_depl_test_data(self) -> TestData:
        return TestData(
            input=self._component_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="component"),
                        ValidIdentifier(root="deployments"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                component_deployments=[ComponentDeployment(name="componentDeployment")],
            ),
        )

    def get_tc_depl_test_data(self) -> TestData:
        return TestData(
            input=self._tc_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[ValidIdentifier(root="test"), ValidIdentifier(root="tc"), ValidIdentifier(root="deployments")]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                type_collection_deployments=[TypeCollectionDeployment(name="tcDeployment", target=None)],
            ),
        )

    def get_interface_depl_test_data(self) -> TestData:
        return TestData(
            input=self._interface_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="interface"),
                        ValidIdentifier(root="deployments"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                interface_deployments=[InterfaceDeployment(name="interfaceDeployment", target=None)],
            ),
        )

    def get_device_depl_test_data(self) -> TestData:
        return TestData(
            input=self._device_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="device"),
                        ValidIdentifier(root="deployments"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                device_deployments=[
                    DeviceDeployment(
                        name="deviceDeployment", adapter_deployments=[AdapterDeployment(name="adapterDeployment")]
                    )
                ],
            ),
        )

    def get_aep_group_depl_test_data(self) -> TestData:
        return TestData(
            input=self._aep_group_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="aep_group"),
                        ValidIdentifier(root="deployments"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                aep_group_deployments=[AEpGroupDeployment(name="aepGroupDeployment")],
            ),
        )

    def get_channel_depl_test_data(self) -> TestData:
        return TestData(
            input=self._channel_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="channel"),
                        ValidIdentifier(root="deployments"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                channel_deployments=[ChannelDeployment(name="channelDeployment")],
            ),
        )

    def get_cluster_depl_test_data(self) -> TestData:
        return TestData(
            input=self._cluster_depl_test_data,
            expected_result=ComponentDeploymentModel(
                file_path="",
                namespace=FullyQualifiedName(
                    root=[
                        ValidIdentifier(root="test"),
                        ValidIdentifier(root="cluster"),
                        ValidIdentifier(root="deployments"),
                    ]
                ),
                imported_files=[
                    ImportedNamespace(file_path=FCDL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=BASE_FDEPL_IMPORT_PATH, namespace=None),
                    ImportedNamespace(file_path=FDEPL_IMPORT_PATH, namespace=None),
                ],
                cluster_deployments=[ClusterDeployment(name="clusterDeployment")],
            ),
        )


@dataclass
class ValidFdServiceElements:
    _test_p_port_depl = (
        [],
        None,
        FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfacePPort")]),
        FullyQualifiedName(
            root=[ValidIdentifier(root="base"), ValidIdentifier(root="spec"), ValidIdentifier(root="someSpecification")]
        ),
        None,
        FullyQualifiedName(
            root=[
                ValidIdentifier(root="base"),
                ValidIdentifier(root="interface"),
                ValidIdentifier(root="depl"),
                ValidIdentifier(root="SomeInterfaceDeployment"),
            ]
        ),
        *(
            EventGroupReference(used_event_groups=[ValidIdentifier(root="someEventGroup")], parameter_set=[]),
            (
                "parameter_set",
                [DeploymentParameter(name=ValidIdentifier(root="RequiredSomeIpInstanceID"), value=65123)],
            ),
        ),
    )

    def get_p_port_depl_test_data(self) -> TestData:
        return TestData(
            input=self._test_p_port_depl,
            expected_result=ProvidedPortDeployment(
                specification=DeploymentSpecification(
                    name=FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")])
                ),
                target=valid_p_port,
                parameter_set=[DeploymentParameter(name=ValidIdentifier(root="RequiredSomeIpInstanceID"), value=65123)],
                used_fd_interface=valid_fd_interface,
                event_group_refs=[
                    EventGroupReference(
                        used_event_groups=[
                            EventGroup(
                                container=InterfaceDeployment(
                                    target=None,
                                    name=FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfaceDeployment")]),
                                ),
                                parameter_set=[
                                    DeploymentParameter(name=ValidIdentifier(root="EventGroupIdentifier"), value=2)
                                ],
                                name=ValidIdentifier(root="someEventGroup"),
                            )
                        ]
                    )
                ],
            ),
        )

    _test_r_port_depl = (
        [],
        None,
        FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfaceRPort")]),
        FullyQualifiedName(
            root=[ValidIdentifier(root="base"), ValidIdentifier(root="spec"), ValidIdentifier(root="someSpecification")]
        ),
        None,
        FullyQualifiedName(
            root=[
                ValidIdentifier(root="base"),
                ValidIdentifier(root="interface"),
                ValidIdentifier(root="depl"),
                ValidIdentifier(root="SomeInterfaceDeployment"),
            ]
        ),
        *(
            EventGroupReference(used_event_groups=[ValidIdentifier(root="someEventGroup")], parameter_set=[]),
            (
                "parameter_set",
                [DeploymentParameter(name=ValidIdentifier(root="RequiredSomeIpInstanceID"), value=65123)],
            ),
        ),
    )

    def get_r_port_depl_test_data(self) -> TestData:
        return TestData(
            input=self._test_r_port_depl,
            expected_result=RequiredPortDeployment(
                specification=DeploymentSpecification(
                    name=FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")])
                ),
                target=valid_r_port,
                parameter_set=[DeploymentParameter(name=ValidIdentifier(root="RequiredSomeIpInstanceID"), value=65123)],
                used_fd_interface=valid_fd_interface,
                event_group_refs=[
                    EventGroupReference(
                        used_event_groups=[
                            EventGroup(
                                target=None,
                                container=InterfaceDeployment(
                                    target=None,
                                    name=FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfaceDeployment")]),
                                ),
                                parameter_set=[
                                    DeploymentParameter(name=ValidIdentifier(root="EventGroupIdentifier"), value=2)
                                ],
                                name=ValidIdentifier(root="someEventGroup"),
                            )
                        ]
                    )
                ],
            ),
        )

    _test_svc_depl = (
        [],
        None,
        FullyQualifiedName(
            root=[ValidIdentifier(root="base"), ValidIdentifier(root="spec"), ValidIdentifier(root="someSpecification")]
        ),
        FullyQualifiedName(root=[ValidIdentifier(root="TestSystem"), ValidIdentifier(root="TestApplicationInstance")]),
        ValidIdentifier(root="test_application_deployment_on_someip"),
        *(
            RequiredPortDeployment(target=FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfaceRPort")])),
            ProvidedPortDeployment(target=FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfacePPort")])),
            ("parameter_set", [DeploymentParameter(name="someParameter")]),
        ),
    )

    def get_svc_depl_test_data(self) -> TestData:
        return TestData(
            input=self._test_svc_depl,
            expected_result=ServiceDeployment(
                specification=DeploymentSpecification(
                    name=FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")])
                ),
                prototype=Prototype(
                    name=ValidIdentifier(root="TestApplicationInstance"), component_instance=valid_service_component
                ),
                target=valid_service_component,
                name=ValidIdentifier(root="test_application_deployment_on_someip"),
                parameter_set=[DeploymentParameter(name="someParameter", value=None)],
                port_deployments=[
                    RequiredPortDeployment(target=valid_r_port),
                    ProvidedPortDeployment(target=valid_p_port),
                ],
            ),
        )


valid_fd_interface = InterfaceDeployment(
    specification=DeploymentSpecification(name=FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")])),
    target=InterfaceDefinition(name=ValidIdentifier(root="SomeInterface"), version=Version()),
    name=FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfaceDeployment")]),
    deployment_elements=[
        EventGroup(
            target=None,
            container=InterfaceDeployment(
                name=FullyQualifiedName(root=[ValidIdentifier(root="SomeInterfaceDeployment")]), target=None
            ),
            parameter_set=[DeploymentParameter(name=ValidIdentifier(root="EventGroupIdentifier"), value=2)],
            name=ValidIdentifier(root="someEventGroup"),
        )
    ],
    version=None,
)

valid_r_port = FCPort(
    name=ValidIdentifier(root="SomeInterfaceRPort"),
    type=FCPortType.REQUIRES,
    interface=InterfaceDefinition(name=ValidIdentifier(root="SomeInterface"), version=Version()),
)

valid_p_port = FCPort(
    name=ValidIdentifier(root="SomeInterfacePPort"),
    type=FCPortType.PROVIDES,
    interface=InterfaceDefinition(name=ValidIdentifier(root="SomeInterface"), version=Version()),
)

valid_service_component = Component(
    name=ValidIdentifier(root="TestApplicationBase"), type=ComponentType.SERVICE, ports=[valid_r_port, valid_p_port]
)

valid_device_component = Component(
    name=ValidIdentifier(root="TestDeviceC"), type=ComponentType.DEVICE, ports=[valid_p_port]
)

valid_fidl_import = FIDLFile(
    file_path=FIDL_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="base"), ValidIdentifier(root="interface")]),
    imported_files=[],
    interfaces=[InterfaceDefinition(name=ValidIdentifier(root="SomeInterface"), version=Version())],
)

valid_fcdl_import = FCDLFile(
    file_path=FCDL_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="base"), ValidIdentifier(root="components")]),
    components=[
        valid_device_component,
        valid_service_component,
        Component(
            name=ValidIdentifier(root="TestSystem"),
            container=...,
            type=ComponentType.ROOT,
            extends=None,
            prototypes=[
                Prototype(
                    name=ValidIdentifier(root="TestApplicationInstance"),
                    component_instance=valid_service_component,
                    container=...,
                ),
                Prototype(
                    name=ValidIdentifier(root="TestDeviceC_Instance"),
                    component_instance=valid_device_component,
                    container=...,
                ),
            ],
        ),
    ],
)

valid_base_spec_import = FDEPLFileModel(
    file_path=BASE_FDEPL_IMPORT_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="base"), ValidIdentifier(root="spec")]),
    imported_files=[],
    specifications=[
        DeploymentSpecification(
            name=FullyQualifiedName(root=[ValidIdentifier(root="someSpecification")]),
            container=...,
            base_specifications=[],
            hosts={},
        )
    ],
    interface_deployments=[],
)

valid_spec_import = FDEPLFileModel(
    file_path=FDEPL_IMPORT_PATH,
    namespace=FullyQualifiedName(
        root=[ValidIdentifier(root="base"), ValidIdentifier(root="interface"), ValidIdentifier(root="depl")]
    ),
    interface_deployments=[valid_fd_interface],
)

invalid_event_group_ref = EventGroupReference(
    used_event_groups=[FullyQualifiedName(root=[ValidIdentifier(root="invalid_EventGroup")])]
)

fd_adapter_fqn = FullyQualifiedName(root=[ValidIdentifier(root="test"), ValidIdentifier(root="adapter")])

fd_endpoint_fqn = FullyQualifiedName(root=[ValidIdentifier(root="test"), ValidIdentifier(root="endpoint")])
