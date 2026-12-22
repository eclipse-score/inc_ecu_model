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

from score.parsers.franca_parser.model.fcdl.components import Component
from score.parsers.franca_parser.model.fcdl.device import ECU
from score.parsers.franca_parser.model.fcdl.gateway import Gateway
from score.parsers.franca_parser.model.fcdl.realization import Realization
from score.parsers.franca_parser.model.franca_file import FrancaFileModel


@dataclass
class FCDLFile(FrancaFileModel):
    components: list[Component] | None = field(default_factory=list)
    realizations: list[Realization] | None = field(default_factory=list)
    devices: list[ECU] | None = field(default_factory=list)
    gateways: list[Gateway] | None = field(default_factory=list)
