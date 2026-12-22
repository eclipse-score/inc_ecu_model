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
from pathlib import Path

from lark import Token, Tree

from score.ecu_model.common.version import Version
from score.ecu_model.communication.service_interface import Attribute, Broadcast, InterfaceDefinition, Method
from score.ecu_model.data_types.composite import DataTypeField
from score.ecu_model.data_types.identifier import Identifier, QualifiedName, SelectableIdentifier
from score.ecu_model.data_types.primitives import PrimitiveDataType
from score.parsers.franca_parser.model.fcdl.components import (
    AssemblyConnector,
    Component,
    ComponentType,
    Prototype,
)
from score.parsers.franca_parser.model.fcdl.delegate import Delegate
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fcdl.ports import FCPort, FCPortCardinality, FCPortType
from score.parsers.franca_parser.model.fidl.fidl_file import FIDLFileModel
from score.parsers.franca_parser.model.franca_file import ConditionSet, ImportedNamespace

CURRENT_DIR = Path(__file__).resolve().parent
MODEL_FOLDER = "ComponentModel"

FCDL_FILE_PATH = os.path.normpath(CURRENT_DIR / MODEL_FOLDER)
FCDL_IMPORT_FILE_PATH = f"{FCDL_FILE_PATH}/TestStart.fcdl"
ROOT_COMPONENT_FILE_PATH = f"{FCDL_FILE_PATH}/TestComponents.fcdl"
FIDL_IMPORT_FILE_PATH = f"{FCDL_FILE_PATH}/ComponentImports.fidl"
DUPLICATE_INTERFACE_FIDL_IMPORT_FILE_PATH = f"{FCDL_FILE_PATH}/DuplicatedInterface.fidl"
CONDITION_SET_PASS_FILE_PATH = f"{FCDL_FILE_PATH}/TestConditionSet_Pass.fcdl"
CONDITION_SET_FAIL_NO_PARENT_PATH = f"{FCDL_FILE_PATH}/TestConditionSet_Fail_NoParent.fcdl"
CONDITION_SET_FAIL_CHILD_SUPERSET_PATH = f"{FCDL_FILE_PATH}/TestConditionSet_Fail_ChildSuperset.fcdl"
CONDITION_SET_FAIL_DISJOINT_PATH = f"{FCDL_FILE_PATH}/TestConditionSet_Fail_Disjoint.fcdl"
CONDITION_SET_FAIL_PARTIAL_OVERLAP_PATH = f"{FCDL_FILE_PATH}/TestConditionSet_Fail_PartialOverlap.fcdl"

FIDL_IMPORT_FILE = FIDLFileModel(
    file_path=FIDL_IMPORT_FILE_PATH,
    namespace=QualifiedName(root=[Identifier(root="comp"), Identifier(root="imports")]),
    imported_files=[],
    interfaces=[
        InterfaceDefinition(
            name=Identifier(root="MyTestInterface"),
            methods={member.name: member for member in []},
            broadcasts={
                member.name: member
                for member in [
                    Broadcast(
                        name=SelectableIdentifier(root=[Identifier(root="MyTestBroadcast")][0].as_str),
                        outputs=[DataTypeField(name=Identifier(root="info"), data_type=PrimitiveDataType.INT8)],
                    ),
                    Broadcast(
                        name=SelectableIdentifier(root=[Identifier(root="MyTestBroadcast2")][0].as_str),
                        outputs=[DataTypeField(name=Identifier(root="info"), data_type=PrimitiveDataType.INT8)],
                    ),
                ]
            },
            attributes={member.name: member for member in []},
            version=Version(),
            namespace="comp.imports",
        ),
        InterfaceDefinition(
            name=Identifier(root="FullyInterface"),
            methods={
                member.name: member
                for member in [
                    Method(
                        name=SelectableIdentifier(root=[Identifier(root="MyTestMethod")][0].as_str),
                        inputs=[DataTypeField(name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8)],
                        outputs=[DataTypeField(name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8)],
                    ),
                    Method(
                        name=SelectableIdentifier(root=[Identifier(root="MyTestMethod2")][0].as_str),
                        inputs=[DataTypeField(name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8)],
                        outputs=[DataTypeField(name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8)],
                    ),
                ]
            },
            broadcasts={member.name: member for member in []},
            attributes={member.name: member for member in []},
            version=Version(),
            namespace="comp.imports",
        ),
    ],
    type_collections=[],
)

