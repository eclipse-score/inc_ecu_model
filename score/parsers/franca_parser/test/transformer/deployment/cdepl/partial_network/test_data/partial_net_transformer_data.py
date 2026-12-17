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
from score.parsers.franca_parser.model.fdepl.definition import *
from score.parsers.franca_parser.model.fdepl.specification import *
from score.parsers.franca_parser.model.franca_file import *

CDEPL_FILE = ComponentDeploymentModel(
    file_path="partialNetworks.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="SampleNetwork"),
            ValidIdentifier(root="PartialNetworks"),
        ]
    ),
    imported_files=[],
)
PARTIAL_NET_CDEPL = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "fd_model"),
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
                            [Token("SIMPLE_NAME", "SampleNetwork")],
                        ),
                        Tree(
                            Token("RULE", "fd_valid_id"),
                            [Token("SIMPLE_NAME", "PartialNetworks")],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "fd_definition"),
                    [
                        Tree(
                            Token("RULE", "fd_overwritable_root_element"),
                            [
                                Tree(
                                    Token("RULE", "fd_partial_network_set"),
                                    [
                                        None,
                                        None,
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "partialNetworks")],
                                        ),
                                        Tree(
                                            Token(
                                                "RULE",
                                                "fd_abstract_partial_network",
                                            ),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_partial_network_basic",
                                                    ),
                                                    [
                                                        None,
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
                                                        ),
                                                        Token("E_INTEGER", "2"),
                                                    ],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token(
                                                "RULE",
                                                "fd_abstract_partial_network",
                                            ),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_partial_network_basic",
                                                    ),
                                                    [
                                                        None,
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
                                                        ),
                                                        None,
                                                    ],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token(
                                                "RULE",
                                                "fd_abstract_partial_network",
                                            ),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_partial_network_functional",
                                                    ),
                                                    [
                                                        None,
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_valid_id",
                                                            ),
                                                            [
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "FUNCTIONAL_SAMPLE_ON",
                                                                )
                                                            ],
                                                        ),
                                                        None,
                                                    ],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token(
                                                "RULE",
                                                "fd_abstract_partial_network",
                                            ),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_partial_network_functional",
                                                    ),
                                                    [
                                                        None,
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_valid_id",
                                                            ),
                                                            [
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "FUNCTIONAL_EXTENDED_ON",
                                                                )
                                                            ],
                                                        ),
                                                        Token("E_INTEGER", "8"),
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
