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
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import (
    SignalDeployment,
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
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu

SIGNAL_DEPL_FILE = PduCdeplFile(
    file_path="signal_depl.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="signals"),
        ]
    ),
    imported_files=[],
    signal_deployments={
        "example.sample.signals.PayloadByte1_PDUTUNNEL": SignalDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="PayloadByte1_PDUTUNNEL")]),
            annotations=[],
        ),
        "example.sample.signals.SampleConfigurationSignal_PDUTUNNEL": SignalDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleConfigurationSignal_PDUTUNNEL")]),
            annotations=[],
        ),
        "example.sample.signals.SampleLimitSignal_PDUTUNNEL": SignalDeployment(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleLimitSignal_PDUTUNNEL")]),
            annotations=[],
        ),
    },
)

OUTER_SRC_PDU_DEPL_FILE = PduCdeplFile(
    file_path="pdu_depl.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="Pdus"),
        ]
    ),
    imported_files=[],
    pdu_deployments={
        "example.sample.Pdus.OUTER_PDUTUNNEL": PduDeployment(
            name=ValidIdentifier(root="OUTER_PDUTUNNEL"),
            annotations=[],
        )
    },
)

HOSTS = {
    "pdus": {
        "FieldbusE2EDataID": ParameterDeclaration(
            host="pdus",
            name=ValidIdentifier(root="FieldbusE2EDataID"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
        "FieldbusPduByteLength": ParameterDeclaration(
            host="pdus",
            name=ValidIdentifier(root="FieldbusPduByteLength"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
        "FieldbusPduE2EProfile": ParameterDeclaration(
            host="pdus",
            name=ValidIdentifier(root="FieldbusPduE2EProfile"),
            type_reference=DeploymentPropertyTypeReference(
                property_type=DeploymentPropertyType.ENUM,
                enumerators=[
                    ValidIdentifier(root="profile_1a"),
                    ValidIdentifier(root="profile_1c"),
                    ValidIdentifier(root="profile_1example"),
                    ValidIdentifier(root="profile5"),
                ],
            ),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
    },
    "pdus_secured": {
        "FieldbusPduType": ParameterDeclaration(
            host="pdus_secured",
            name=ValidIdentifier(root="FieldbusPduType"),
            type_reference=DeploymentPropertyTypeReference(
                property_type=DeploymentPropertyType.ENUM,
                enumerators=[
                    ValidIdentifier(root="application"),
                    ValidIdentifier(root="other"),
                ],
            ),
            liabilities=[
                ParameterLiability(
                    property_flag=PropertyFlag.DEFAULT, default_value=ValidIdentifier(root="application")
                )
            ],
        )
    },
    "multiplex_pdus": {
        "FieldbusMultiplexDynamicSegmentBitLength": ParameterDeclaration(
            host="multiplex_pdus",
            name=ValidIdentifier(root="FieldbusMultiplexDynamicSegmentBitLength"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        )
    },
    "signal_in_pdu": {
        "para1": ParameterDeclaration(
            host="signal_in_pdu",
            name=ValidIdentifier(root="para1"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.STRING),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
        "para2": ParameterDeclaration(
            host="signal_in_pdu",
            name=ValidIdentifier(root="para2"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.STRING),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
    },
    "pdu_timings_cyclic": {
        "FieldbusPduTimingCyclicOffsetMs": ParameterDeclaration(
            host="pdu_timings_cyclic",
            name=ValidIdentifier(root="FieldbusPduTimingCyclicOffsetMs"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
    },
    "pdu_timings_request": {
        "param2": ParameterDeclaration(
            host="pdu_triggerings",
            name=ValidIdentifier(root="param2"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
    },
    "pdu_timings_event": {
        "FieldbusPduTimingEventDebounceTimeMs": ParameterDeclaration(
            host="pdu_timings_cyclic",
            name=ValidIdentifier(root="FieldbusPduTimingEventDebounceTimeMs"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        )
    },
    "pdu_triggerings": {
        "param1": ParameterDeclaration(
            host="pdu_triggerings",
            name=ValidIdentifier(root="param1"),
            type_reference=DeploymentPropertyTypeReference(property_type=DeploymentPropertyType.INTEGER),
            liabilities=[ParameterLiability(property_flag=PropertyFlag.OPTIONAL)],
        ),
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

PDU_FILE = FSDLFile(
    file_path="pdus.fsdl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="Pdus"),
        ]
    ),
    imported_files=[],
    pdus={
        "example.sample.Pdus.Payload": FSigPdu(
            name=FullyQualifiedName(root=[ValidIdentifier(root="Payload")]),
            annotations=[],
        ),
        "example.sample.Pdus.SampleCounterMessage": FSigPdu(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleCounterMessage")]),
            annotations=[],
        ),
        "example.sample.Pdus.SampleStatusSignal1": FSigPdu(
            name=FullyQualifiedName(root=[ValidIdentifier(root="SampleStatusSignal1")]),
            annotations=[],
        ),
    },
)

PDU_DEPL_FILE = PduCdeplFile(
    file_path="pdus_pduTunnel.cdepl",
    namespace=FullyQualifiedName(
        root=[
            ValidIdentifier(root="example"),
            ValidIdentifier(root="sample"),
            ValidIdentifier(root="Pdus"),
        ]
    ),
    imported_files=[
        ImportedNamespace(file_path="network_pduTunnel_deployment_spec.cdepl", namespace=None),
        ImportedNamespace(file_path="signal_depl.cdepl", namespace=None),
        ImportedNamespace(file_path="pdu_depl.cdepl", namespace=None),
        ImportedNamespace(file_path="pdus.fsdl", namespace=None),
        ImportedNamespace(file_path="signals_a.fsdl", namespace=None),
    ],
)

PDU_DEPL_TREE = Tree(
    Token("RULE", "start"),
    [
        Tree(
            Token("RULE", "pdu_fd_model"),
            [
                Tree(
                    Token("RULE", "fd_fqn"),
                    [
                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "example")]),
                        Tree(
                            Token("RULE", "fd_valid_id"),
                            [Token("SIMPLE_NAME", "sample")],
                        ),
                        Tree(Token("RULE", "fd_valid_id"), [Token("SIMPLE_NAME", "Pdus")]),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        Tree(
                            Token("RULE", "f_imported_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fc_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "network",
                                                )
                                            ],
                                        )
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "f_import_uri"),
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
                        Tree(
                            Token("RULE", "f_imported_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fc_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "example",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "sample",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "Pdus",
                                                )
                                            ],
                                        ),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "f_import_uri"),
                            [Token("ESCAPED_STRING", '"pdus.fsdl"')],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        Tree(
                            Token("RULE", "f_imported_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fc_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "example",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "sample",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "Pdus",
                                                )
                                            ],
                                        ),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "f_import_uri"),
                            [Token("ESCAPED_STRING", '"pdu_depl.cdepl"')],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        Tree(
                            Token("RULE", "f_imported_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fc_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "example",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "sample",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "signals",
                                                )
                                            ],
                                        ),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "f_import_uri"),
                            [Token("ESCAPED_STRING", '"signal_depl.cdepl"')],
                        ),
                    ],
                ),
                Tree(
                    Token("RULE", "f_imports"),
                    [
                        Tree(
                            Token("RULE", "f_imported_fqn"),
                            [
                                Tree(
                                    Token("RULE", "fc_fqn"),
                                    [
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "example",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "sample",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fc_valid_id"),
                                            [
                                                Token(
                                                    "franca_fdepl__franca_fcdl__SIMPLE_NAME",
                                                    "signals",
                                                )
                                            ],
                                        ),
                                    ],
                                )
                            ],
                        ),
                        Tree(
                            Token("RULE", "f_import_uri"),
                            [Token("ESCAPED_STRING", '"signals_a.fsdl"')],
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
                                    Token("RULE", "fd_pdu"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "network")],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "pduTunnel")],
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
                                                            "franca_fsdl__SIMPLE_NAME",
                                                            "Payload",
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
                                                    "SamplePdu_PDUTUNNEL",
                                                )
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
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "FieldbusE2EDataID",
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
                                                                            "0x1D",
                                                                        )
                                                                    ],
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
                                                            [
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "FieldbusPduByteLength",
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
                                                                            "6",
                                                                        )
                                                                    ],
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
                                                            [
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "FieldbusPduE2EProfile",
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_value"),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_valid_id",
                                                                    ),
                                                                    [
                                                                        Token(
                                                                            "SIMPLE_NAME",
                                                                            "profile_1a",
                                                                        )
                                                                    ],
                                                                )
                                                            ],
                                                        ),
                                                    ],
                                                ),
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
                                                            [
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "PayloadByte1_PDUTUNNEL",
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
                                                            "SignalNestedDepl1",
                                                        )
                                                    ],
                                                ),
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
                                                                            "para1",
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
                                                                                    '"value1"',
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
                                    Token("RULE", "fd_pdu_secured"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "network")],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "pduTunnel")],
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
                                                            "franca_fsdl__SIMPLE_NAME",
                                                            "SampleCounterMessage",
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
                                                    "SampleCounterMessage_PDUTUNNEL",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token(
                                                            "SIMPLE_NAME",
                                                            "SamplePdu_PDUTUNNEL",
                                                        )
                                                    ],
                                                )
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
                                                                Token(
                                                                    "SIMPLE_NAME",
                                                                    "FieldbusPduType",
                                                                )
                                                            ],
                                                        ),
                                                        Tree(
                                                            Token("RULE", "fd_value"),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_valid_id",
                                                                    ),
                                                                    [
                                                                        Token(
                                                                            "SIMPLE_NAME",
                                                                            "other",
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
                                            Token("RULE", "fd_signal_nested"),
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
                                                                    "PayloadByte1_PDUTUNNEL",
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
                                                            "SignalNestedDepl2",
                                                        )
                                                    ],
                                                ),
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
                                                                            "para2",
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
                                                                                    '"value2"',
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
                                    Token("RULE", "fd_pdu_secured"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "network")],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "pduTunnel")],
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
                                                            "franca_fsdl__SIMPLE_NAME",
                                                            "SampleCounterMessage",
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
                                                    "SampleCounterMessage_PDUTUNNEL2",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token(
                                                            "SIMPLE_NAME",
                                                            "OUTER_PDUTUNNEL",
                                                        )
                                                    ],
                                                )
                                            ],
                                        ),
                                        None,
                                        Tree(
                                            Token("RULE", "fd_signal_nested"),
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
                                                                    "local_signal_depl",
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
                                                            "SignalNestedDepl2",
                                                        )
                                                    ],
                                                ),
                                                None,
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
                                    Token("RULE", "fd_pdu_multiplex"),
                                    [
                                        None,
                                        Tree(
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "network")],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "pduTunnel")],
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
                                                            "franca_fsdl__SIMPLE_NAME",
                                                            "SampleStatusSignal1",
                                                        )
                                                    ],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "SampleStatusSignal1_PDUTUNNEL")],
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
                                                                    "FieldbusMultiplexDynamicSegmentBitLength",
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
                                                                            "64",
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
                                            Token("RULE", "fd_fqn"),
                                            [
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [
                                                        Token(
                                                            "SIMPLE_NAME",
                                                            "SamplePdu_PDUTUNNEL",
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
                                                    [
                                                        Token(
                                                            "SIMPLE_NAME",
                                                            "OUTER_PDUTUNNEL",
                                                        )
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
                                                    [Token("SIMPLE_NAME", "network")],
                                                ),
                                                Tree(
                                                    Token("RULE", "fd_valid_id"),
                                                    [Token("SIMPLE_NAME", "pduTunnel")],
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
                                                            "franca_fsdl__SIMPLE_NAME",
                                                            "PayloadByte1",
                                                        )
                                                    ],
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [Token("SIMPLE_NAME", "local_signal_depl")],
                                        ),
                                        None,
                                        None,
                                        Tree(Token("RULE", "fd_activations"), []),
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
