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

from score.ecu_model.data_types.identifier import Identifier as ValidIdentifier
from score.ecu_model.data_types.identifier import QualifiedName as FullyQualifiedName
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    AbstractPartialNetworkDeployment,
    PartialNetworkDeploymentSet,
)
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import PduDeployment, PduTriggeringDeployment
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import SignalDeployment
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.specification import (
    DeploymentPropertyType,
    DeploymentPropertyTypeReference,
    DeploymentSpecification,
    ParameterDeclaration,
    ParameterLiability,
    PropertyFlag,
)
from score.parsers.franca_parser.model.franca_file import ImportedNamespace
from score.parsers.franca_parser.model.fsdl.frame import FSigFrame
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu, FSigPduRef

CURRENT_DIR = Path(__file__).resolve().parent

FRAME_DEPL_FILE_PATH = os.path.normpath(CURRENT_DIR / "frame_depl.cdepl")
PDU_DEPL_FILE_PATH = os.path.normpath(CURRENT_DIR / "pdu_depl.cdepl")
FRAME_FILE_PATH = os.path.normpath(CURRENT_DIR / "frame.fsdl")
SPEC_FILE_PATH = os.path.normpath(CURRENT_DIR / "network_pduTunnel_deployment_spec.cdepl")
PARTIAL_NETWORK_FILE_PATH = os.path.normpath(CURRENT_DIR / "partialNetworks.cdepl")

FRAME_DEPL_FILE = PduCdeplFile(
    file_path=FRAME_DEPL_FILE_PATH,
    namespace=None,
    imported_files=[
        ImportedNamespace(
            file_path=SPEC_FILE_PATH,
            namespace=FullyQualifiedName(root=[ValidIdentifier(root="example"), ValidIdentifier(root="network")]),
        ),
        ImportedNamespace(
            file_path=PDU_DEPL_FILE_PATH,
            namespace=FullyQualifiedName(root=[ValidIdentifier(root="example"), ValidIdentifier(root="pdu_depl")]),
        ),
        ImportedNamespace(
            file_path=FRAME_FILE_PATH,
            namespace=FullyQualifiedName(root=[ValidIdentifier(root="example"), ValidIdentifier(root="frame")]),
        ),
        ImportedNamespace(
            file_path=PARTIAL_NETWORK_FILE_PATH,
            namespace=None,
        ),
    ],
)

DEPL_SPEC = DeploymentSpecification(name=FullyQualifiedName(root=[ValidIdentifier(root="pduTunnel")]))
DEPL_SPEC.hosts = {
    "frames": {
        "frame_param": ParameterDeclaration(
            host="frames",
            name=ValidIdentifier(root="frame_param"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
        "frame_param1": ParameterDeclaration(
            host="frames",
            name=ValidIdentifier(root="frame_param1"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.STRING),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
    },
    "pdu_in_frame": {
        "pdu_param": ParameterDeclaration(
            host="pdu_in_frame",
            name=ValidIdentifier(root="pdu_param"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.STRING),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        )
    },
    "pdu_timings_cyclic": {
        "cyclic_param": ParameterDeclaration(
            host="pdu_timings_cyclic",
            name=ValidIdentifier(root="cyclic_param"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.STRING),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        )
    },
    "pdu_triggerings": {
        "pdu_triggering_nested_param": ParameterDeclaration(
            host="pdu_triggerings",
            name=ValidIdentifier(root="pdu_triggering_nested_param"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
    },
}

SPEC_FILE = FDEPLFileModel(
    file_path=SPEC_FILE_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="network")]),
    specifications=[DEPL_SPEC],
)

PDU_0 = FSigPdu(name=ValidIdentifier(root="pdu0"))
PDU_1 = FSigPdu(name=ValidIdentifier(root="pdu1"))
PDUREF_0 = FSigPduRef(offset=0, pdu=PDU_0)
PDUREF_1 = FSigPduRef(offset=0, pdu=PDU_1)
FRAME_0 = FSigFrame(name=ValidIdentifier(root="frame0"), pdurefs=[PDUREF_0, PDUREF_1])

FRAME_FILE = FSDLFile(
    file_path="frame.fsdl",
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="example"), ValidIdentifier(root="frame")]),
    pdus={"example.frame.pdu0": PDU_0, "example.frame.pdu1": PDU_1},
    frames={"example.frame.frame0": FRAME_0},
)

