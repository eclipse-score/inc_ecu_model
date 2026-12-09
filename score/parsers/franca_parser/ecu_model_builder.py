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

"""Build ECU models from registered Franca deployment properties."""

from score.ecu_model.communication.binding import CommunicationBinding, NetworkKind, ProtocolKind
from score.ecu_model.communication.service_interface import Broadcast, Method, ServiceInterface
from score.ecu_model.data_types.composite import DataTypeField
from score.parsers.franca_parser.deployment_property_applier import (
    DeploymentPropertyApplier,
    get_fqn,
)


class EcuModelBuilder:
    """Build ECU model elements without reinterpreting deployments."""

    def __init__(self, registry: DeploymentPropertyApplier) -> None:
        self._registry = registry
        self._service_interface_map: dict[tuple[str, NetworkKind], ServiceInterface] = {}

    @property
    def service_Interface_map(self) -> dict[tuple[str, NetworkKind], ServiceInterface]:
        return self._service_interface_map

    def create_service_interfaces(self) -> None:
        """Build ECU service models sharing effective registry property values."""
        for (interface_fqn, network), target in self._registry.interface_bindings.items():
            key = (interface_fqn, network)
            if key in self._service_interface_map:
                continue
            binding = CommunicationBinding(protocol=ProtocolKind.ARA_COM, network=network)
            self._service_interface_map[key] = ServiceInterface(
                name=target.name,
                namespace=target.namespace,
                design_element=target,
                deployment_binding=binding,
                service_id=self._registry.service_id_for(interface_fqn, network),
                interface_deployment_properties=self._registry.properties_for(interface_fqn, network),
                event_groups=self._registry.event_groups_for(interface_fqn, network),
                attribute_deployment_properties={
                    name: self._registry.properties_for(get_fqn(member, interface_fqn), network)
                    for name, member in target.attributes.items()
                },
                method_deployment_properties={
                    name: self._member_properties(interface_fqn, member, network)
                    for name, member in target.methods.items()
                },
                broadcast_deployment_properties={
                    name: self._member_properties(interface_fqn, member, network)
                    for name, member in target.broadcasts.items()
                },
            )

    def _member_properties(
        self, interface_fqn: str, member: Method | Broadcast, network: NetworkKind
    ) -> dict[str, object]:
        member_fqn = get_fqn(member, interface_fqn)
        properties = self._registry.properties_for(member_fqn, network).copy()
        directions = [("outputs", member.outputs)]
        if isinstance(member, Method):
            directions.insert(0, ("inputs", member.inputs))
        for direction, arguments in directions:
            deployments = self._argument_deployments(f"{member_fqn}.{direction}", arguments, network)
            if deployments:
                properties[ServiceInterface._ARGUMENT_PARAM_SET_KEYS[direction]] = deployments
        return properties

    def _argument_deployments(
        self,
        member_fqn: str,
        arguments: list[DataTypeField],
        network: NetworkKind,
    ) -> dict[str, dict[str, object]]:
        deployments: dict[str, dict[str, object]] = {}
        for argument in arguments:
            target_fqn = get_fqn(argument, member_fqn)
            if self._registry.has_properties(target_fqn, network):
                deployments[argument.name.as_str] = self._registry.properties_for(target_fqn, network)
        return deployments
