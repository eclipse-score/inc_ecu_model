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

from score.parsers.franca_parser.model.fcdl.components import Prototype
from score.parsers.franca_parser.model.fcdl.delegate import Delegate
from score.parsers.franca_parser.model.franca_file import FrancaModelElement


@dataclass
class Realization(FrancaModelElement):
    target: Prototype = None  # root component prototype
    prototypes: list[Prototype] = field(default_factory=list)
    delegates: list[Delegate] = field(default_factory=list)
