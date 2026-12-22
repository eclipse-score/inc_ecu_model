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

from score.parsers.franca_parser.model.cdepl.component_deployment import ComponentDeployment
from score.parsers.franca_parser.model.cdepl.device_deployment import (
    AEpGroupDeployment,
    ChannelDeployment,
    ClusterDeployment,
    DeviceDeployment,
)
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    PartialNetworkDeploymentSet,
)
from score.parsers.franca_parser.model.cdepl.realization_deployment import RealizationDeployment
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel


@dataclass
class ComponentDeploymentModel(FDEPLFileModel):
    component_deployments: list[ComponentDeployment] = field(default_factory=list)
    realization_deployments: list[RealizationDeployment] = field(default_factory=list)
    service_deployments: list[ServiceDeployment] = field(default_factory=list)
    device_deployments: list[DeviceDeployment] = field(default_factory=list)
    aep_group_deployments: list[AEpGroupDeployment] = field(default_factory=list)
    cluster_deployments: list[ClusterDeployment] = field(default_factory=list)
    channel_deployments: list[ChannelDeployment] = field(default_factory=list)
    partial_network_sets: list[PartialNetworkDeploymentSet] = field(default_factory=list)


# hint traceback (container property ) can be added as an extra feature without changing the base structure