DUPLICATE_INTERFACE_FIDL_IMPORT_FILE = FIDLFileModel(
    file_path=DUPLICATE_INTERFACE_FIDL_IMPORT_FILE_PATH,
    namespace=QualifiedName(root=[Identifier(root="comp"), Identifier(root="duplicate")]),
    interfaces=[
        InterfaceDefinition(name=Identifier(root="MyTestInterface"), version=Version(), namespace="comp.imports")
    ],
)

fcdl_namespace = QualifiedName(root=[Identifier(root="test"), Identifier(root="components")])

valid_device_component_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "test")]),
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "components")]),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(Token("RULE", "device"), []),
                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "SampleDeviceComponent")]),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "comp"),
                                                Token("SIMPLE_NAME", "imports"),
                                                Token("SIMPLE_NAME", "MyTestInterface"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [Token("SIMPLE_NAME", "SampleRequiredPort")],
                                        ),
                                        Tree(Token("RULE", "fully"), []),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(Token("RULE", "interface_id"), [Token("SIMPLE_NAME", "FullyInterface")]),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [Token("SIMPLE_NAME", "SampleProvidedPort")],
                                        ),
                                    ],
                                )
                            ],
                        ),
                    ],
                )
            ],
        ),
    ],
)

valid_service_component_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "test")]),
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "components")]),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(Token("RULE", "service"), []),
                        Tree(
                            Token("RULE", "fc_valid_id"),
                            [Token("SIMPLE_NAME", "TestServiceComponent")],
                        ),
                        Tree(
                            Token("RULE", "fc_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fc_valid_id"),
                                    [Token("SIMPLE_NAME", "SampleServiceComponent")],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [Token("SIMPLE_NAME", "MyTestInterface")],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [Token("SIMPLE_NAME", "Test_R")],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_subselect"),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "include_subselect",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "subselect_element",
                                                            ),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "subselect_broadcast",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "referenced_id",
                                                                            ),
                                                                            [
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "MyTestBroadcast",
                                                                                )
                                                                            ],
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        )
                                                    ],
                                                ),
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "include_subselect",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "subselect_element",
                                                            ),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "subselect_broadcast",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "referenced_id",
                                                                            ),
                                                                            [
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "MyTestBroadcast2",
                                                                                )
                                                                            ],
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        )
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(Token("RULE", "cardinality"), []),
                                        Tree(Token("RULE", "internal"), []),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_provided_port"),
                                    [
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [Token("SIMPLE_NAME", "FullyInterface")],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [Token("SIMPLE_NAME", "FullyInterface_In")],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_subselect"),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "exclude_subselect",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "subselect_element",
                                                            ),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "subselect_method",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "referenced_id",
                                                                            ),
                                                                            [
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "MyTestMethod",
                                                                                )
                                                                            ],
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        )
                                                    ],
                                                ),
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "unsupported_subselect",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "subselect_element",
                                                            ),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "subselect_method",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "referenced_id",
                                                                            ),
                                                                            [
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "MyTestMethod2",
                                                                                )
                                                                            ],
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        )
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(Token("RULE", "internal"), []),
                                        Tree(Token("RULE", "fully"), []),
                                    ],
                                )
                            ],
                        ),
                    ],
                )
            ],
        ),
    ],
)

