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

from score.parsers.franca_parser.model.cdepl.port_deployments import (
    ProvidedPortDeployment,
    RequiredPortDeployment,
    SignalReceivePortDeployment,
    SignalSendPortDeployment,
)
from score.parsers.franca_parser.model.fdepl.definition import (
    DeploymentDefinition,
    DeploymentParameter,
)


@dataclass
class ComponentDeployment(DeploymentDefinition):
    port_deployments: list[
        RequiredPortDeployment | ProvidedPortDeployment | SignalSendPortDeployment | SignalReceivePortDeployment
    ] = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = None
