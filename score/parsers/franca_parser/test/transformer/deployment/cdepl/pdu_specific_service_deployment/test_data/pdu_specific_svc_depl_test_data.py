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

from lark import Token
from lark.tree import Tree

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.fcdl.components import Component, ComponentType, Prototype
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fcdl.ports import FCSignalPort, FCSignalPortType
from score.parsers.franca_parser.model.fdepl.definition import *
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.specification import *
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.franca_file import *
from score.parsers.franca_parser.model.fsdl.frame import FSigFrame

SVC_DEPL_FILE = PduCdeplFile(
    file_path="svc_depl.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="pdu"),
            ValidIdentifier(root="svc_depl"),
        ]
    ),
    imported_files=[
        ImportedNamespace(file_path="network_token0_deployment_spec.cdepl", namespace=None),
        ImportedNamespace(file_path="dvc_comp.fcdl", namespace=None),
    ],
)

SPEC_FILE = FDEPLFileModel(
    file_path="test_deployment_spec.fdepl",
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="system")]),
    imported_files=[],
    specifications=[
        DeploymentSpecification(
            name=FullyQualifiedName(root=[ValidIdentifier(root="test_deployment")]),
            annotations=[],
        )
    ],
)

token0_SPEC_FILE = ComponentDeploymentModel(
    file_path="network_token0_deployment_spec.cdepl",
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="network")]),
    imported_files=[],
    specifications=[
        DeploymentSpecification(
            name=FullyQualifiedName(root=[ValidIdentifier(root="token0")]),
            annotations=[],
        )
    ],
)

DVC_COMP = Component(
    name=ValidIdentifier(root="SampleNode"),
    type=ComponentType.DEVICE,
    ports=[
        FCSignalPort(
            name=ValidIdentifier(root="Testtoken0_Tx_01_TxPort"),
            type=FCSignalPortType.SENDS,
            frame=FSigFrame(name=ValidIdentifier(root="token0DummyFrame_Testtoken0_Tx_01")),
        ),
        FCSignalPort(
            name=ValidIdentifier(root="Testtoken0_Rx_01_RxPort"),
            type=FCSignalPortType.RECEIVES,
            frame=FSigFrame(name=ValidIdentifier(root="token0DummyFrame_Testtoken0_Rx_01")),
        ),
    ],
)

ROOT_COMP = Component(
    name=ValidIdentifier(root="System"),
    type=ComponentType.ROOT,
    prototypes=[
        Prototype(
            name=ValidIdentifier(root="SampleNode"),
            component_instance=DVC_COMP,
        )
    ],
)

DVC_COMP_FILE = FCDLFile(
    file_path="dvc_comp.fcdl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="pdu"),
            ValidIdentifier(root="dvc_comp"),
        ]
    ),
    imported_files=[],
    components=[DVC_COMP, ROOT_COMP],
)

