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

from score.parsers.franca_parser.model.cdepl.pdu.frame_deployment import (
    FrameNestedDeployment,
    ScheduleDeployment,
)
from score.parsers.franca_parser.model.fdepl.definition import DeploymentDefinition


@dataclass
class ScheduleTableDeployment(DeploymentDefinition):
    schedules: list[ScheduleDeployment] = field(default_factory=list)


@dataclass
class BusDeployment(DeploymentDefinition):
    frames: list[FrameNestedDeployment] = field(default_factory=list)
    schedule_tables: list["ScheduleTableDeployment"] | None = field(default_factory=list)