valid_root_component_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "test")]),
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "components")]),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(Token("RULE", "root"), []),
                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "SampleBlackboxRoot")]),
                        Tree(
                            Token("RULE", "fc_fqn"),
                            [Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "SampleRootComponent")])],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_prototype"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fc_valid_id"),
                                                    [Token("SIMPLE_NAME", "SampleImportedDevice")],
                                                )
                                            ],
                                        ),
                                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "SampleECU")]),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_prototype"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fc_valid_id"),
                                                    [Token("SIMPLE_NAME", "SampleServiceComponent")],
                                                )
                                            ],
                                        ),
                                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "SampleService")]),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_assembly_connector"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_connecting_interface_port"),
                                            [
                                                Tree(
                                                    Token("RULE", "fc_source_comp"),
                                                    [
                                                        Token("SIMPLE_NAME", "SampleECU"),
                                                        Token("SIMPLE_NAME", "SampleRequiredPort"),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fc_target_comp"),
                                                    [
                                                        Token("SIMPLE_NAME", "SampleService"),
                                                        Token("SIMPLE_NAME", "SampleProvidedPort"),
                                                    ],
                                                ),
                                            ],
                                        )
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_delegate_connector"),
                                    [
                                        Tree(Token("RULE", "port_kind"), [Tree(Token("RULE", "port_provided"), [])]),
                                        Tree(
                                            Token("RULE", "fc_outer"),
                                            [
                                                Tree(
                                                    Token("RULE", "fc_valid_id"),
                                                    [Token("SIMPLE_NAME", "SampleBasePort")],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_inner"),
                                            [
                                                Token("SIMPLE_NAME", "SampleService"),
                                                Token("SIMPLE_NAME", "SampleProvidedPort"),
                                            ],
                                        ),
                                    ],
                                )
                            ],
                        ),
                    ],
                )
            ],
        ),
    ],
)

VALID_SERVICE_COMPONENT = Component(
    name=Identifier(root="serverService"),
    type="service",
    ports=[
        FCPort(
            name=Identifier(root="serverPort"),
            type="PROVIDES",
            interface=None,
        )
    ],
)

container_of_components = FCDLFile(
    file_path=ROOT_COMPONENT_FILE_PATH,
    namespace=QualifiedName(root=[Identifier(root="test"), Identifier(root="components")]),
    imported_files=[],
    components=[
        Component(
            name=Identifier(root="serverService"),
            annotations=[],
            version=None,
            container=None,
            type="service",
            extends=None,
            prototypes=[],
            ports=[
                FCPort(
                    name=Identifier(root="serverPort"),
                    annotations=[],
                    fully_=False,
                    internal_=False,
                    version=None,
                    container=None,
                    type="PROVIDES",
                    interface=None,
                    cardinality=None,
                    sub_selections_include=[],
                    sub_selections_exclude=[],
                    sub_selections_unsupported=[],
                )
            ],
            delegates=[],
            injections=[],
            assemblies=[],
        ),
        Component(
            name=Identifier(root="SampleDeviceComponent"),
            annotations=[],
            version=None,
            container=...,
            type=ComponentType.DEVICE,
            extends=None,
            prototypes=[],
            ports=[
                FCPort(
                    name=Identifier(root="SampleRequiredPort"),
                    annotations=[],
                    fully_=True,
                    internal_=False,
                    version=None,
                    container=...,
                    type=FCPortType.REQUIRES,
                    interface=InterfaceDefinition(
                        name=Identifier(root="MyTestInterface"),
                        methods={member.name: member for member in []},
                        broadcasts={
                            member.name: member
                            for member in [
                                Broadcast(
                                    name=SelectableIdentifier(
                                        root=[
                                            Identifier(root="MyTestBroadcast"),
                                        ][0].as_str
                                    ),
                                    outputs=[
                                        DataTypeField(name=Identifier(root="info"), data_type=PrimitiveDataType.INT8)
                                    ],
                                )
                            ]
                        },
                        attributes={member.name: member for member in []},
                        version=Version(),
                        namespace="comp.imports",
                    ),
                    cardinality=None,
                    sub_selections_include=[],
                    sub_selections_exclude=[],
                    sub_selections_unsupported=[],
                ),
                FCPort(
                    name=Identifier(root="SampleProvidedPort"),
                    annotations=[],
                    fully_=False,
                    internal_=False,
                    version=None,
                    container=...,
                    type=FCPortType.REQUIRES,
                    interface=InterfaceDefinition(
                        name=Identifier(root="FullyInterface"),
                        methods={
                            member.name: member
                            for member in [
                                Method(
                                    name=SelectableIdentifier(
                                        root=[
                                            Identifier(root="MyTestMethod"),
                                        ][0].as_str
                                    ),
                                    inputs=[
                                        DataTypeField(
                                            name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8
                                        )
                                    ],
                                    outputs=[
                                        DataTypeField(
                                            name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8
                                        )
                                    ],
                                )
                            ]
                        },
                        broadcasts={member.name: member for member in []},
                        attributes={member.name: member for member in []},
                        version=Version(),
                        namespace="comp.imports",
                    ),
                    cardinality=None,
                    sub_selections_include=[],
                    sub_selections_exclude=[],
                    sub_selections_unsupported=[],
                ),
            ],
            delegates=[],
            injections=[],
            assemblies=[],
        ),
    ],
    realizations=[],
    devices=[],
    gateways=[],
)

