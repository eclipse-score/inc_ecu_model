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

from collections.abc import Mapping
from pathlib import Path

from score.ecu_model.architecture.ecu import Ecu
from score.ecu_model.communication.binding import CommunicationBinding, NetworkKind, ProtocolKind
from score.ecu_model.communication.service_interface import Broadcast, Method, ServiceInterface
from score.ecu_model.data_types.composite import DataTypeField
from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.ecu_model.model import ModelRegistry
from score.parsers.franca_parser.deployment_property_applier import (
    DeploymentPropertyApplier,
    get_fqn,
)
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.franca_file import FrancaFileModel


class EcuModelBuilder:
    """Build ECU model elements without reinterpreting deployments."""

    def __init__(self, registry: DeploymentPropertyApplier) -> None:
        self._registry = registry
        self._ecu_map: dict[str, Ecu] = {}
        self._service_interface_map: dict[tuple[str, NetworkKind], ServiceInterface] = {}

    @property
    def ecu_map(self) -> dict[str, Ecu]:
        """Return public ECU models indexed by fully qualified name."""
        return self._ecu_map

    @property
    def service_Interface_map(self) -> dict[tuple[str, NetworkKind], ServiceInterface]:
        return self._service_interface_map

    def create_ecus(self, transformed_files: Mapping[Path, FrancaFileModel]) -> None:
        """Materialize FCDL ECU targets and attach their resolved device deployment properties."""
        franca_ecus = [
            ecu
            for file_model in transformed_files.values()
            if isinstance(file_model, FCDLFile)
            for ecu in file_model.devices or []
        ]
        declared_ecus: set[str] = set()
        for franca_ecu in franca_ecus:
            ecu_fqn = get_fqn(franca_ecu)
            if ecu_fqn in declared_ecus:
                raise ValueError(f"Duplicate FCDL device declaration: {ecu_fqn}")
            declared_ecus.add(ecu_fqn)

        ecus_by_fqn = {ecu.fully_qualified_name: ecu for ecu in ModelRegistry.get_all_ecus().values()}
        for franca_ecu in franca_ecus:
            ecu_fqn = get_fqn(franca_ecu)
            ecu = ecus_by_fqn.get(ecu_fqn)
            properties = self._registry.properties_for(ecu_fqn)
            if ecu is None:
                namespace_fqn = ecu_fqn.rpartition(".")[0]
                namespace = QualifiedName(tuple(Identifier(part) for part in namespace_fqn.split(".") if part))
                ecu = Ecu(
                    name=franca_ecu.name,
                    namespace=namespace,
                    applications=[],
                    deployment_properties=properties.copy(),
                )
                ecus_by_fqn[ecu_fqn] = ecu
            elif properties:
                ecu.deployment_properties = {**ecu.deployment_properties, **properties}
            self._ecu_map[ecu_fqn] = ecu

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
