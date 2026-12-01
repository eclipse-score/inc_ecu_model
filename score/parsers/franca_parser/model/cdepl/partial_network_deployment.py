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

# pylint: disable=F0002
from dataclasses import dataclass, field

from score.parsers.franca_parser.model.fdepl.definition import (
    DeploymentDefinition,
)


@dataclass
class AbstractPartialNetworkDeployment(DeploymentDefinition):
    value: int = None


@dataclass
class PartialNetworkFunctionalDeployment(AbstractPartialNetworkDeployment):
    pass


@dataclass
class PartialNetworkBasicDeployment(AbstractPartialNetworkDeployment):
    pass


@dataclass
class PartialNetworkDeploymentSet(DeploymentDefinition):
    members: list[AbstractPartialNetworkDeployment] = field(default_factory=list)


@dataclass
class PartialNetworkDeploymentRef(DeploymentDefinition):
    partial_network: AbstractPartialNetworkDeployment = None


@dataclass
class ActivePartialNetworkDeploymentSet(DeploymentDefinition):
    partial_network_refs: list[PartialNetworkDeploymentRef] = field(default_factory=list)
    partial_network_set: PartialNetworkDeploymentSet = None
