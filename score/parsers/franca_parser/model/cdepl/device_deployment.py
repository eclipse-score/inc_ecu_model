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
from enum import Enum
from typing import Optional

from score.ecu_model.data_types.identifier import Identifier
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    ActivePartialNetworkDeploymentSet,
)
from score.parsers.franca_parser.model.cdepl.pdu.bus_deployment import BusDeployment
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduTriggeringDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import SignalDeployment
from score.parsers.franca_parser.model.cdepl.port_deployments import (
    InterfacePortDeployment,
    SignalPortDeployment,
)
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fdepl.definition import (
    DeploymentDefinition,
    DeploymentElement,
    DeploymentParameter,
)
from score.parsers.franca_parser.model.fdepl.interface_deployment import (
    EventGroup,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.franca_file import ConditionSet


class NwEpType(Enum):
    UNICAST = "unicast"
    MULTICAST = "multicast"


class AEpType(Enum):
    SENDING = "sending"
    RECEIVING = "receiving"
    PROVIDING = "providing"
    REQUIRING = "requiring"


@dataclass
class ResponseError:
    signal_refs: list[SignalDeployment] = field(default_factory=list)


@dataclass
class ChannelMember(DeploymentDefinition):
    channel: "ChannelDeployment" = None
    priority: int = None


@dataclass
class ChannelDeployment(DeploymentDefinition):
    adapters: list["AdapterDeployment"] = field(default_factory=list)
    endpoints: list["NetworkEndpointDeployment"] = field(default_factory=list)
    target: BusDeployment | None = None


@dataclass
class MacMulticastGroup:
    condition: ConditionSet | None = None
    name: Identifier = None
    address: str = None
    container: "ClusterDeployment" = None


@dataclass
class ClusterDeployment(DeploymentDefinition):
    channel_list: list[ChannelDeployment] = field(default_factory=list)
    mac_multicast_groups: list[MacMulticastGroup] = field(default_factory=list)


@dataclass
class ChannelMembership(DeploymentDefinition):
    cluster: ClusterDeployment = None
    default_channel: ChannelDeployment | None = None
    memberships: list[ChannelMember] = field(default_factory=list)


@dataclass
class BindPortDeployment(DeploymentElement):
    port: InterfacePortDeployment | SignalPortDeployment = None
    triggerings: list[PduTriggeringDeployment] | None = field(default_factory=list)
    event_group: EventGroup | None = None


@dataclass
class AEpGroupDeployment(DeploymentDefinition):
    pass


@dataclass
class ApplicationEndpointDeployment(DeploymentElement):
    name: Identifier = None
    specification: DeploymentSpecification = None
    type: AEpType = None
    aep_group: AEpGroupDeployment | None = None
    bindings: list[BindPortDeployment] = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = field(default_factory=list)


@dataclass
class NetworkEndpointDeployment(DeploymentDefinition):
    type: NwEpType = None
    _vlan: str = "default"
    application_endpoints: list[ApplicationEndpointDeployment] = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = field(default_factory=list)

    @property
    def vlan(self) -> str:
        return self._vlan


@dataclass
class AdapterDeployment(DeploymentDefinition):
    bindings: list[BindPortDeployment] = field(default_factory=list)
    response_errors: list[ResponseError] = field(default_factory=list)
    channel_membership: ChannelMembership | None = None
    network_endpoints: list[NetworkEndpointDeployment] = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = field(default_factory=list)


@dataclass
class DeviceDeployment(DeploymentDefinition):
    extends: Optional["DeviceDeployment"] = None
    partitions: list[ServiceDeployment] | None = field(default_factory=list)
    adapter_deployments: list[AdapterDeployment] = field(default_factory=list)
    activations: list[ActivePartialNetworkDeploymentSet] = field(default_factory=list)