expected_device_component = Component(
    name=Identifier(root="SampleDeviceComponent"),
    annotations=[],
    version=None,
    container=container_of_components,
    type=ComponentType.DEVICE,
    extends=None,
    prototypes=[],
    ports=[
        FCPort(
            name=Identifier(root="SampleRequiredPort"),
            annotations=[],
            fully_=True,
            internal_=False,
            version=None,
            container=...,
            type=FCPortType.REQUIRES,
            interface=InterfaceDefinition(
                name=Identifier(root="MyTestInterface"),
                methods={member.name: member for member in []},
                broadcasts={
                    member.name: member
                    for member in [
                        Broadcast(
                            name=SelectableIdentifier(
                                root=[
                                    Identifier(root="MyTestBroadcast"),
                                ][0].as_str
                            ),
                            outputs=[DataTypeField(name=Identifier(root="info"), data_type=PrimitiveDataType.INT8)],
                        )
                    ]
                },
                attributes={member.name: member for member in []},
                version=Version(),
                namespace="comp.imports",
            ),
            cardinality=None,
            sub_selections_include=[],
            sub_selections_exclude=[],
            sub_selections_unsupported=[],
        ),
        FCPort(
            name=Identifier(root="SampleProvidedPort"),
            annotations=[],
            fully_=False,
            internal_=False,
            version=None,
            container=...,
            type=FCPortType.REQUIRES,
            interface=InterfaceDefinition(
                name=Identifier(root="FullyInterface"),
                methods={
                    member.name: member
                    for member in [
                        Method(
                            name=SelectableIdentifier(
                                root=[
                                    Identifier(root="MyTestMethod"),
                                ][0].as_str
                            ),
                            inputs=[DataTypeField(name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8)],
                            outputs=[
                                DataTypeField(name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8)
                            ],
                        )
                    ]
                },
                broadcasts={member.name: member for member in []},
                attributes={member.name: member for member in []},
                version=Version(),
                namespace="comp.imports",
            ),
            cardinality=None,
            sub_selections_include=[],
            sub_selections_exclude=[],
            sub_selections_unsupported=[],
        ),
    ],
    delegates=[],
    injections=[],
    assemblies=[],
)

fidl_container = FIDLFileModel(
    file_path=FIDL_IMPORT_FILE_PATH,
    namespace=QualifiedName(root=[Identifier(root="comp"), Identifier(root="imports")]),
    imported_files=[],
    interfaces=[
        ...,
        InterfaceDefinition(
            name=Identifier(root="FullyInterface"),
            methods={
                member.name: member
                for member in [
                    Method(
                        name=SelectableIdentifier(
                            root=[
                                Identifier(root="MyTestMethod"),
                            ][0].as_str
                        ),
                        inputs=[DataTypeField(name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8)],
                        outputs=[DataTypeField(name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8)],
                    )
                ]
            },
            broadcasts={member.name: member for member in []},
            attributes={member.name: member for member in []},
            version=Version(),
            namespace="comp.imports",
        ),
    ],
    type_collections=[],
)
component_interface_1 = InterfaceDefinition(
    name=Identifier(root="MyTestInterface"),
    methods={member.name: member for member in []},
    broadcasts={
        member.name: member
        for member in [
            Broadcast(
                name=SelectableIdentifier(
                    root=[
                        Identifier(root="MyTestBroadcast"),
                    ][0].as_str
                ),
                outputs=[DataTypeField(name=Identifier(root="info"), data_type=PrimitiveDataType.INT8)],
            )
        ]
    },
    attributes={member.name: member for member in []},
    version=Version(),
    namespace="comp.imports",
)
component_interface_2 = InterfaceDefinition(
    name=Identifier(root="FullyInterface"),
    methods={
        member.name: member
        for member in [
            Method(
                name=SelectableIdentifier(
                    root=[
                        Identifier(root="MyTestMethod"),
                    ][0].as_str
                ),
                inputs=[DataTypeField(name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8)],
                outputs=[DataTypeField(name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8)],
            )
        ]
    },
    broadcasts={member.name: member for member in []},
    attributes={member.name: member for member in []},
    version=Version(),
    namespace="comp.imports",
)

