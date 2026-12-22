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
from score.parsers.franca_parser.model.cdepl.pdu.frame_deployment import FrameDeployment
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduDeployment,
    PduTriggeringDeployment,
)
from score.parsers.franca_parser.model.fdepl.definition import *
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.specification import *
from score.parsers.franca_parser.model.fdepl.specification import (
    DeploymentPropertyType,
    DeploymentPropertyTypeReference,
    DeploymentSpecification,
    ParameterDeclaration,
    ParameterLiability,
    PropertyFlag,
)
from score.parsers.franca_parser.model.fdepl.type_collection_deployment import *
from score.parsers.franca_parser.model.franca_file import *
from score.parsers.franca_parser.model.fsdl.bus import FSigBus
from score.parsers.franca_parser.model.fsdl.frame import FSigFrame
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile

PDU_DEPL_FILE = PduCdeplFile(
    file_path="pdus_depl.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="Pdus"),
        ]
    ),
    imported_files=[],
    pdu_deployments={
        "example.sample.Pdus.SampleFrame_token01": PduDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleFrame_token01")]),
            annotations=[],
        ),
        "example.sample.Pdus.Payload_token01": PduDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="Payload_token01")]),
            annotations=[],
        ),
    },
    pdu_triggering_deployments={
        "example.sample.Pdus.SampleFrame_Triggering_InSampleSystem_token0": PduTriggeringDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleFrame_Triggering_InSampleSystem_token0")]),
            annotations=[],
        ),
        "example.sample.Pdus.Payload_Triggering_InSampleSystem_token0": PduTriggeringDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="Payload_Triggering_InSampleSystem_token0")]),
            annotations=[],
        ),
    },
)

FRAME_DEPL_FILE = PduCdeplFile(
    file_path="frames_depl.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="Frames"),
        ]
    ),
    imported_files=[],
    frame_deployments={
        "example.sample.Frames.SampleFrame_token0": FrameDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleFrame_token0")]),
            annotations=[],
        ),
        "example.sample.Frames.Payload_token0": FrameDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="Payload_token0")]),
            annotations=[],
        ),
    },
)

HOSTS = {
    "busses": {
        "para01": ParameterDeclaration(
            host="busses",
            name=ValidIdentifier(root="para01"),
            type_reference=DeploymentPropertyTypeReference(
                property_type=DeploymentPropertyType.ENUM,
                enumerators=[ValidIdentifier(root="decreasing"), ValidIdentifier(root="increasing")],
            ),
            liabilities=[
                ParameterLiability(property_flag=PropertyFlag.DEFAULT, default_value=ValidIdentifier(root="decreasing"))
            ],
        )
    },
    "frame_in_bus": {
        "para114": ParameterDeclaration(
            host="frame_in_bus",
            name=ValidIdentifier(root="para114"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        )
    },
}

SPEC_FILE = FDEPLFileModel(
    file_path="network_token0_deployment_spec.cdepl",
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="network")]),
    imported_files=[],
    specifications=[
        DeploymentSpecification(
            name=FullyQualifiedName(root=[ValidIdentifier(root="token0")]),
            annotations=[],
            hosts=HOSTS,
        )
    ],
)

FRAME_FILE = FSDLFile(
    file_path="Frames.fsdl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="SampleNetwork"),
            ValidIdentifier(root="Frames"),
        ]
    ),
    frames={
        "example.SampleNetwork.Frames.frame0": FSigFrame(
            name=FullyQualifiedName(root=[ValidIdentifier(root="frame0")])
        ),
    },
)

BUS_FILE = FSDLFile(
    file_path="SampleNetwork.fsdl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="SampleNetwork"),
            ValidIdentifier(root="Channels"),
        ]
    ),
    imported_files=[],
    buses={
        "example.SampleNetwork.Channels.InSampleSystem": FSigBus(
            name=FullyQualifiedName(root=[ValidIdentifier(root="InSampleSystem")]),
            annotations=[],
        ),
    },
)

BUS_DEPL_FILE = PduCdeplFile(
    file_path="SampleNetwork_token0_token0.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="SampleNetwork"),
            ValidIdentifier(root="Channels"),
        ]
    ),
    imported_files=[
        ImportedNamespace(
            file_path="network_token0_deployment_spec.cdepl",
            namespace=None,
        ),
        ImportedNamespace(
            file_path="frames_depl.cdepl",
            namespace=FullyQualifiedName(
                root=[
                    ValidIdentifier(root="example"),
                    ValidIdentifier(root="sample"),
                    ValidIdentifier(root="Frames"),
                ]
            ),
        ),
        ImportedNamespace(file_path="pdus_depl.cdepl", namespace=None),
        ImportedNamespace(file_path="SampleNetwork.fsdl", namespace=None),
        ImportedNamespace(file_path="Frames.fsdl", namespace=None),
    ],
)

