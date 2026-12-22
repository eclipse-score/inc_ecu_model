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

import uuid
from dataclasses import dataclass, field
from typing import Optional
from typing import Union as UnionTyping

from score.parsers.franca_parser.model.franca_file import (
    FrancaModelElement,
)


@dataclass
class Switch(FrancaModelElement):
    switch_ports: list["SwitchPort"] = field(default_factory=list)


@dataclass
class DaisyChain(FrancaModelElement):
    switch_ports: list["SwitchPort"] = field(default_factory=list)


@dataclass
class ComAdapter(FrancaModelElement):
    uid: uuid.UUID = field(default_factory=uuid.uuid4)
    private_: bool = False
    parent: Optional["ComAdapter"] = None
    wired_to: Optional["ComAdapter"] = None


@dataclass
class SwitchPort(FrancaModelElement):
    wired_to: ComAdapter = None


@dataclass
class ECU(FrancaModelElement):
    adapters: list[ComAdapter] = field(default_factory=list)
    devices: list[UnionTyping[Switch, DaisyChain, "ECU"]] = field(default_factory=list)