extend_elem = Component(
    name=Identifier(root="SampleServiceComponent"),
    annotations=[],
    version=None,
    container=None,
    type=ComponentType.SERVICE,
    extends=None,
    prototypes=[],
    ports=[
        FCPort(
            name=Identifier(root="SampleProvidedPort"),
            annotations=[],
            fully_=True,
            internal_=False,
            version=None,
            container=...,
            type=FCPortType.PROVIDES,
            interface=component_interface_1,
            cardinality=None,
            sub_selections_include=[],
            sub_selections_exclude=[],
            sub_selections_unsupported=[],
        )
    ],
    delegates=[],
    injections=[],
    assemblies=[],
)

expected_service_component = Component(
    name=Identifier(root="TestServiceComponent"),
    annotations=[],
    version=None,
    container=container_of_components,
    type=ComponentType.SERVICE,
    extends=extend_elem,
    prototypes=[],
    ports=[
        FCPort(
            name=Identifier(root="Test_R"),
            annotations=[],
            fully_=False,
            internal_=True,
            version=None,
            container=...,
            type=FCPortType.REQUIRES,
            interface=component_interface_1,
            cardinality=FCPortCardinality.OPTIONAL,
            sub_selections_include=[
                Broadcast(
                    name=SelectableIdentifier(
                        root=[
                            Identifier(root="MyTestBroadcast"),
                        ][0].as_str
                    ),
                    outputs=[DataTypeField(name=Identifier(root="info"), data_type=PrimitiveDataType.INT8)],
                ),
                Broadcast(
                    name=SelectableIdentifier(
                        root=[
                            Identifier(root="MyTestBroadcast2"),
                        ][0].as_str
                    ),
                    outputs=[DataTypeField(name=Identifier(root="info"), data_type=PrimitiveDataType.INT8)],
                ),
            ],
        ),
        FCPort(
            name=Identifier(root="FullyInterface_In"),
            annotations=[],
            fully_=True,
            internal_=True,
            version=None,
            container=...,
            type=FCPortType.PROVIDES,
            interface=component_interface_2,
            cardinality=None,
            sub_selections_exclude=[
                Method(
                    name=SelectableIdentifier(
                        root=[
                            Identifier(root="MyTestMethod"),
                        ][0].as_str
                    ),
                    inputs=[DataTypeField(name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8)],
                    outputs=[DataTypeField(name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8)],
                )
            ],
            sub_selections_unsupported=[
                Method(
                    name=SelectableIdentifier(
                        root=[
                            Identifier(root="MyTestMethod2"),
                        ][0].as_str
                    ),
                    inputs=[DataTypeField(name=Identifier(root="sample_in"), data_type=PrimitiveDataType.INT8)],
                    outputs=[DataTypeField(name=Identifier(root="payload_out"), data_type=PrimitiveDataType.INT8)],
                )
            ],
        ),
        FCPort(
            name=Identifier(root="SampleProvidedPort"),
            annotations=[],
            fully_=True,
            internal_=False,
            version=None,
            container=...,
            type=FCPortType.PROVIDES,
            interface=component_interface_1,
            cardinality=None,
            sub_selections_include=[],
            sub_selections_exclude=[],
            sub_selections_unsupported=[],
        ),
    ],
    delegates=[],
    injections=[],
    assemblies=[],
)

assembly_component = Component(
    name=Identifier(root="SampleImportedDevice"),
    annotations=[],
    version=None,
    container=...,
    type=ComponentType.DEVICE,
    extends=None,
    prototypes=[],
    ports=[
        FCPort(
            name=Identifier(root="SampleRequiredPort"),
            annotations=[],
            fully_=True,
            internal_=False,
            version=None,
            container=...,
            type=FCPortType.REQUIRES,
            interface=component_interface_1,
            cardinality=None,
            sub_selections_include=[],
            sub_selections_exclude=[],
            sub_selections_unsupported=[],
        )
    ],
)

delegate_element = Delegate(
    port_type="provided",
    source_port=FCPort(name=Identifier(root="SampleBasePort"), type=FCPortType.PROVIDES),
    destination_port=FCPort(name=Identifier(root="SampleProvidedPort"), type=FCPortType.PROVIDES),
)

