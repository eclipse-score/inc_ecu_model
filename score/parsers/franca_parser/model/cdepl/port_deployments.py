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

from franca_classmodel.common.franca_file import ValidIdentifier

from score.ecu_model.communication.service_interface import Attribute, Broadcast, Method
from score.parsers.franca_parser.model.fdepl.definition import (
    DeploymentElement,
    DeploymentParameter,
)
from score.parsers.franca_parser.model.fdepl.interface_deployment import (
    EventGroupReference,
    InterfaceDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal


@dataclass
class MapToAttributeOperation:
    pass


@dataclass
class InterfaceMappingAttribute:
    attribute: Attribute = None
    modifier: MapToAttributeOperation = None
    parameter_set: list[DeploymentParameter] | None = field(default_factory=list)


@dataclass
class InterfaceMappingBroadcast:
    broadcast: Broadcast = None
    parameter_set: list[DeploymentParameter] | None = field(default_factory=list)


@dataclass
class InterfaceMappingMethod:
    method: Method = None
    parameter_set: list[DeploymentParameter] | None = field(default_factory=list)


@dataclass
class InterfacePortDeployment(DeploymentElement):
    name: ValidIdentifier = None
    specification: DeploymentSpecification = None
    attributemappings: list[InterfaceMappingAttribute] = field(default_factory=list)
    broadcastmappings: list[InterfaceMappingBroadcast] = field(default_factory=list)
    methodmappings: list[InterfaceMappingMethod] = field(default_factory=list)


@dataclass
class RequiredPortDeployment(InterfacePortDeployment):
    used_fd_interface: InterfaceDeployment = None
    event_group_refs: list[EventGroupReference] = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = field(default_factory=list)
    attributemappings: list[InterfaceMappingAttribute] = field(default_factory=list)
    broadcastmappings: list[InterfaceMappingBroadcast] = field(default_factory=list)


@dataclass
class ProvidedPortDeployment(InterfacePortDeployment):
    used_fd_interface: InterfaceDeployment = None
    event_group_refs: list[EventGroupReference] = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = field(default_factory=list)
    attributemappings: list[InterfaceMappingAttribute] = field(default_factory=list)
    broadcastmappings: list[InterfaceMappingBroadcast] = field(default_factory=list)
    methodmappings: list[InterfaceMappingMethod] = field(default_factory=list)


@dataclass
class SignalMapping(DeploymentElement):
    signal: FSigSignal = None


@dataclass
class PduMapping(DeploymentElement):
    pdu: FSigPdu = None


@dataclass
class SignalPortDeployment(DeploymentElement):
    name: ValidIdentifier = None
    specification: DeploymentSpecification = None
    signal_mappings: list[SignalMapping] = field(default_factory=list)
    pdu_mappings: list[PduMapping] = field(default_factory=list)
    parameter_overwrites: list[DeploymentParameter] | None = field(default_factory=list)


@dataclass
class SignalReceivePortDeployment(SignalPortDeployment):
    pass


@dataclass
class SignalSendPortDeployment(SignalPortDeployment):
    pass
