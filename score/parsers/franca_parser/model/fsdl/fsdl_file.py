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

from dataclasses import dataclass, field

from score.parsers.franca_parser.model.franca_file import FrancaFileModel
from score.parsers.franca_parser.model.fsdl.bus import FSigBus
from score.parsers.franca_parser.model.fsdl.coding import FSigCoding
from score.parsers.franca_parser.model.fsdl.frame import FSigFrame
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu
from score.parsers.franca_parser.model.fsdl.sig_tag_declaration import FSigTagDeclaration
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal
from score.parsers.franca_parser.model.fsdl.unit import FSigUnit


@dataclass
# pylint: disable=R0902
class FSDLFile(FrancaFileModel):
    # dict to map fqn to element
    tags: dict[str, FSigTagDeclaration] = field(default_factory=dict)
    signals: dict[str, FSigSignal] = field(default_factory=dict)
    crc_signals: dict[str, FSigSignal] = field(default_factory=dict)
    alive_signals: dict[str, FSigSignal] = field(default_factory=dict)
    qualifier_signals: dict[str, FSigSignal] = field(default_factory=dict)
    pdus: dict[str, FSigPdu] = field(default_factory=dict)
    frames: dict[str, FSigFrame] = field(default_factory=dict)
    buses: dict[str, FSigBus] = field(default_factory=dict)
    codings: dict[str, FSigCoding] = field(default_factory=dict)
    units: dict[str, FSigUnit] = field(default_factory=dict)