base_root_component = Component(
    name=Identifier(root="SampleRootComponent"),
    ports=[FCPort(name=Identifier(root="SampleBasePort"), type=FCPortType.PROVIDES)],
)

expected_root_component = Component(
    name=Identifier(root="SampleBlackboxRoot"),
    annotations=[],
    version=None,
    container=container_of_components,
    type=ComponentType.ROOT,
    extends=base_root_component,
    prototypes=[
        Prototype(name=Identifier(root="SampleECU"), component_instance=assembly_component, container=...),
        Prototype(name=Identifier(root="SampleService"), component_instance=extend_elem, container=...),
    ],
    ports=[],
    delegates=[delegate_element],
    assemblies=[
        AssemblyConnector(
            interface=False,
            frame=False,
            source=FCPort(
                name=Identifier(root="SampleRequiredPort"),
                annotations=[],
                fully_=True,
                internal_=False,
                version=None,
                container=expected_device_component,
                type=FCPortType.REQUIRES,
                interface=component_interface_1,
                cardinality=None,
                sub_selections_include=[],
                sub_selections_exclude=[],
                sub_selections_unsupported=[],
            ),
            destination=FCPort(
                name=Identifier(root="SampleProvidedPort"),
                annotations=[],
                fully_=True,
                internal_=False,
                version=None,
                container=extend_elem,
                type=FCPortType.PROVIDES,
                interface=component_interface_1,
                cardinality=None,
                sub_selections_include=[],
                sub_selections_exclude=[],
                sub_selections_unsupported=[],
            ),
        )
    ],
)


FCDL_IMPORT_FILE = FCDLFile(
    file_path=FCDL_IMPORT_FILE_PATH,
    namespace=QualifiedName(root=[Identifier(root="test"), Identifier(root="start")]),
    imported_files=[ImportedNamespace(file_path=FIDL_IMPORT_FILE_PATH, namespace=None)],
    components=[
        base_root_component,
        extend_elem,
        Component(
            name=Identifier(root="SampleImportedDevice"),
            annotations=[],
            version=None,
            container=...,
            type=ComponentType.DEVICE,
            extends=None,
            prototypes=[],
            ports=[
                FCPort(
                    name=Identifier(root="SampleRequiredPort"),
                    annotations=[],
                    fully_=True,
                    internal_=False,
                    version=None,
                    container=...,
                    type=FCPortType.REQUIRES,
                    interface=component_interface_1,
                    cardinality=None,
                    sub_selections_include=[],
                    sub_selections_exclude=[],
                    sub_selections_unsupported=[],
                )
            ],
            delegates=[],
            injections=[],
            assemblies=[],
        ),
    ],
    realizations=[],
    devices=[],
    gateways=[],
)


unresolved_assembly_missing_source = AssemblyConnector(
    interface=False,
    frame=False,
    source=QualifiedName(root=[Identifier(root="SampleECU"), Identifier(root="SampleRequiredPort_missing")]),
    destination=QualifiedName(root=[Identifier(root="SampleService"), Identifier(root="SampleProvidedPort")]),
)

unresolved_assembly_missing_destination = AssemblyConnector(
    interface=False,
    frame=False,
    source=QualifiedName(root=[Identifier(root="SampleECU"), Identifier(root="SampleRequiredPort")]),
    destination=QualifiedName(root=[Identifier(root="SampleService"), Identifier(root="SampleProvidedPort_missing")]),
)

rc_missing_assembly_source = Component(
    name=Identifier(root="SampleBlackboxRoot"),
    annotations=[],
    version=None,
    container=container_of_components,
    type=ComponentType.ROOT,
    extends=None,
    prototypes=[
        Prototype(name=Identifier(root="SampleECU"), component_instance=assembly_component, container=...),
        Prototype(name=Identifier(root="SampleService"), component_instance=extend_elem, container=...),
    ],
    ports=[],
    delegates=[],
    injections=[],
    assemblies=[unresolved_assembly_missing_source],
)

rc_missing_assembly_destination = Component(
    name=Identifier(root="SampleBlackboxRoot"),
    annotations=[],
    version=None,
    container=container_of_components,
    type=ComponentType.ROOT,
    extends=None,
    prototypes=[
        Prototype(name=Identifier(root="SampleECU"), component_instance=assembly_component, container=...),
        Prototype(name=Identifier(root="SampleService"), component_instance=extend_elem, container=...),
    ],
    ports=[],
    delegates=[],
    injections=[],
    assemblies=[unresolved_assembly_missing_destination],
)


