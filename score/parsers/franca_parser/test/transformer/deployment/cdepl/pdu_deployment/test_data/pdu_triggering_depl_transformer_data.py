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
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import (
    SignalDeployment,
)
from score.parsers.franca_parser.model.franca_file import *
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal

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
    signals={
        "example.sample.signals.PayloadByte1": FSigSignal(
            name=FullyQualifiedName(root=[ValidIdentifier(root="PayloadByte1")]),
            annotations=[],
        ),
        "example.sample.signals.PayloadByte2": FSigSignal(
            name=FullyQualifiedName(root=[ValidIdentifier(root="PayloadByte2")]),
            annotations=[],
        ),
        "example.sample.signals.PayloadByte3": FSigSignal(
            name=FullyQualifiedName(root=[ValidIdentifier(root="PayloadByte3")]),
            annotations=[],
        ),
    },
)

SIGNAL_DEPL_OUTER_FILE = PduCdeplFile(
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

PDU_TIMING_DEPL_FILE = PduCdeplFile(
    file_path="pdus_triggerings_pduTunnel.cdepl",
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
        ImportedNamespace(file_path="partialNetworks.cdepl", namespace=None),
        ImportedNamespace(file_path="signals_a.fsdl", namespace=None),
    ],
)

PDU_TIMING_DEPL_TREE = Tree(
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
                            [Token("SIMPLE_NAME", "Pdus")],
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
                                    '"tests/deployment_specifications/network_fieldbus_deployment_spec.cdepl"',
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
                            [Token("ESCAPED_STRING", '"pdus_pduTunnel.cdepl"')],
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
                            [
                                Token(
                                    "ESCAPED_STRING",
                                    '"signals_pduTunnel.cdepl"',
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
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token(
                                                    "SIMPLE_NAME",
                                                    "SamplePdu_Triggering_InSampleSystem_PduTunnel",
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token(
                                                "RULE",
                                                "fd_parameter_set",
                                            ),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_parameter",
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
                                                                    "param1",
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
                                                                        "integer",
                                                                    ),
                                                                    [
                                                                        Token(
                                                                            "E_BIGINTEGER",
                                                                            "1",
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
                                                    Token(
                                                        "RULE",
                                                        "fd_pdu_timing_nested",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_pdu_timing_cyclic_nested",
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
                                                                            "Cyclic1000100100CyclicStarting40100100",
                                                                        )
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_parameter_set",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fd_parameter",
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
                                                                                            "FieldbusPduTimingCyclicOffsetMs",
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
                                                                                                "integer",
                                                                                            ),
                                                                                            [
                                                                                                Token(
                                                                                                    "E_BIGINTEGER",
                                                                                                    "40",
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
                                        Tree(
                                            Token("RULE", "fd_pdu_timing_ref"),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_pdu_timing_nested",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_pdu_timing_event_nested",
                                                            ),
                                                            [
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "f_annotation_block",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            "franca_fdepl__franca_com__f_annotation",
                                                                            [
                                                                                Tree(
                                                                                    "franca_fdepl__franca_com__f_builtin_annotation_type",
                                                                                    [],
                                                                                ),
                                                                                Token(
                                                                                    "franca_fdepl__franca_com__ANNOTATION_VALUE",
                                                                                    ": $(ET;3;160)When this event triggers the message, send it 3 times with a repeat cycle of t=160 ms (details in the specification: extended event-triggering conditions).\n\n                      ==========\n\n                      $(ET;3;160) If the message is triggered by this event, for safety reasons it shall be sent 3 times with a repeat cycle of t = 160\xa0ms (details in specification: extension of the event-controlled triggering conditions).\n    ",
                                                                                ),
                                                                            ],
                                                                        )
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_valid_id",
                                                                    ),
                                                                    [
                                                                        Token(
                                                                            "SIMPLE_NAME",
                                                                            "Event_160",
                                                                        )
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_parameter_set",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fd_parameter",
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
                                                                                            "FieldbusPduTimingEventDebounceTimeMs",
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
                                                                                                "integer",
                                                                                            ),
                                                                                            [
                                                                                                Token(
                                                                                                    "E_BIGINTEGER",
                                                                                                    "100",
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
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_signalrefs",
                                                                    ),
                                                                    [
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
                                                                                            "SampleConfigurationSignal_PDUTUNNEL",
                                                                                        )
                                                                                    ],
                                                                                )
                                                                            ],
                                                                        ),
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
                                                                                            "SampleLimitSignal_PDUTUNNEL",
                                                                                        )
                                                                                    ],
                                                                                )
                                                                            ],
                                                                        ),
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
                                                                                            "PayloadByte1_PDUTUNNEL",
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
                                                                        "fd_triggers",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fs_fqn",
                                                                            ),
                                                                            [
                                                                                Tree(
                                                                                    Token(
                                                                                        "RULE",
                                                                                        "fs_valid_id",
                                                                                    ),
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
                                                                            Token(
                                                                                "RULE",
                                                                                "fs_fqn",
                                                                            ),
                                                                            [
                                                                                Tree(
                                                                                    Token(
                                                                                        "RULE",
                                                                                        "fs_valid_id",
                                                                                    ),
                                                                                    [
                                                                                        Token(
                                                                                            "franca_fsdl__SIMPLE_NAME",
                                                                                            "PayloadByte2",
                                                                                        )
                                                                                    ],
                                                                                )
                                                                            ],
                                                                        ),
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fs_fqn",
                                                                            ),
                                                                            [
                                                                                Tree(
                                                                                    Token(
                                                                                        "RULE",
                                                                                        "fs_valid_id",
                                                                                    ),
                                                                                    [
                                                                                        Token(
                                                                                            "franca_fsdl__SIMPLE_NAME",
                                                                                            "PayloadByte3",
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
                                                )
                                            ],
                                        ),
                                        Tree(
                                            Token("RULE", "fd_pdu_timing_ref"),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_pdu_timing_nested",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_pdu_timing_request_nested",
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
                                                                            "Request",
                                                                        )
                                                                    ],
                                                                ),
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_parameter_set",
                                                                    ),
                                                                    [
                                                                        Tree(
                                                                            Token(
                                                                                "RULE",
                                                                                "fd_parameter",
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
                                                                                            "param2",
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
                                                                                                "integer",
                                                                                            ),
                                                                                            [
                                                                                                Token(
                                                                                                    "E_BIGINTEGER",
                                                                                                    "2",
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
                                        Tree(
                                            Token("RULE", "fd_valid_id"),
                                            [
                                                Token(
                                                    "SIMPLE_NAME",
                                                    "OUTER_Triggering_PDUTUNNEL",
                                                )
                                            ],
                                        ),
                                        None,
                                        Tree(
                                            Token("RULE", "fd_pdu_timing_ref"),
                                            [
                                                Tree(
                                                    Token(
                                                        "RULE",
                                                        "fd_pdu_timing_nested",
                                                    ),
                                                    [
                                                        Tree(
                                                            Token(
                                                                "RULE",
                                                                "fd_pdu_timing_cyclic_nested",
                                                            ),
                                                            [
                                                                None,
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "conditional",
                                                                    ),
                                                                    [],
                                                                ),
                                                                Tree(
                                                                    Token(
                                                                        "RULE",
                                                                        "fd_valid_id",
                                                                    ),
                                                                    [
                                                                        Token(
                                                                            "SIMPLE_NAME",
                                                                            "CyclicConditional1011",
                                                                        )
                                                                    ],
                                                                ),
                                                                None,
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
                                                            "franca_fsdl__SIMPLE_NAME",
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
                                        None,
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
