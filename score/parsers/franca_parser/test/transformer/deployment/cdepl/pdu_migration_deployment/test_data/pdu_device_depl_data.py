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

from lark import Token, Tree

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.device_deployment import *
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.fcdl.device import ECU as NODE
from score.parsers.franca_parser.model.fcdl.device import ComAdapter
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.franca_file import *
from score.parsers.franca_parser.model.franca_file import ImportedNamespace

# from score.parsers.franca_parser.transformer.resolver.util_helpers import get_relative_file_path
from score.parsers.franca_parser.test.transformer.deployment.cdepl.pdu_specific_service_deployment.test_data.pdu_specific_svc_depl_test_data import (
    DVC_COMP,
    ROOT_COMP,
)

NS = FullyQualifiedName(
    root=[
        ValidIdentifier(root="example"),
    ]
)

FCDL_FILE = FCDLFile(
    file_path="devices.fcdl",
    namespace=NS,
    devices=[
        NODE(
            name=FullyQualifiedName(root=[ValidIdentifier(root="sampleDevice")]),
            adapters=[ComAdapter(name=ValidIdentifier(root="adapter0"))],
        )
    ],
    components=[DVC_COMP, ROOT_COMP],
)

IMPORTED_DEPL_FILE = ComponentDeploymentModel(
    file_path="deployment.cdepl",
    namespace=NS,
    cluster_deployments=[ClusterDeployment(name=ValidIdentifier(root="some_Cluster"))],
    channel_deployments=[ChannelDeployment(name=ValidIdentifier(root="some_Channel"))],
    aep_group_deployments=[AEpGroupDeployment(name=ValidIdentifier(root="SampleEndpointGroup"))],
)

SPEC_FILE = FDEPLFileModel(
    file_path="spec.cdepl",
    namespace=NS,
    specifications=[
        DeploymentSpecification(
            name=FullyQualifiedName(root=[ValidIdentifier(root="spec")]),
            annotations=[],
        )
    ],
)

DEPL_FILE = PduCdeplFile(
    file_path="pdu_device.cdepl",
    namespace=NS,
    imported_files=[
        ImportedNamespace(file_path="spec.cdepl", namespace=None),
        ImportedNamespace(file_path="deployment.cdepl", namespace=None),
        ImportedNamespace(file_path="devices.fcdl", namespace=None),
    ],
)

DEPL_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "pdu_fd_model"),
            [
                Tree(
                    Token("RULE", "fd_fqn"),
                    [Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "example")])],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        None,
                        Tree(
                            Token("RULE", "f_import_uri"),
                            [Token("ESCAPED_STRING", '"spec.cdepl"')],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        None,
                        Tree(
                            Token("RULE", "f_import_uri"),
                            [Token("ESCAPED_STRING", '"deployment.cdepl"')],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        None,
                        Tree(
                            Token("RULE", "f_import_uri"),
                            [Token("ESCAPED_STRING", '"devices.fcdl"')],
                        ),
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
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "spec")],
                                        )
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_device"),
                                            [
                                                Tree(
                                                    Token("RULE", "fc_fqn"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fc_valid_id"),
                                                            [
                                                                Token(
                                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                                    "sampleDevice",
                                                                )
                                                            ],
                                                        )
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "SampleNode_Device")],
                                                ),
                                                None,
                                                None,
                                                None,
                                                Tree(
                                                    Token("RULE", "fd_com_adapter"),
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
                                                                            "adapter0",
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
                                                                    [Token("SIMPLE_NAME", "spec")],
                                                                )
                                                            ],
                                                        ),
                                                        None,
                                                        None,
                                                        None,
                                                        Tree(Token("RULE", "fd_com_elements"), []),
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
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "spec")],
                                        )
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
                                                            [
                                                                Token(
                                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                                    "System",
                                                                )
                                                            ],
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
                                                    [Token("SIMPLE_NAME", "SampleServerAppDeployment")],
                                                ),
                                            ],
                                        ),
                                    ],
                                ),
                            ],
                        )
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
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "spec")],
                                        )
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_channel"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "some_Channel")],
                                                ),
                                                None,
                                                Tree("fd_adapter_or_endpoint", []),
                                                None,
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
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
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "spec")],
                                        )
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_cluster"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "some_Cluster")],
                                                ),
                                                None,
                                                Tree(Token("RULE", "fd_channel_list"), []),
                                                Tree(Token("RULE", "fd_mac_multicast_groups"), []),
                                            ],
                                        )
                                    ],
                                ),
                            ],
                        )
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
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "spec")],
                                        )
                                    ],
                                ),
                                Tree(
                                    Token("RULE", "fd_overwritable_root_element"),
                                    [
                                        Tree(
                                            Token("RULE", "fd_aep_group"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "SampleEndpointGroup")],
                                                ),
                                                None,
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
    ],
)

SPEC_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "pdu_fd_model"),
            [
                None,
                Tree(
                    Token("RULE", "fd_specification"),
                    [
                        Tree(
                            Token("RULE", "fd_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fd_valid_id"),
                                    [Token("SIMPLE_NAME", "test_deployment")],
                                )
                            ],
                        )
                    ],
                ),
                Tree(
                    Token("RULE", "fd_specification"),
                    [
                        Tree(
                            Token("RULE", "fd_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fd_valid_id"),
                                    [Token("SIMPLE_NAME", "test_application")],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "fd_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fd_valid_id"),
                                    [Token("SIMPLE_NAME", "test_deployment")],
                                )
                            ],
                        ),
                    ],
                ),
            ],
        )
    ],
)
