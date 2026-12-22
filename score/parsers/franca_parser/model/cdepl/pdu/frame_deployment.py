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

from score.parsers.franca_parser.model.cdepl.partial_network_deployment import ActivePartialNetworkDeploymentSet
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import PduNestedDeployment
from score.parsers.franca_parser.model.fdepl.definition import DeploymentDefinition


@dataclass
class ScheduleDeployment:
    pass


@dataclass
class FrameDeployment(DeploymentDefinition):
    lin_substitution_frames: list["FrameDeployment"] = field(default_factory=list)
    lin_collision_resolving_scheduletables: list["ScheduleDeployment"] | None = field(default_factory=list)
    pdus: list["PduNestedDeployment"] = field(default_factory=list)
    activations: list[ActivePartialNetworkDeploymentSet] = field(default_factory=list)


@dataclass
class FrameNestedDeployment(DeploymentDefinition):
    deploy: "FrameDeployment" = None
    nested: list[PduNestedDeployment] = field(default_factory=list)