# NOTE: This variable is generated based on the 'test_model/svc_depl.cdepl' file.
# Make sure the above file is updated when changing this variable.
SVC_DEPL_FILE_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "pdu_fd_model"),
            [
                Tree(
                    Token("RULE", "fd_fqn"),
                    [
                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "example")]),
                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "pdu")]),
                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "svc_depl")]),
                    ],
                ),
                Tree(
                    Token("RULE", "fd_pdu_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_pdu_related_root_element"),
                            [
                                None,
                                None,
                                Tree(
                                    Token("RULE", "fd_fqn"),
                                    [
                                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "system")]),
                                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "test_deployment")]),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_service"),
                                            [
                                                Tree(
                                                    Token("RULE", "fc_fqn"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fc_valid_id"),
                                                            [Token("franca_fdepl__franca_fcdl__SIMPLE_NAME", "System")],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fc_valid_id"),
                                                            [
                                                                Token(
                                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                                    "SampleNode",
                                                                )
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "SampleNode_Service")],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_signal_send_port"),
                                                    [
                                                        None,
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fc_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fc_valid_id"),
                                                                    [
                                                                        Token(
                                                                            "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                                            "Testtoken0_Tx_01_TxPort",
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "network")],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "token0")],
                                                                ),
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [Token("SIMPLE_NAME", "Testtoken0_Tx_01_TxPort_token0")],
                                                        ),
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fd_parameter_set"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_parameter"),
                                                                    [
                                                                        Tree(
                                                                            Token("RULE", "fd_valid_id"),
                                                                            [Token("SIMPLE_NAME", "para139")],
                                                                        ),
                                                                        Tree(
                                                                            Token("RULE", "fd_value"),
                                                                            [
                                                                                Tree(
                                                                                    Token("RULE", "string"),
                                                                                    [
                                                                                        Token(
                                                                                            "ESCAPED_STRING",
                                                                                            '"someValue"',
                                                                                        )
                                                                                    ],
                                                                                )
                                                                            ],
                                                                        ),
                                                                    ],
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_signal_mapping"),
                                                            [
                                                                Token("SIMPLE_NAME", "test_signal_1"),
                                                                Tree(
                                                                    Token("RULE", "fd_parameter_set"),
                                                                    [
                                                                        Tree(
                                                                            Token("RULE", "fd_parameter"),
                                                                            [
                                                                                Tree(
                                                                                    Token("RULE", "fd_valid_id"),
                                                                                    [Token("SIMPLE_NAME", "para139")],
                                                                                ),
                                                                                Tree(
                                                                                    Token("RULE", "fd_value"),
                                                                                    [
                                                                                        Tree(
                                                                                            Token("RULE", "string"),
                                                                                            [
                                                                                                Token(
                                                                                                    "ESCAPED_STRING",
                                                                                                    '"someValue"',
                                                                                                )
                                                                                            ],
                                                                                        )
                                                                                    ],
                                                                                ),
                                                                            ],
                                                                        )
                                                                    ],
                                                                ),
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_signal_receive_port"),
                                                    [
                                                        None,
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fc_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fc_valid_id"),
                                                                    [
                                                                        Token(
                                                                            "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                                            "Testtoken0_Rx_01_RxPort",
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "network")],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "token0")],
                                                                ),
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [Token("SIMPLE_NAME", "Testtoken0_Rx_01_RxPort_token0")],
                                                        ),
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fd_parameter_set"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_parameter"),
                                                                    [
                                                                        Tree(
                                                                            Token("RULE", "fd_valid_id"),
                                                                            [Token("SIMPLE_NAME", "para139")],
                                                                        ),
                                                                        Tree(
                                                                            Token("RULE", "fd_value"),
                                                                            [
                                                                                Tree(
                                                                                    Token("RULE", "string"),
                                                                                    [
                                                                                        Token(
                                                                                            "ESCAPED_STRING",
                                                                                            '"someValue"',
                                                                                        )
                                                                                    ],
                                                                                )
                                                                            ],
                                                                        ),
                                                                    ],
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_pdu_mapping"),
                                                            [
                                                                Token("SIMPLE_NAME", "test_pdu_1"),
                                                                Tree(
                                                                    Token("RULE", "fd_parameter_set"),
                                                                    [
                                                                        Tree(
                                                                            Token("RULE", "fd_parameter"),
                                                                            [
                                                                                Tree(
                                                                                    Token("RULE", "fd_valid_id"),
                                                                                    [Token("SIMPLE_NAME", "para139")],
                                                                                ),
                                                                                Tree(
                                                                                    Token("RULE", "fd_value"),
                                                                                    [
                                                                                        Tree(
                                                                                            Token("RULE", "string"),
                                                                                            [
                                                                                                Token(
                                                                                                    "ESCAPED_STRING",
                                                                                                    '"someValue"',
                                                                                                )
                                                                                            ],
                                                                                        )
                                                                                    ],
                                                                                ),
                                                                            ],
                                                                        )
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
                    ],
                ),
            ],
        )
    ],
)
