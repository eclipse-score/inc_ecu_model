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

from score.ecu_model.communication.service_interface import Attribute, Broadcast, Method
from score.parsers.franca_parser.model.fcdl.ports import FCPort, Port
from score.parsers.franca_parser.model.franca_file import FrancaModelElement


class DebounceType(Enum):
    CYCLIC = "cyclic"
    ON_CHANGE = "onChange"


@dataclass
class ForwardFrame(FrancaModelElement):
    _from: Any = None  # todo add FCReceiveSignalPort instead Any
    pdu: Any | None = None  # todo add FCSendSignalPort instead Any
    _to: Any = None  # todo add FCMapPduPart(xtext Reference) instead Any


@dataclass
class MapFrame(FrancaModelElement):
    rx_signal_port: Port = None  # todo change to receiveSignalPort that inherits from Port
    _from: Any = None  # todo add Signal part instead Any
    _to: Any = None  # todo add Signal part instead Any


@dataclass
class MapInterface(FrancaModelElement):
    partially_: str = None
    _from: Attribute | Method | Broadcast = None
    _to: Any = None  # UnionTyping["Frame", "Signal", "PDU"] #todo imports from fsdl, define these three in fsdl
    debounce: DebounceType | None = None


@dataclass
class Gateway(FrancaModelElement):
    ports: list[FCPort] = field(default_factory=list)  # todo add send ,receive signal ports
    forwards: list[ForwardFrame] = field(default_factory=list)
    frame_mappings: list[MapFrame] = field(default_factory=list)
