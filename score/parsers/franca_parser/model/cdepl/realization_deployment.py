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

from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fcdl.realization import Realization
from score.parsers.franca_parser.model.fdepl.definition import DeploymentDefinition


@dataclass
class RealizationDeployment(DeploymentDefinition):
    whitebox_component: Realization = None
    blackbox_service: ServiceDeployment = None  # with target device_component
    services: list[ServiceDeployment] = field(default_factory=list)  # with target service_component
