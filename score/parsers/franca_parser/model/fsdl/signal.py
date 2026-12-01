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

from dataclasses import dataclass
from enum import Enum

from score.parsers.franca_parser.model.fsdl.coding import FSigCoding
from score.parsers.franca_parser.model.fsdl.sig_model_element import FSigModelElement


@dataclass
class FSigSignal(FSigModelElement):
    modifier: "FSigSignalModifier" = None
    coding: FSigCoding = None


class FSigSignalModifier(Enum):
    SIGNAL = "signal"
    ALIVE = "alive_signal"
    CRC = "crc_signal"
    QUALIFIER = "qualifier_signal"