interface_with_missing_elements = InterfaceDefinition(
    name=Identifier(root="TestInterface1"),
    methods={
        member.name: member
        for member in [Method(name=SelectableIdentifier(root=[Identifier(root="TestMethod1")][0].as_str))]
    },
    broadcasts={
        member.name: member
        for member in [Broadcast(name=SelectableIdentifier(root=[Identifier(root="TestBroadcast1")][0].as_str))]
    },
    attributes={
        member.name: member
        for member in [Attribute(name=Identifier(root="TestAttribute1"), data_type=PrimitiveDataType.INT8)]
    },
    version=Version(),
    namespace="comp.imports",
)

missing_method = {"method": QualifiedName(root=[Identifier(root="MissingMethod")])}

missing_broadcast = {"broadcast": QualifiedName(root=[Identifier(root="MissingBroadcast")])}

missing_attribute = {"attribute": QualifiedName(root=[Identifier(root="MissingAttribute")])}

missing_interface = QualifiedName(root=[Identifier(root="MissingInterface")])

more_than_one_reference_interface = QualifiedName(root=[Identifier(root="MyTestInterface")])

missing_base_component = Component(
    name=Identifier(root="InvalidComponent"),
    annotations=[],
    version=None,
    extends=QualifiedName(root=[Identifier(root="InvalidBaseComponent")]),
)

# ========== Condition Set Pass Test Data ==========
# Source: TestConditionSet_Pass.fcdl
# Keep this tree and the .fcdl in sync.
valid_condition_set_component_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(
                    Token("RULE", "fc_valid_id"),
                    [
                        Token("SIMPLE_NAME", "test"),
                    ],
                ),
                Tree(
                    Token("RULE", "fc_valid_id"),
                    [
                        Token("SIMPLE_NAME", "components"),
                    ],
                ),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(
                            Token("RULE", "fc_annotation_block"),
                            [
                                Tree(
                                    Token("RULE", "fc_annotation"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_builtin_annotation_type"),
                                            [
                                                Token("FC_BUILTIN_ANNOTATION_TYPE", "@external_id"),
                                            ],
                                        ),
                                        Token("ANNOTATION_VALUE", ": for test\n"),
                                    ],
                                ),
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_condition_set"),
                            [
                                Token("CONSTRAINT_ID", "#SAMPLE25"),
                                Token("CONSTRAINT_ID", "#SAMPLE30"),
                            ],
                        ),
                        Tree(Token("RULE", "device"), []),
                        Tree(
                            Token("RULE", "fc_valid_id"),
                            [
                                Token("SIMPLE_NAME", "ValidConditionSetComponent"),
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_condition_set"),
                                            [
                                                Token("CONSTRAINT_ID", "#SAMPLE25"),
                                                Token("CONSTRAINT_ID", "#SAMPLE30"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "comp"),
                                                Token("SIMPLE_NAME", "imports"),
                                                Token("SIMPLE_NAME", "MyTestInterface"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "CondPort"),
                                            ],
                                        ),
                                        Tree(Token("RULE", "fully"), []),
                                    ],
                                ),
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_provided_port"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_condition_set"),
                                            [
                                                Token("CONSTRAINT_ID", "#SAMPLE25"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "FullyInterface"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "CondPort_1"),
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_provided_port"),
                                    [
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "FullyInterface"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "CondPort_2"),
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)

expected_condition_set_component = Component(
    name=Identifier(root="ValidConditionSetComponent"),
    type=ComponentType.DEVICE,
    condition=ConditionSet(conditions={"SAMPLE25", "SAMPLE30"}),
    ports=[
        FCPort(
            name=Identifier(root="CondPort"),
            type=FCPortType.REQUIRES,
            fully_=True,
            condition=ConditionSet(conditions={"SAMPLE25", "SAMPLE30"}),
            interface=component_interface_1,
        ),
        FCPort(
            name=Identifier(root="CondPort_1"),
            type=FCPortType.PROVIDES,
            condition=ConditionSet(conditions={"SAMPLE25"}),
            interface=component_interface_2,
        ),
        FCPort(
            name=Identifier(root="CondPort_2"),
            type=FCPortType.PROVIDES,
            condition=None,
            interface=component_interface_2,
        ),
    ],
)

