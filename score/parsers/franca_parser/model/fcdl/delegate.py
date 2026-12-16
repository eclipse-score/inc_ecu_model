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

from score.parsers.franca_parser.model.fcdl.ports import FCPort
from score.parsers.franca_parser.model.franca_file import ConditionSet


@dataclass
class Delegate:
    port_type: str = None
    source_port: FCPort = None  # (both need to be of the same type, provided or required)
    destination_port: FCPort = None
    condition: ConditionSet | None = None