SIGNAL_DEPL = SignalDeployment(name=ValidIdentifier(root="signal0_PDUTUNNEL"))
PDU_DEPL = PduDeployment(name=ValidIdentifier(root="pdu0_PDUTUNNEL"))
PDU_DEPL.specification = DEPL_SPEC
PDU_DEPL.target = PDU_0
PDU_TRIGGERING_DEPL = PduTriggeringDeployment(name=ValidIdentifier(root="pdu0_PDUTUNNEL_Triggering"))

PDU_DEPL_FILE = PduCdeplFile(
    file_path=PDU_DEPL_FILE_PATH,
    namespace=FullyQualifiedName(root=[ValidIdentifier(root="example"), ValidIdentifier(root="pdu_depl")]),
    imported_files=[
        ImportedNamespace(
            file_path=FRAME_FILE_PATH,
            namespace=FullyQualifiedName(root=[ValidIdentifier(root="example"), ValidIdentifier(root="frame")]),
        )
    ],
    signal_deployments={"example.pdu_depl.signal0_PDUTUNNEL": SIGNAL_DEPL},
    pdu_deployments={"example.pdu_depl.pdu0_PDUTUNNEL": PDU_DEPL},
    pdu_triggering_deployments={"example.pdu_depl.pdu0_PDUTUNNEL_Triggering": PDU_TRIGGERING_DEPL},
)

PARTIAL_NETWORK_FILE = ComponentDeploymentModel(
    file_path=PARTIAL_NETWORK_FILE_PATH,
    namespace=None,
    imported_files=[],
    partial_network_sets=[
        PartialNetworkDeploymentSet(
            name=FullyQualifiedName(root=[ValidIdentifier(root="partialNetworks")]),
            annotations=[],
            members=[
                AbstractPartialNetworkDeployment(
                    name=FullyQualifiedName(root=[ValidIdentifier(root="SAMPLE_READY_ON")])
                ),
            ],
        )
    ],
)