# ========== Condition Set Fail Test Data ==========
# Source: TestConditionSet_Fail_*.fcdl
# Keep these trees and the .fcdl files in sync.

# Scenario: parent no condition, child has (#SAMPLE25) → FAIL
fail_no_parent_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "test")]),
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "components")]),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(Token("RULE", "device"), []),
                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "NoParentCondComponent")]),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(Token("RULE", "fc_condition_set"), [Token("CONSTRAINT_ID", "#SAMPLE25")]),
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "comp"),
                                                Token("SIMPLE_NAME", "imports"),
                                                Token("SIMPLE_NAME", "MyTestInterface"),
                                            ],
                                        ),
                                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "FailPort")]),
                                        Tree(Token("RULE", "fully"), []),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)

# Scenario: parent (#SAMPLE25), child (#SAMPLE25 #SAMPLE30) — child is superset → FAIL
fail_child_superset_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "test")]),
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "components")]),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(Token("RULE", "fc_condition_set"), [Token("CONSTRAINT_ID", "#SAMPLE25")]),
                        Tree(Token("RULE", "device"), []),
                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "ChildSupersetComponent")]),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_condition_set"),
                                            [
                                                Token("CONSTRAINT_ID", "#SAMPLE25"),
                                                Token("CONSTRAINT_ID", "#SAMPLE30"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "comp"),
                                                Token("SIMPLE_NAME", "imports"),
                                                Token("SIMPLE_NAME", "MyTestInterface"),
                                            ],
                                        ),
                                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "FailPort")]),
                                        Tree(Token("RULE", "fully"), []),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)

# Scenario: parent (#SAMPLE25 #SAMPLE30), child (#SAMPLE35) — completely disjoint → FAIL
fail_disjoint_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "test")]),
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "components")]),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(
                            Token("RULE", "fc_condition_set"),
                            [
                                Token("CONSTRAINT_ID", "#SAMPLE25"),
                                Token("CONSTRAINT_ID", "#SAMPLE30"),
                            ],
                        ),
                        Tree(Token("RULE", "device"), []),
                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "DisjointCondComponent")]),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(Token("RULE", "fc_condition_set"), [Token("CONSTRAINT_ID", "#SAMPLE35")]),
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "comp"),
                                                Token("SIMPLE_NAME", "imports"),
                                                Token("SIMPLE_NAME", "MyTestInterface"),
                                            ],
                                        ),
                                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "FailPort")]),
                                        Tree(Token("RULE", "fully"), []),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)

# Scenario: parent (#SAMPLE25 #SAMPLE30), child (#SAMPLE25 #SAMPLE35) — partial overlap, extra #SAMPLE35 → FAIL
fail_partial_overlap_tree = Tree(
    Token("RULE", "fc_model"),
    [
        Tree(
            Token("RULE", "fc_fqn"),
            [
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "test")]),
                Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "components")]),
            ],
        ),
        Tree(
            Token("RULE", "fc_model_elements"),
            [
                Tree(
                    Token("RULE", "fc_component"),
                    [
                        Tree(
                            Token("RULE", "fc_condition_set"),
                            [
                                Token("CONSTRAINT_ID", "#SAMPLE25"),
                                Token("CONSTRAINT_ID", "#SAMPLE30"),
                            ],
                        ),
                        Tree(Token("RULE", "device"), []),
                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "PartialOverlapComponent")]),
                        Tree(
                            Token("RULE", "fc_component_element"),
                            [
                                Tree(
                                    Token("RULE", "fc_required_port"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_condition_set"),
                                            [
                                                Token("CONSTRAINT_ID", "#SAMPLE25"),
                                                Token("CONSTRAINT_ID", "#SAMPLE35"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "interface_id"),
                                            [
                                                Token("SIMPLE_NAME", "comp"),
                                                Token("SIMPLE_NAME", "imports"),
                                                Token("SIMPLE_NAME", "MyTestInterface"),
                                            ],
                                        ),
                                        Tree(Token("RULE", "fc_valid_id"), [Token("SIMPLE_NAME", "FailPort")]),
                                        Tree(Token("RULE", "fully"), []),
                                    ],
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)
