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
        "example.sample.Pdus.SampleFrame_PDUTUNNEL1": PduDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleFrame_PDUTUNNEL1")]),
            annotations=[],
        ),
        "example.sample.Pdus.Payload_PDUTUNNEL1": PduDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="Payload_PDUTUNNEL1")]),
            annotations=[],
        ),
    },
    pdu_triggering_deployments={
        "example.sample.Pdus.SampleFrame_Triggering_InSampleSystem_PduTunnel": PduTriggeringDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleFrame_Triggering_InSampleSystem_PduTunnel")]),
            annotations=[],
        ),
        "example.sample.Pdus.Payload_Triggering_InSampleSystem_PduTunnel": PduTriggeringDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="Payload_Triggering_InSampleSystem_PduTunnel")]),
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
        "example.sample.Frames.SampleFrame_PDUTUNNEL": FrameDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleFrame_PDUTUNNEL")]),
            annotations=[],
        ),
        "example.sample.Frames.Payload_PDUTUNNEL": FrameDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="Payload_PDUTUNNEL")]),
            annotations=[],
        ),
    },
)

HOSTS = {
    "busses": {
        "FieldbusBusBitOrder": ParameterDeclaration(
            host="busses",
            name=ValidIdentifier(root="FieldbusBusBitOrder"),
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
        "param": ParameterDeclaration(
            host="frame_in_bus",
            name=ValidIdentifier(root="param"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        )
    },
}

SPEC_FILE = FDEPLFileModel(
    file_path="network_pduTunnel_deployment_spec.cdepl",
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="network")]),
    imported_files=[],
    specifications=[
        DeploymentSpecification(
            name=FullyQualifiedName(root=[ValidIdentifier(root="pduTunnel")]),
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
    file_path="SampleNetwork_PDUTUNNEL_pduTunnel.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="SampleNetwork"),
            ValidIdentifier(root="Channels"),
        ]
    ),
    imported_files=[
        ImportedNamespace(
            file_path="network_pduTunnel_deployment_spec.cdepl",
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
    Annotation(
        "@description: [de] Sample_component_group $AUTHORIZED_IPSEC_COM: (SampleComponentA, SampleComponent21, SampleComponent21Gateway, SampleComponentPrimary, SampleComponentMiddle, SampleComponentDisplay, SampleComponentB, SampleComponentC, SampleComponentD, SampleComponentExtended, SampleComponentAdditional, SampleComponentAuxiliary)"
    ),
    Annotation("@external_id: oid=_dbce336053994a28a833c699fa751688"),
]

# ========== Bus Deployment Transformer Test Data ==========
# Source: InSampleSystem_PDUTUNNEL_pduTunnel.cdepl
# Regenerate via: .github/prompts/testing/generate-tree.prompt.md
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
                                                    "@description: [de] Sample_component_group\n                  \n                  $AUTHORIZED_IPSEC_COM: (SampleComponentA, SampleComponent21, SampleComponent21Gateway, SampleComponentPrimary, SampleComponentMiddle, SampleComponentDisplay, SampleComponentB, SampleComponentC, SampleComponentD, SampleComponentExtended, SampleComponentAdditional, SampleComponentAuxiliary)\n\n    ",
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "f_annotation"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_com__ANNOTATION_STRING",
                                                    "@external_id: oid=_dbce336053994a28a833c699fa751688\n",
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
                                                Token("SIMPLE_NAME", "pduTunnel"),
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
                                        Token("SIMPLE_NAME", "InSampleSystem_PDUTUNNEL"),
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
                                                        Token("SIMPLE_NAME", "FieldbusBusBitOrder"),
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
                                                        Token("SIMPLE_NAME", "SampleFrame_PDUTUNNEL"),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "SampleFrame_PDUTUNNEL_nested"),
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
                                                                Token("SIMPLE_NAME", "SampleFrame_PDUTUNNEL1"),
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "SampleFrame_PDUTUNNEL_nested1"),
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
                                                                            "SampleFrame_Triggering_InSampleSystem_PduTunnel",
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
                                                        Token("SIMPLE_NAME", "Payload_PDUTUNNEL"),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token("SIMPLE_NAME", "Payload_PDUTUNNEL_nested"),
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
                                                                Token("SIMPLE_NAME", "param"),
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
                                                                Token("SIMPLE_NAME", "Payload_PDUTUNNEL1"),
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token("SIMPLE_NAME", "Payload_PDUTUNNEL_nested1"),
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
                                                                            "Payload_Triggering_InSampleSystem_PduTunnel",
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
                                                Token("SIMPLE_NAME", "pduTunnel"),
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
