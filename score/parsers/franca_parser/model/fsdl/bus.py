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

from score.parsers.franca_parser.model.fsdl.frame import FSigFrame
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu
from score.parsers.franca_parser.model.fsdl.sig_model_element import FSigModelElement


@dataclass
class FSigBus(FSigModelElement):
    framerefs: list["FSigFrameRef"] = field(default_factory=list)


@dataclass
class FSigFrameRef(FSigModelElement):
    frame: FSigFrame = None
    excluded_pdus: list[FSigPdu] = field(default_factory=list)
