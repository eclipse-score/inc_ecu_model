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
from score.parsers.franca_parser.model.fcdl.components import Prototype
from score.parsers.franca_parser.model.fdepl.definition import (
    DeploymentDefinition,
    DeploymentElement,
    DeploymentParameter,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification


@dataclass
class ActivityDeployment(DeploymentElement):
    name: str = None
    specification: DeploymentSpecification = None
    dependencies: list["ActivityDeployment"] = field(default_factory=list)


@dataclass
class ServiceDeployment(DeploymentDefinition):
    port_deployments: list[
        RequiredPortDeployment | ProvidedPortDeployment | SignalReceivePortDeployment | SignalSendPortDeployment
    ] = field(default_factory=list)
    activity_deployments: list[ActivityDeployment] | None = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = None
    # NOTE: For service deployment(fd_service) in franca grammar, the target should be a service component prototype(contains in realization)
    # or a device component prototype(contains in root component). But in class model, the member variable 'target' points to the service component
    # or the device component. And the member variable 'prototype' points to the prototype instance.
    prototype: Prototype = None
