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
from typing import Any, Optional

from score.parsers.franca_parser.model.fsdl.sig_model_element import FSigModelElement
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal


@dataclass
# pylint: disable=R0902
class FSigPdu(FSigModelElement):
    pdu_id: int | None = None
    timesync: bool = False
    crcmethod: Optional["FSigCrcMethod"] = None
    crc_offset: int | None = None
    crcmethod2: Optional["FSigCrcMethod"] = None
    crc2_offset: int | None = None
    alive_offset: int | None = None
    secured: bool = False
    bigendian: bool = False
    crc: FSigSignal | None = None
    crc2: FSigSignal | None = None
    alive: FSigSignal | None = None
    signalrefs: list["FSigAbstractSignalRef"] = field(default_factory=list)
    static: Optional["FSigPduStatic"] = None
    dynamic: Optional["FSigPduDynamic"] = None


class FSigCrcMethod(Enum):
    NONE = "none"
    CRC8 = "crc8"
    CRC8H2F = "crc8h2f"
    CRC16 = "crc16"
    CRC32 = "crc32"
    DATAIDNIBBLE = "data-id-nibble"


@dataclass
class FSigAbstractSignalRef(FSigModelElement):
    offset: int = None
    signal: FSigSignal = None


@dataclass
class FSigContainsSignalRef(FSigAbstractSignalRef):
    pass


@dataclass
class FSigQualifierSignalRef(FSigAbstractSignalRef):
    pass


@dataclass
class FSigPduRef:
    offset: int
    pdu: FSigPdu
    # NOTE: The datatype of the container shall be Union[FSigFrame|FSigPduStatic]. Using 'any' to avoid circular import.
    container: Any = None


@dataclass
class FSigPduStatic(FSigModelElement):
    pdurefs: list[FSigPduRef] = field(default_factory=list)


@dataclass
class FSigPduDynamicRef:
    index: int
    pdu: FSigPdu
    container: "FSigPduDynamic" = None


@dataclass
class FSigPduDynamic(FSigModelElement):
    offset: int = None
    pdurefs: list[FSigPduDynamicRef] = field(default_factory=list)
