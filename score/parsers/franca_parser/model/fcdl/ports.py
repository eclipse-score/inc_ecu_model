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
from enum import Enum
from typing import Any

from score.ecu_model.common.version import Version
from score.ecu_model.communication.service_interface import (
    Attribute,
    Broadcast,
    InterfaceDefinition,
    Method,
)
from score.ecu_model.data_types.identifier import Identifier
from score.parsers.franca_parser.model.franca_file import Annotation, ConditionSet, SpecFlags
from score.parsers.franca_parser.model.fsdl.frame import FSigFrame
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal


class FCPortCardinality(Enum):
    OPTIONAL = "Optional"


class FCPortType(Enum):
    REQUIRES = "requires"
    PROVIDES = "provides"


@dataclass
class Port:
    name: Identifier
    annotations: list[Annotation] = field(default_factory=list)
    condition: ConditionSet | None = None
    fully_: bool = False
    internal_: bool = False
    version: Version | None = None
    container: Any = None


@dataclass
class FCPort(Port):
    type: FCPortType = None  # provided, required
    interface: InterfaceDefinition = None
    cardinality: FCPortCardinality = None
    sub_selections_include: list[Attribute | Method | Broadcast] = field(default_factory=list)
    sub_selections_exclude: list[Attribute | Method | Broadcast] = field(default_factory=list)
    sub_selections_unsupported: list[Attribute | Method | Broadcast] = field(default_factory=list)
    spec_flags: SpecFlags = SpecFlags(0)


class FCSignalPortType(Enum):
    RECEIVES = "receives"
    SENDS = "sends"


@dataclass
class FCSignalPort(Port):
    type: FCSignalPortType = None
    is_frame: bool = False
    frame: FSigFrame = None
    sub_selections: list["FCSignalSubselect"] = field(default_factory=list)


@dataclass
class FCSignalSubselect:
    pdu: FSigPdu
    fully: bool = False
    signals: list[FSigSignal] = field(default_factory=list)
