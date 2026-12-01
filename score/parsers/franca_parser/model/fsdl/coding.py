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
from decimal import Decimal
from enum import Enum
from typing import Optional

from score.parsers.franca_parser.model.fsdl.sig_model_element import FSigModelElement
from score.parsers.franca_parser.model.fsdl.unit import FSigUnit


@dataclass
# pylint: disable=R0902
class FSigCoding(FSigModelElement):
    signed: Optional["FSigSignum"] = None
    basictype: "FSigBasicTypeId" = None
    bitsize: int | None = None
    initial: int | None = None
    invalid: int | None = None
    min: int | None = None
    max: int | None = None
    termination: Optional["FSigTermination"] = None
    encoding: Optional["FSigStringEncoding"] = None
    unit: FSigUnit | None = None
    numeric: Optional["FSigCodingNumeric"] = None
    bitfield: Optional["FSigCodingBitfield"] = None
    enumeration: Optional["FSigCodingEnumeration"] = None


class FSigSignum(Enum):
    UNSIGNED = "unsigned"
    SIGNED = "signed"


class FSigBasicTypeId(Enum):
    INTEGER = "Integer"
    FLOAT = "Float"
    STRING = "String"
    BYTE = "Byte"


class FSigTermination(Enum):
    ZERO = "zero"
    NONE = "none"
    HEXFF = "ff"
    LENGTH = "length"
    ENDOFPDU = "pdu"


class FSigStringEncoding(Enum):
    ASCII = "ascii"
    UTF8 = "utf8"
    UCS2 = "ucs2"
    ISO8859_1 = "iso8859-1"
    ISO8859_2 = "iso8859-2"
    WINDOWS = "windows"


@dataclass
class FSigCodingNumeric(FSigModelElement):
    min: Decimal = None
    max: Decimal = None
    offset: Decimal | None = None
    factor: Decimal | None = None


@dataclass
class FSigCodingBitfield(FSigModelElement):
    literals: list["FSigBitfieldLiteral"] = field(default_factory=list)


@dataclass
class FSigBitfieldLiteral(FSigModelElement):
    tag: Optional["FSigSignalTag"] = None
    value: int = None
    mask: int = None


class FSigSignalTag(Enum):
    NOT_SET = "NOT_SET"
    UNAVAILABLE = "UNAVAILABLE"
    UNFILLED = "UNFILLED"
    ERROR = "ERROR"


@dataclass
class FSigCodingEnumeration(FSigModelElement):
    literals: list["FSigEnumerator"] = field(default_factory=list)


@dataclass
class FSigEnumerator(FSigModelElement):
    tag: FSigSignalTag | None = None
    value: int = None
