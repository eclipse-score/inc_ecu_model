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
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    AbstractPartialNetworkDeployment,
    PartialNetworkDeploymentSet,
)
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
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
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal

SIGNAL_DEPL_FILE = PduCdeplFile(
    file_path="signal_depl.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="signals"),
        ]
    ),
    imported_files=[
        ImportedNamespace(file_path="network_pduTunnel_deployment_spec.cdepl", namespace=None),
        ImportedNamespace(file_path="signals_a.fsdl", namespace=None),
        ImportedNamespace(file_path="partialNetworks.cdepl", namespace=None),
    ],
)

HOSTS = {
    "signals": {
        "signal_para": ParameterDeclaration(
            host="signals",
            name=ValidIdentifier(root="signal_para"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.STRING),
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
            name=FullyQualifiedName(root=[ValidIdentifier(root="pduTunnel")]), annotations=[], hosts=HOSTS
        )
    ],
)

FS_SIGNAL = FSigSignal(
    name=FullyQualifiedName(root=[ValidIdentifier(root="PayloadByte1")]),
    annotations=[],
)

SIGNAL_FILE = FSDLFile(
    file_path="signals_a.fsdl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="signals"),
        ]
    ),
    imported_files=[],
    signals={"example.sample.signals.PayloadByte1": FS_SIGNAL},
)

PARTIAL_NETWORK_FILE = ComponentDeploymentModel(
    file_path="partialNetworks.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="signals"),
        ]
    ),
    imported_files=[],
    partial_network_sets=[
        PartialNetworkDeploymentSet(
            name=FullyQualifiedName(root=[ValidIdentifier(root="partialNetworks")]),
            annotations=[],
            members=[
                AbstractPartialNetworkDeployment(name=FullyQualifiedName(root=[ValidIdentifier(root="member1")])),
            ],
        )
    ],
)

SIGNAL_DEPL = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "pdu_fd_model"),
            [
                Tree(
                    Token("RULE", "fd_fqn"),
                    [
                        Tree(
                            Token("RULE", "fd_valid_id"),
                            [Token("SIMPLE_NAME", "example")],
                        ),
                        Tree(
                            Token("RULE", "fd_valid_id"),
                            [Token("SIMPLE_NAME", "sample")],
                        ),
                        Tree(
                            Token("RULE", "fd_valid_id"),
                            [Token("SIMPLE_NAME", "signals")],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        Tree(
                            "f_imported_fqn",
                            [
                                Tree(
                                    "fc_fqn",
                                    [
                                        Tree(
                                            "fc_valid_id",
                                            [
                                                Token(
                                                    "SIMPLE_NAME",
                                                    "network",
                                                )
                                            ],
                                        )
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            "f_import_uri",
                            [
                                Token(
                                    "ESCAPED_STRING",
                                    '"tests/deployment_specifications/network_pduTunnel_deployment_spec.cdepl"',
                                )
                            ],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        None,
                        Tree(
                            "f_import_uri",
                            [
                                Token(
                                    "ESCAPED_STRING",
                                    '"partialNetworks.cdepl"',
                                )
                            ],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        None,
                        Tree(
                            "f_import_uri",
                            [
                                Token(
                                    "ESCAPED_STRING",
                                    '"signals_a.fsdl"',
                                )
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
                                    Token("RULE", "fd_signal"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token(
                                                            "SIMPLE_NAME",
                                                            "network",
                                                        )
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token(
                                                            "SIMPLE_NAME",
                                                            "pduTunnel",
                                                        )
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
                                                        Token(
                                                            "SIMPLE_NAME",
                                                            "PayloadByte1",
                                                        )
                                                    ],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token(
                                                    "SIMPLE_NAME",
                                                    "PayloadByte1_PDUTUNNEL",
                                                )
                                            ],
                                        ),
                                        None,
                                        Tree(
                                            Token("RULE", "fd_parameter_set"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_parameter"),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_valid_id",
                                                            ),
                                                            [
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "signal_para",
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_value"),
                                                            [
                                                                Tree(
                                                                    "string",
                                                                    [
                                                                        Token(
                                                                            "ESCAPED_STRING",
                                                                            '"signal_value"',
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
                                            Token("RULE", "fd_activations"),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_active_partial_network_set",
                                                    ),
                                                    [
                                                        None,
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_valid_id",
                                                                    ),
                                                                    [
                                                                        Token(
                                                                            "SIMPLE_NAME",
                                                                            "partialNetworks",
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_partial_network_ref",
                                                            ),
                                                            [
                                                                None,
                                                                None,
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_fqn",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fd_valid_id",
                                                                            ),
                                                                            [
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "SAMPLE_READY_ON",
                                                                                )
                                                                            ],
                                                                        )
                                                                    ],
                                                                ),
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_partial_network_ref",
                                                            ),
                                                            [
                                                                None,
                                                                None,
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_fqn",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fd_valid_id",
                                                                            ),
                                                                            [
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "BASIC_SAMPLE_ON",
                                                                                )
                                                                            ],
                                                                        )
                                                                    ],
                                                                ),
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_partial_network_ref",
                                                            ),
                                                            [
                                                                None,
                                                                None,
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_fqn",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fd_valid_id",
                                                                            ),
                                                                            [
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "BASIC_ANALYSIS_ON",
                                                                                )
                                                                            ],
                                                                        )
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
                    ],
                ),
            ],
        )
    ],
)
