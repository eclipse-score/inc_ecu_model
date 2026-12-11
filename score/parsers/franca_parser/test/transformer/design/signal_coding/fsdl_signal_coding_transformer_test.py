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

import copy
import sys
from decimal import Decimal
from pathlib import Path

import pytest
from lark.exceptions import VisitError

from score.parsers.franca_parser.model.fsdl.coding import (
    FSigBasicTypeId,
    FSigCoding,
    FSigCodingBitfield,
    FSigCodingEnumeration,
    FSigCodingNumeric,
    FSigSignalTag,
    FSigSignum,
    FSigStringEncoding,
    FSigTermination,
)
from score.parsers.franca_parser.model.fsdl.fsdl_file import FSDLFile
from score.parsers.franca_parser.test.transformer.design.signal_coding.test_data.signal_coding_test_data import *
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer


@pytest.fixture(scope="module")
def coding_transformer_fixture():
    fsdl_file = copy.deepcopy(CODING_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    fsdl_transformer.transformed_trees = {Path(UNIT_FILE_PATH.name): UNIT_FILE}
    fsdl_transformer.transform(SIGNAL_CODING_FILE_TREE)
    return fsdl_file


@pytest.fixture(scope="module")
def unit_transformer_fixture():
    fsdl_file = copy.deepcopy(UNIT_FSDL_FILE)
    fsdl_transformer = FSDLTransformer(fsdl_file)
    fsdl_transformer.transform(SIGNAL_UNIT_FILE_TREE)
    return fsdl_file


def test_integer_type_transform_success(coding_transformer_fixture):
    assert isinstance(coding_transformer_fixture, FSDLFile)
    codings_list = list(coding_transformer_fixture.codings.values())
    assert len(codings_list) == 6
    integer_0 = codings_list[0]
    assert isinstance(integer_0.container, FSDLFile)
    assert id(integer_0.container) == id(coding_transformer_fixture)
    assert integer_0.signed == FSigSignum.UNSIGNED
    assert integer_0.basictype == FSigBasicTypeId.INTEGER
    assert len(integer_0.aliases) == 2
    assert integer_0.aliases[0].as_str == "test_alias_id"
    assert integer_0.aliases[1].as_str == "test_alias_str"
    assert integer_0.bitsize == 4
    assert integer_0.initial == 150
    assert integer_0.invalid == 15
    assert isinstance(integer_0.unit, FSigUnit)
    numeric = integer_0.numeric
    assert isinstance(numeric, FSigCodingNumeric)
    assert id(numeric.container) == id(integer_0)
    assert numeric.min == Decimal("0")
    assert numeric.max == Decimal("72057594037927932")
    assert numeric.offset == Decimal("2.1")
    assert numeric.factor == Decimal("-2.3e+35")
    bitfield = integer_0.bitfield
    assert isinstance(bitfield, FSigCodingBitfield)
    assert id(bitfield.container) == id(integer_0)
    assert len(bitfield.literals) == 2
    literal_0 = bitfield.literals[0]
    assert id(literal_0.container) == id(bitfield)
    assert literal_0.name.as_str == "bitfield_literal_0"
    assert literal_0.tag == FSigSignalTag.UNAVAILABLE
    assert len(literal_0.aliases) == 1
    assert literal_0.aliases[0].as_str == "bitfield0a"
    assert literal_0.value == 240
    assert literal_0.mask == 63
    literal_1 = bitfield.literals[1]
    assert id(literal_1.container) == id(bitfield)
    assert literal_1.name.as_str == "bitfield_literal_1"
    assert literal_1.tag == FSigSignalTag.NOT_SET
    assert len(literal_1.aliases) == 0
    assert literal_1.value == 0
    assert literal_1.mask == 240
    enumeration = integer_0.enumeration
    assert isinstance(enumeration, FSigCodingEnumeration)
    assert id(enumeration.container) == id(integer_0)
    assert len(enumeration.literals) == 2
    enumerator_0 = enumeration.literals[0]
    assert id(enumerator_0.container) == id(enumeration)
    assert enumerator_0.name.as_str == "enumerator_0"
    assert enumerator_0.tag == FSigSignalTag.UNAVAILABLE
    assert len(enumerator_0.aliases) == 1
    assert enumerator_0.aliases[0].as_str == "enumerator0a"
    assert enumerator_0.value == 1
    enumerator_1 = enumeration.literals[1]
    assert id(enumerator_1.container) == id(enumeration)
    assert enumerator_1.name.as_str == "enumerator_1"
    assert enumerator_1.tag == FSigSignalTag.NOT_SET
    assert len(enumerator_1.aliases) == 0
    assert enumerator_1.value == 2
    assert codings_list[5].unit.name.as_str == "unit1"


def test_integer_type_resolve_unit_not_found_error():
    with pytest.raises(VisitError) as excinfo:
        fsdl_file = copy.deepcopy(CODING_FSDL_FILE)
        fsdl_file.imported_files = []
        fsdl_transformer = FSDLTransformer(fsdl_file)
        fsdl_transformer.transform(SIGNAL_CODING_FILE_TREE)
    assert f"Referenced units unit0 in file {fsdl_file.file_path} not found" in str(excinfo.value)


def test_string_type_transform_success(coding_transformer_fixture):
    assert isinstance(coding_transformer_fixture, FSDLFile)
    codings_list = list(coding_transformer_fixture.codings.values())
    string_0 = codings_list[1]
    assert isinstance(string_0, FSigCoding)
    assert id(string_0.container) == id(coding_transformer_fixture)
    assert string_0.name.as_str == "string_type_0"
    assert string_0.basictype == FSigBasicTypeId.STRING
    assert string_0.min == 16
    assert string_0.max == 32
    assert string_0.termination == FSigTermination.HEXFF
    assert string_0.encoding == FSigStringEncoding.WINDOWS
    string_1 = codings_list[2]
    assert isinstance(string_1, FSigCoding)
    assert id(string_1.container) == id(coding_transformer_fixture)
    assert string_1.name.as_str == "string_type_1"
    assert string_1.basictype == FSigBasicTypeId.STRING
    assert string_1.min == 16
    assert string_1.max == 32
    assert string_1.termination is None
    assert string_1.encoding == FSigStringEncoding.WINDOWS


def test_byte_type_transform_success(coding_transformer_fixture):
    assert isinstance(coding_transformer_fixture, FSDLFile)
    byte_0 = list(coding_transformer_fixture.codings.values())[3]
    assert isinstance(byte_0, FSigCoding)
    assert id(byte_0.container) == id(coding_transformer_fixture)
    assert byte_0.name.as_str == "byte_type_0"
    assert byte_0.basictype == FSigBasicTypeId.BYTE
    assert byte_0.min is None
    assert byte_0.max == 20


def test_float_type_transform_success(coding_transformer_fixture):
    assert isinstance(coding_transformer_fixture, FSDLFile)
    float_0 = list(coding_transformer_fixture.codings.values())[4]
    assert isinstance(float_0, FSigCoding)
    assert id(float_0.container) == id(coding_transformer_fixture)
    assert float_0.name.as_str == "float_type_0"
    assert float_0.basictype == FSigBasicTypeId.FLOAT
    assert float_0.bitsize == 32


def test_unit_transform_success(unit_transformer_fixture):
    assert isinstance(unit_transformer_fixture, FSDLFile)
    units_list = list(unit_transformer_fixture.units.values())
    assert len(units_list) == 2
    unit_0 = units_list[0]
    assert isinstance(unit_0, FSigUnit)
    assert id(unit_0.container) == id(unit_transformer_fixture)
    assert unit_0.name.as_str == "sample_unit0"
    assert len(unit_0.aliases) == 0
    unit_1 = units_list[1]
    assert unit_1.name.as_str == "sample_unit1"
    assert len(unit_1.aliases) == 2
    assert unit_1.aliases[0].as_str == "sample_unit1_alias"
    assert unit_1.aliases[1].as_str == "sample_unit1_alias_id"


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