FRAME_DEPL_FILE_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "pdu_fd_model"),
            [
                None,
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
                                                Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "network")]),
                                                Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "pduTunnel")]),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fs_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fs_valid_id"),
                                                    [Token("franca_fsdl__SIMPLE_NAME", "frame0")],
                                                )
                                            ],
                                        ),
                                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "frame0_PDUTUNNEL")]),
                                        Tree(
                                            Token("RULE", "fd_parameter_set"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_parameter"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [Token("SIMPLE_NAME", "frame_param")],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_value"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "integer"),
                                                                    [Token("E_BIGINTEGER", "0")],
                                                                )
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_parameter"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [Token("SIMPLE_NAME", "frame_param1")],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_value"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "string"),
                                                                    [Token("ESCAPED_STRING", '"frame_param_value1"')],
                                                                )
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_activations"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_active_partial_network_set"),
                                                    [
                                                        None,
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "partialNetworks")],
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_partial_network_ref"),
                                                            [
                                                                None,
                                                                None,
                                                                Tree(
                                                                    Token("RULE", "fd_fqn"),
                                                                    [
                                                                        Tree(
                                                                            Token("RULE", "fd_valid_id"),
                                                                            [Token("SIMPLE_NAME", "SAMPLE_READY_ON")],
                                                                        )
                                                                    ],
                                                                ),
                                                            ],
                                                        ),
                                                    ],
                                                )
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
                                                            [Token("SIMPLE_NAME", "pdu0_PDUTUNNEL")],
                                                        )
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "pdu0_PDUTUNNEL_nested")],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_parameter_set"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_parameter"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "pdu_param")],
                                                                ),
                                                                Tree(
                                                                    Token("RULE", "fd_value"),
                                                                    [
                                                                        Tree(
                                                                            Token("RULE", "string"),
                                                                            [
                                                                                Token(
                                                                                    "ESCAPED_STRING",
                                                                                    '"pdu_param_value"',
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
                                                    Token("RULE", "fd_pdu_triggering_nested"),
                                                    [
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [Token("SIMPLE_NAME", "pdu0_PDUTUNNEL_Triggering_nested")],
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
                                                                                Token(
                                                                                    "SIMPLE_NAME",
                                                                                    "pdu_triggering_nested_param",
                                                                                )
                                                                            ],
                                                                        ),
                                                                        Tree(
                                                                            Token("RULE", "fd_value"),
                                                                            [
                                                                                Tree(
                                                                                    Token(
                                                                                        "RULE",
                                                                                        "integer",
                                                                                    ),
                                                                                    [
                                                                                        Token(
                                                                                            "E_BIGINTEGER",
                                                                                            "8",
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
                                                            Token("RULE", "fd_pdu_timing_ref"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_pdu_timing_nested"),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE", "fd_pdu_timing_cyclic_nested"
                                                                            ),
                                                                            [
                                                                                None,
                                                                                Tree(
                                                                                    Token("RULE", "fd_valid_id"),
                                                                                    [
                                                                                        Token(
                                                                                            "SIMPLE_NAME",
                                                                                            "Cyclic_nested",
                                                                                        )
                                                                                    ],
                                                                                ),
                                                                                Tree(
                                                                                    Token("RULE", "fd_parameter_set"),
                                                                                    [
                                                                                        Tree(
                                                                                            Token(
                                                                                                "RULE", "fd_parameter"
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
                                                                                                            "cyclic_param",
                                                                                                        )
                                                                                                    ],
                                                                                                ),
                                                                                                Tree(
                                                                                                    Token(
                                                                                                        "RULE",
                                                                                                        "fd_value",
                                                                                                    ),
                                                                                                    [
                                                                                                        Tree(
                                                                                                            Token(
                                                                                                                "RULE",
                                                                                                                "string",
                                                                                                            ),
                                                                                                            [
                                                                                                                Token(
                                                                                                                    "ESCAPED_STRING",
                                                                                                                    '"cyclic_param_value"',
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
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        ),
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "triggering_ref"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "pdu0_PDUTUNNEL_Triggering")],
                                                                )
                                                            ],
                                                        )
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "triggering_ref"),
                                                    [
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "pdu1_PDUTUNNEL_Triggering")],
                                                                )
                                                            ],
                                                        )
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
                                                                    [Token("SIMPLE_NAME", "pdu1_PDUTUNNEL")],
                                                                )
                                                            ],
                                                        ),
                                                        None,
                                                    ],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_signal_nested"),
                                                    [
                                                        None,
                                                        Tree(
                                                            Token("RULE", "fd_fqn"),
                                                            [
                                                                Tree(
                                                                    Token("RULE", "fd_valid_id"),
                                                                    [Token("SIMPLE_NAME", "signal0_PDUTUNNEL")],
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_valid_id"),
                                                            [Token("SIMPLE_NAME", "signal0_PDUTUNNEL_nested")],
                                                        ),
                                                    ],
                                                ),
                                            ],
                                        ),
                                    ],
                                )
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
                                Tree(
                                    Token("RULE", "fd_pdu"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "network")]),
                                                Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "pduTunnel")]),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fs_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fs_valid_id"),
                                                    [Token("franca_fsdl__SIMPLE_NAME", "pdu1")],
                                                )
                                            ],
                                        ),
                                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "pdu1_PDUTUNNEL")]),
                                        None,
                                    ],
                                )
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
                                Tree(
                                    Token("RULE", "fd_pdu_triggering"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "network")]),
                                                Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "pduTunnel")]),
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "pdu1_PDUTUNNEL")],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "pdu1_PDUTUNNEL_Triggering")],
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