EXPECTED_BUS_DEPLOYMENT_ANNOTATIONS = [
    Annotation("@description: [de] Sample_component_group"),
]

# ========== Bus Deployment Transformer Test Data ==========
# Source: InSampleSystem_token0_token0.cdepl
# Keep this tree and the source Franca file in sync.
BUS_DEPL_TREE = Tree(
    Token("RULE", "pdu_fd_model"),
    [
        Tree(
            Token("RULE", "fd_fqn"),
            [
                Tree(
                    Token("RULE", "fd_valid_id"),
                    [
                        Token("SIMPLE_NAME", "example"),
                    ],
                ),
                Tree(
                    Token("RULE", "fd_valid_id"),
                    [
                        Token("SIMPLE_NAME", "SampleNetwork"),
                    ],
                ),
                Tree(
                    Token("RULE", "fd_valid_id"),
                    [
                        Token("SIMPLE_NAME", "Channels"),
                    ],
                ),
            ],
        ),
        Tree(
            Token("RULE", "fd_pdu_definition"),
            [
                Tree(
                    Token("RULE", "fd_pdu_related_root_element"),
                    [
                        Tree(
                            Token("RULE", "fd_bus"),
                            [
                                Tree(
                                    Token("RULE", "f_annotation_block"),
                                    [
                                        Tree(
                                            Token("RULE", "f_annotation"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_com__ANNOTATION_STRING",
                                                    "@description: [de] Sample_component_group\n",
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                                None,
                                Tree(
                                    Token("RULE", "fd_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "network"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "token0"),
                                            ],
                                        ),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fs_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fs_valid_id"),
                                            [
                                                Token("franca_fsdl__SIMPLE_NAME", "InSampleSystem"),
                                            ],
                                        ),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_valid_id"),
                                    [
                                        Token("SIMPLE_NAME", "InSampleSystem_token0"),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_parameter_set"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_parameter"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "para01"),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_value"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [
                                                                Token("SIMPLE_NAME", "increasing"),
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_frame_nested"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "SampleFrame_token0"),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "SampleFrame_token0_nested"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_pdu_nested"),
                                            [
                                                None,
                                                Tree(
                                                    Token("RULE", "fd_fqn"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [
                                                                Token("SIMPLE_NAME", "SampleFrame_token01"),
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "SampleFrame_token0_nested1"),
                                                    ],
                                                ),
                                                None,
                                                Tree(
                                                    Token("RULE", "triggering_ref"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token("SIMPLE_NAME", "example"),
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token("SIMPLE_NAME", "sample"),
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token("SIMPLE_NAME", "Pdus"),
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token(
                                                                            "SIMPLE_NAME",
                                                                            "SampleFrame_Triggering_InSampleSystem_token0",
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
                                ),
                                Tree(
                                    Token("RULE", "fd_frame_nested"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "Payload_token0"),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "Payload_token0_nested"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_parameter_set"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_parameter"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [
                                                                Token("SIMPLE_NAME", "para114"),
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_value"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "integer"),
                                                                    [
                                                                        Token("E_BIGINTEGER", "2"),
                                                                    ],
                                                                ),
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_pdu_nested"),
                                            [
                                                None,
                                                Tree(
                                                    Token("RULE", "fd_fqn"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [
                                                                Token("SIMPLE_NAME", "Payload_token01"),
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "Payload_token0_nested1"),
                                                    ],
                                                ),
                                                None,
                                                Tree(
                                                    Token("RULE", "triggering_ref"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token("SIMPLE_NAME", "example"),
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token("SIMPLE_NAME", "sample"),
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token("SIMPLE_NAME", "Pdus"),
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [
                                                                        Token(
                                                                            "SIMPLE_NAME",
                                                                            "Payload_Triggering_InSampleSystem_token0",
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
                                ),
                                Tree(
                                    Token("RULE", "fd_frame_nested"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "local_frame"),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "local_frame_nested"),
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
        Tree(
            Token("RULE", "fd_pdu_definition"),
            [
                Tree(
                    Token("RULE", "fd_pdu_related_root_element"),
                    [
                        Tree(
                            Token("RULE", "fd_frame"),
                            [
                                None,
                                Tree(
                                    Token("RULE", "fd_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "network"),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "token0"),
                                            ],
                                        ),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fs_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fs_valid_id"),
                                            [
                                                Token("franca_fsdl__SIMPLE_NAME", "frame0"),
                                            ],
                                        ),
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_valid_id"),
                                    [
                                        Token("SIMPLE_NAME", "local_frame"),
                                    ],
                                ),
                                None,
                                Tree(Token("RULE", "fd_activations"), []),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)
