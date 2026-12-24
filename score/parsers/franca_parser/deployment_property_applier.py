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

"""Register resolved FDEPL properties in use-first order and deployment context."""

import logging
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import cast
from uuid import UUID

from score.ecu_model.communication.binding import NetworkKind
from score.ecu_model.communication.service_interface import EVENT_GROUP_REF_PREFIX, InterfaceDefinition
from score.ecu_model.data_types.common import DataTypeBase
from score.ecu_model.data_types.composite import DataTypeField
from score.ecu_model.data_types.enum import EnumDataType
from score.ecu_model.data_types.identifier import Identifier, QualifiedName, SelectableIdentifier
from score.parsers.franca_parser.model.cdepl.device_deployment import (
    AdapterDeployment,
    AEpGroupDeployment,
    ApplicationEndpointDeployment,
    ChannelDeployment,
    ChannelMember,
    ChannelMembership,
    ClusterDeployment,
    DeviceDeployment,
    NetworkEndpointDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.bus_deployment import BusDeployment
from score.parsers.franca_parser.model.cdepl.pdu.frame_deployment import FrameDeployment, FrameNestedDeployment
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduDeployment,
    PduMultiplexDeployment,
    PduNestedDeployment,
    PduSecuredDeployment,
    PduTimingCyclicDeployment,
    PduTimingEventDeployment,
    PduTimingRequestDeployment,
    PduTriggeringDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import SignalDeployment, SignalNestedDeployment
from score.parsers.franca_parser.model.cdepl.port_deployments import (
    InterfacePortDeployment,
    ProvidedPortDeployment,
    RequiredPortDeployment,
)
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fcdl.device import ComAdapter
from score.parsers.franca_parser.model.fcdl.ports import FCPort, Port
from score.parsers.franca_parser.model.fdepl.definition import (
    DeploymentDefinition,
    DeploymentElement,
    DeploymentParameter,
)
from score.parsers.franca_parser.model.fdepl.interface_deployment import (
    ArgumentDeployment,
    AttributeDeployment,
    BroadcastDeployment,
    EventGroup,
    EventGroupReference,
    InterfaceDeployment,
    MethodDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import (
    DeploymentPropertyType,
    DeploymentSpecification,
    ParameterDeclaration,
    PropertyFlag,
)
from score.parsers.franca_parser.model.fdepl.type_collection_deployment import (
    ArrayDeployment,
    DatatypeDeployment,
    EnumerationDeployment,
    FieldDeployment,
    StructDeployment,
    TypeCollectionDeployment,
    TypedefDeployment,
    UnionDeployment,
)
from score.parsers.franca_parser.model.fidl.type_collection import TypeCollection
from score.parsers.franca_parser.model.franca_file import FrancaFileModel, FrancaModelElement, SpecFlags


@dataclass(frozen=True)
class DeploymentBindingKey:
    """A deployment target's fully qualified name and enabled network binding."""

    target_fqn: str
    network: NetworkKind


@dataclass(frozen=True)
class DeploymentPropertyKey:
    """A design FQN or endpoint tuple, with an optional interface network binding."""

    target_fqn: str | tuple[UUID, str] | tuple[UUID, str, str]
    network: NetworkKind | None = None


@dataclass
class _TargetRegistration:
    target_fqn: str
    specification: DeploymentSpecification
    parameters: dict[str, object]
    default_parameters: set[str]
    event_group_name: Identifier | None = None


def get_fqn(element: object, parent_fqn: str | None = None) -> str:
    """Return a design FQN from an element's namespace or its parent FQN."""
    namespace = getattr(element, "namespace", None)
    namespace_fqn = namespace.as_str if isinstance(namespace, QualifiedName) else ""
    name = getattr(element, "name", None)
    if name is None and isinstance(element, AdapterDeployment):
        name = element.target.name
    if isinstance(element, TypeCollection) and name is None and namespace_fqn:
        return namespace_fqn
    if isinstance(name, (Identifier, QualifiedName, SelectableIdentifier)):
        name = name.as_str
    if not isinstance(name, str):
        raise RuntimeError(f"{element} cannot calculate its FQN")

    if isinstance(namespace, QualifiedName):
        return ".".join(part for part in (namespace_fqn, name) if part)
    if parent_fqn is None and isinstance(element, (FrancaModelElement, DeploymentDefinition, Port)):
        container = element.container
        if isinstance(container, FrancaFileModel):
            parent_fqn = container.namespace.as_str if container.namespace is not None else ""
        else:
            parent_fqn = get_fqn(container) if container is not None else ""
    if parent_fqn is None:
        raise RuntimeError(f"{element} cannot calculate its FQN without a namespace or parent FQN")
    return ".".join(part for part in (parent_fqn, name) if part)


class DeploymentPropertyApplier:
    """Reuse legacy traversal and merge order with binding-aware property keys."""

    _NETWORKS_BY_SPECIFICATION_NAME = {"someip": NetworkKind.SOMEIP, "ipc": NetworkKind.IPC}
    _SPEC_FLAGS_BY_NAME = {
        "ipc": SpecFlags.IPC_SPEC,
        "someip": SpecFlags.SOMEIP_SPEC,
        "persistency": SpecFlags.PERSISTENCY_SPEC,
        "event_depl": SpecFlags.DIAG_EVENT_SPEC | SpecFlags.DIAG_GENERAL_SPEC,
        "job_depl": SpecFlags.DIAG_JOB_SPEC | SpecFlags.DIAG_GENERAL_SPEC,
        "monitor_depl": SpecFlags.DIAG_MONITOR_SPEC | SpecFlags.DIAG_GENERAL_SPEC,
        "service_depl": SpecFlags.DIAG_SERVICE_SPEC | SpecFlags.DIAG_GENERAL_SPEC,
        "general": SpecFlags.DIAG_GENERAL_SPEC,
    }
    _ENUM_BACKING_TYPES = {
        "UInt8": (8, False),
        "UInt16": (16, False),
        "UInt32": (32, False),
        "UInt64": (64, False),
        "Int8": (8, True),
        "Int16": (16, True),
        "Int32": (32, True),
        "Int64": (64, True),
    }
    _SOMEIP_ENUM_WIDTHS = {1: (8, False), 2: (16, False), 4: (32, False)}
    _SERVICE_ID_PROPERTIES = {
        NetworkKind.SOMEIP: "SomeIpServiceID",
        NetworkKind.IPC: "IpcServiceId",
    }
    # Legacy field/argument host selection is intentionally independent of datatype.
    _FIELD_HOSTS = {"arrays", "strings", "numbers", "integers", "floats", "booleans"}
    _HOSTS_BY_DEPLOYMENT_TYPE = {
        ServiceDeployment: {"services", "components"},
        DeviceDeployment: {"devices"},
        AdapterDeployment: {"adapters"},
        ProvidedPortDeployment: {"provided_ports"},
        RequiredPortDeployment: {"required_ports"},
        NetworkEndpointDeployment: {"network_endpoints"},
        ApplicationEndpointDeployment: {"application_endpoints"},
        AEpGroupDeployment: {"aep_groups"},
        ClusterDeployment: set(),
        ChannelMembership: set(),
        ChannelMember: set(),
        ChannelDeployment: {"channels"},
        BusDeployment: {"busses"},
        FrameDeployment: {"frames"},
        FrameNestedDeployment: {"frame_in_bus"},
        PduDeployment: {"pdus"},
        PduNestedDeployment: {"pdu_in_frame"},
        PduSecuredDeployment: {"pdus_secured", "pdus"},
        PduMultiplexDeployment: {"multiplex_pdus"},
        PduTriggeringDeployment: {"pdu_triggerings"},
        PduTimingCyclicDeployment: {"pdu_timings_cyclic"},
        PduTimingEventDeployment: {"pdu_timings_event"},
        PduTimingRequestDeployment: {"pdu_timings_request"},
        SignalDeployment: {"signals"},
        SignalNestedDeployment: {"signal_in_pdu"},
        (ProvidedPortDeployment, EventGroupReference): {"provided_port_eventgroups"},
        (RequiredPortDeployment, EventGroupReference): {"required_port_eventgroups"},
        InterfaceDeployment: {"interfaces"},
        EventGroup: {"event_groups"},
        TypedefDeployment: {"typedefs", "strings"},
        ArrayDeployment: {"arrays", "strings"},
        StructDeployment: {"structs"},
        UnionDeployment: {"unions"},
        EnumerationDeployment: {"enumerations"},
        FieldDeployment: _FIELD_HOSTS,
        ArgumentDeployment: _FIELD_HOSTS,
        AttributeDeployment: {
            "attributes",
            "attribute_getters",
            "attribute_setters",
            "attribute_notifiers",
            *_FIELD_HOSTS,
        },
        BroadcastDeployment: {"broadcasts"},
        MethodDeployment: {"methods"},
    }

    _PDU_NESTED_DEPLOYMENTS = {
        BusDeployment: ("frames",),
        FrameDeployment: ("pdus",),
        FrameNestedDeployment: ("nested",),
        PduDeployment: ("signal_deployments",),
        PduSecuredDeployment: ("signal_deployments",),
        PduNestedDeployment: ("pdus", "triggerings", "nested"),
        PduTriggeringDeployment: ("timings",),
    }

    def __init__(self) -> None:
        # Store merged properties for design-target, binding-specific and endpoint lookups.
        # DeploymentPropertyKey(design FQN, optional network) -> {property name: value}.
        # Endpoint keys use (adapter UUID, network endpoint FQN[, application endpoint name]).
        self._target_parameter_map: dict[DeploymentPropertyKey, dict[str, object]] = {}
        # Locate named event-group properties when building each bound service interface.
        # Interface binding -> {event group name: key in _target_parameter_map}.
        self._event_group_keys_by_interface_binding: dict[
            DeploymentBindingKey, dict[Identifier, DeploymentPropertyKey]
        ] = {}
        # Avoid processing the same deployment again through use references or file traversal.
        # Retain objects as well as identities: temporary deployments must not suffer id reuse.
        self._registered: dict[int, DeploymentDefinition | DeploymentElement] = {}
        # Preserve contributions until all files are processed, then project them into applicable bindings.
        # Interface design FQN -> ordered contributions for the interface, members, arguments and event groups.
        self._pending_target_registrations: dict[str, list[_TargetRegistration]] = {}
        # Record explicitly enabled bindings for property projection and service-interface construction.
        # Interface binding -> design interface.
        self._interface_bindings: dict[DeploymentBindingKey, InterfaceDefinition] = {}
        # Filter contributions by specifications applicable to each network across all interfaces.
        # Network -> applicable specification identities, including bases.
        self._applicable_spec_by_binding: dict[NetworkKind, set[int]] = {}
        # Expose service deployments for consumers that need their deployment model and port relationships.
        # Service deployment FQN -> service deployment model, not its design target.
        self._svc_depls_map: dict[str, ServiceDeployment] = {}
        # Look up diagnostic interface properties when a port references that deployment.
        # Diagnostic interface deployment FQN -> {property name: value}.
        self._diag_interface_deployment_map: dict[str, dict[str, object]] = {}
        # Expose the referenced diagnostic interface properties through the design port.
        # Design port FQN -> properties of its used diagnostic interface deployment, or None if not registered.
        self._diag_port_used_interface_parameter_set_map: dict[str, dict[str, object] | None] = {}
        # Locate endpoint pairs associated with a port on a particular adapter.
        # (adapter UUID, design port FQN) -> [(network endpoint deployment, application endpoint deployment), ...].
        self._adapter_port_endpoints_map: dict[
            tuple[UUID, str], list[tuple[NetworkEndpointDeployment, ApplicationEndpointDeployment]]
        ] = {}

    @property
    def adapter_port_endpoints_map(
        self,
    ) -> Mapping[tuple[UUID, str], list[tuple[NetworkEndpointDeployment, ApplicationEndpointDeployment]]]:
        """Return network/application endpoint pairs indexed by adapter and port."""
        return self._adapter_port_endpoints_map

    @property
    def svc_depls_map(self) -> Mapping[str, ServiceDeployment]:
        """Return service deployments indexed by deployment FQN, not target FQN."""
        return self._svc_depls_map

    @property
    def diag_used_interface_parameter_set_map(self) -> Mapping[str, dict[str, object] | None]:
        """Return diagnostic interface properties associated with each design port."""
        return self._diag_port_used_interface_parameter_set_map

    @property
    def interface_bindings(self) -> Mapping[tuple[str, NetworkKind], InterfaceDefinition]:
        """Return explicitly enabled interfaces keyed by design FQN and network."""
        return {
            (context.target_fqn, context.network): interface for context, interface in self._interface_bindings.items()
        }

    def properties_for(
        self,
        target_fqn: str | tuple[UUID, str] | tuple[UUID, str, str],
        network: NetworkKind | None = None,
    ) -> dict[str, object]:
        """Look up effective properties without creating an entry."""
        return self._target_parameter_map.get(DeploymentPropertyKey(target_fqn, network), {})

    def has_properties(
        self,
        target_fqn: str | tuple[UUID, str] | tuple[UUID, str, str],
        network: NetworkKind | None = None,
    ) -> bool:
        """Distinguish an undeployed argument from a deployed argument with no properties."""
        return DeploymentPropertyKey(target_fqn, network) in self._target_parameter_map

    def service_id_for(self, interface_fqn: str, network: NetworkKind) -> int | None:
        """Return the effective service ID, if the binding declares one."""
        property_name = self._SERVICE_ID_PROPERTIES[network]
        return cast(int | None, self.properties_for(interface_fqn, network).get(property_name))

    def event_groups_for(self, interface_fqn: str, network: NetworkKind) -> dict[Identifier, dict[str, object]]:
        """Return the named event groups registered in one binding."""
        interface_binding = DeploymentBindingKey(interface_fqn, network)
        return {
            name: self._target_parameter_map[key]
            for name, key in self._event_group_keys_by_interface_binding.get(interface_binding, {}).items()
        }

    def apply(
        self,
        deployment: DeploymentDefinition | DeploymentElement,
        specification: DeploymentSpecification | None = None,
    ) -> None:
        """Apply deployments in legacy use-first order; the transformer resolves references."""
        self._apply(deployment, specification)

    @classmethod
    def _hosts_for_deployment(cls, deployment: DeploymentDefinition | DeploymentElement) -> set[str] | None:
        """Resolve declaration hosts for one deployment kind."""
        hosts = cls._HOSTS_BY_DEPLOYMENT_TYPE.get(type(deployment))
        if hosts is None:
            return None
        if isinstance(deployment, AttributeDeployment):
            hosts = hosts.copy()
            if not deployment.target.has_getter:
                hosts.discard("attribute_getters")
            if not deployment.target.has_setter:
                hosts.discard("attribute_setters")
        return hosts

    def _apply(
        self,
        deployment: DeploymentDefinition | DeploymentElement,
        specification: DeploymentSpecification | None,
        deferred_owner: InterfaceDefinition | None = None,
        parent_fqn: str | None = None,
    ) -> None:
        if id(deployment) in self._registered:
            return
        if isinstance(deployment, EventGroup):
            target = deployment
            if parent_fqn is None:
                raise ValueError("An event group deployment requires its parent FQN")
            parent_fqn = f"{parent_fqn}.event_groups"
        else:
            target = deployment.target
            if target is None:
                return
            if isinstance(target, DataTypeField) and parent_fqn is None:
                raise ValueError("A field deployment requires its parent FQN")
        # Definitions carry their own spec; child elements inherit their owner's spec.
        # Specification and target resolution is performed by the transformer.
        if isinstance(deployment, DeploymentDefinition) and deployment.specification is not None:
            specification = deployment.specification
        specification = cast(DeploymentSpecification, specification)
        network = None
        if isinstance(deployment, InterfaceDeployment):
            name = specification.name.names[-1].as_str if specification.name.names else ""
            network = self._NETWORKS_BY_SPECIFICATION_NAME.get(name)
        self._registered[id(deployment)] = deployment
        if isinstance(deployment, DeploymentDefinition):
            # Apply used deployments first so the current deployment can overwrite their values.
            for used in deployment.use_definitions:
                # Legacy registration skips names left by circular imports. The graph
                # later fixes those references without replaying registered deployments.
                if isinstance(used, DeploymentDefinition):
                    self._apply(used, specification)

        is_diag_event_or_monitor = isinstance(deployment, InterfaceDeployment) and specification.name.as_str in (
            "event_depl",
            "monitor_depl",
        )
        if isinstance(deployment, InterfaceDeployment):
            deferred_owner = None if is_diag_event_or_monitor else deployment.target
            if network is not None:
                context = DeploymentBindingKey(get_fqn(deferred_owner), network)
                self._interface_bindings[context] = deferred_owner
                registered = self._applicable_spec_by_binding.setdefault(network, set())
                if id(specification) not in registered:
                    registered.update(id(base) for base in self._specification_hierarchy(specification))

        target_fqn = get_fqn(target, parent_fqn)
        # Keep diagnostic event/monitor properties separate when deployments share a design interface.
        property_fqn = get_fqn(deployment) if is_diag_event_or_monitor else target_fqn
        has_applicable_host = self._apply_deployment_properties(
            deployment, specification, deferred_owner, target=target, target_fqn=property_fqn
        )
        if is_diag_event_or_monitor:
            self._diag_interface_deployment_map[property_fqn] = self.properties_for(property_fqn)

        if isinstance(deployment, (TypeCollectionDeployment, InterfaceDeployment)):
            for element in deployment.deployment_elements:
                self._apply(element, specification, deferred_owner, target_fqn)
        elif has_applicable_host and isinstance(deployment, StructDeployment):
            for field in deployment.fields:
                self._apply(field, specification, parent_fqn=target_fqn)
        elif has_applicable_host and isinstance(deployment, MethodDeployment):
            for direction, arguments in (("inputs", deployment.inputs), ("outputs", deployment.outputs)):
                for argument in arguments.values():
                    self._apply(argument, specification, deferred_owner, f"{target_fqn}.{direction}")
        elif has_applicable_host and isinstance(deployment, BroadcastDeployment):
            for argument in deployment.outputs.values():
                self._apply(argument, specification, deferred_owner, f"{target_fqn}.outputs")
        elif isinstance(deployment, ServiceDeployment):
            self._svc_depls_map.setdefault(get_fqn(deployment), deployment)
            for port_deployment in deployment.port_deployments:
                if port_specification := port_deployment.specification:
                    # NOTE: update the container in case of the extended port
                    port_deployment.target.container = target
                    # SOME/IP ports are registered through application endpoint bindings.
                    if port_specification.name.as_str != "someip":
                        if port_specification.name.as_str in ("event_depl", "monitor_depl"):
                            self._set_diag_port_used_parameters(port_deployment)
                        self._set_target_spec(port_deployment.target, port_specification.name.as_str)
                        self._apply(port_deployment, port_specification, parent_fqn=target_fqn)
        elif isinstance(deployment, AdapterDeployment):
            for network_endpoint in deployment.network_endpoints:
                self.set_endpoint_parameters(target, network_endpoint, specification=specification)
                for application_endpoint in network_endpoint.application_endpoints:
                    self.set_endpoint_parameters(
                        target, network_endpoint, application_endpoint, application_endpoint.specification
                    )
                    for binding in application_endpoint.bindings:
                        port_deployment = binding.port
                        if port_deployment.specification.name.as_str == "someip":
                            # NOTE: update the container in case of the extended port
                            port_deployment.target.container = port_deployment.container.target
                            self._set_target_spec(port_deployment.target, "someip")
                            self._apply(port_deployment, port_deployment.specification)
                            self.map_port_endpoints(target, port_deployment, network_endpoint, application_endpoint)
            self.apply_pdu(deployment.channel_membership, specification)

    @classmethod
    def get_type_and_fqn_for_pdu_depl(cls, deployment: DeploymentDefinition) -> str:
        deployment_type = f"{type(deployment).__name__} "
        if deployment.name is not None:
            return deployment_type + get_fqn(deployment)
        if (target := deployment.target) is not None:
            return deployment_type + f"w/o a name for target {get_fqn(target)}"
        if (deploy := getattr(deployment, "deploy", None)) is not None:
            return deployment_type + f"w/o a name in {cls.get_type_and_fqn_for_pdu_depl(deploy)}"
        return deployment_type + "w/o a name"

    def apply_pdu(
        self,
        deployment: DeploymentDefinition | None,
        specification: DeploymentSpecification | None = None,
    ) -> None:
        """Validate and traverse PDU deployments, registering only nodes with a target."""
        if deployment is None:
            return
        if specification is None and (specification := deployment.specification) is None:
            raise RuntimeError(f"{self.get_type_and_fqn_for_pdu_depl(deployment)} has no specification")
        hosts = self._HOSTS_BY_DEPLOYMENT_TYPE.get(type(deployment))
        if hosts is None:
            logging.error(f"No applicable hosts found for {self.get_type_and_fqn_for_pdu_depl(deployment)}")
            return
        declarations = self._declarations_for_hosts(specification, hosts)
        for parameter in deployment.parameter_set:
            declaration = declarations.get(parameter.name.as_str)
            if declaration is None:
                raise ValueError(
                    f"No applicable declaration found for parameter {parameter.name.as_str} "
                    f"in {self.get_type_and_fqn_for_pdu_depl(deployment)} on {specification.name.as_str}"
                )
            self._validate_value(parameter.value, declaration)
        # Preserve children-first registration; targetless nodes validate and traverse without registering properties.
        for attribute in self._PDU_NESTED_DEPLOYMENTS.get(type(deployment), ()):
            for nested in getattr(deployment, attribute):
                self.apply_pdu(nested, specification)
        if deployment.target is not None:
            properties = self._target_parameter_map.setdefault(DeploymentPropertyKey(get_fqn(deployment.target)), {})
            self._apply_parameters(deployment.target, deployment.parameter_set, specification, hosts, properties)

    def _set_diag_port_used_parameters(self, deployment: ProvidedPortDeployment | RequiredPortDeployment) -> None:
        port_fqn = get_fqn(deployment.target)
        interface_deployment_fqn = get_fqn(deployment.used_fd_interface)
        self._diag_port_used_interface_parameter_set_map[port_fqn] = self._diag_interface_deployment_map.get(
            interface_deployment_fqn
        )

    def set_endpoint_parameters(
        self,
        adapter: ComAdapter,
        network: NetworkEndpointDeployment,
        application: ApplicationEndpointDeployment | None = None,
        specification: DeploymentSpecification | None = None,
    ) -> None:
        key: tuple[UUID, str] | tuple[UUID, str, str] = (adapter.uid, get_fqn(network))
        endpoint = network if application is None else application
        properties: dict[str, object]
        if application is not None:
            key = (*key, application.name.as_str)
            properties = self._target_parameter_map.setdefault(DeploymentPropertyKey(key), {})
            if application.aep_group is not None:
                group = application.aep_group
                group_hosts = self._HOSTS_BY_DEPLOYMENT_TYPE[type(group)]
                group_declarations = self._declarations_for_hosts(group.specification, group_hosts)
                # A targetless group contributes explicit values only; endpoint values are applied afterwards.
                for parameter in group.parameter_set:
                    name = parameter.name.as_str
                    declaration = group_declarations.get(name)
                    if declaration is None:
                        raise ValueError(
                            f"No applicable declaration found for parameter {name} "
                            f"in {get_fqn(group)} on {group.specification.name.as_str}"
                        )
                    self._validate_value(parameter.value, declaration)
                    properties[name] = self._normalize_value(parameter.value, declaration)
        else:
            properties = self._target_parameter_map.setdefault(DeploymentPropertyKey(key), {})
        hosts = self._HOSTS_BY_DEPLOYMENT_TYPE[type(endpoint)]
        self._apply_parameters(
            adapter, endpoint.parameter_set, cast(DeploymentSpecification, specification), hosts, properties
        )

    def map_port_endpoints(
        self,
        adapter: ComAdapter,
        port_deployment: InterfacePortDeployment,
        network: NetworkEndpointDeployment,
        application: ApplicationEndpointDeployment,
    ) -> None:
        if not isinstance(port_deployment.target, FCPort):
            raise RuntimeError(f"PortDeployment in {get_fqn(adapter)} does not have a model target.")
        key = (adapter.uid, get_fqn(port_deployment.target))
        endpoints = self._adapter_port_endpoints_map.setdefault(key, [])
        pair = (network, application)
        if pair not in endpoints:
            endpoints.append(pair)

    @classmethod
    def _set_target_spec(cls, target: object, spec_name: str) -> None:
        if flag := cls._SPEC_FLAGS_BY_NAME.get(spec_name):
            target.spec_flags |= flag

    def apply_interface_deployments(self) -> None:
        """Merge checked parameters into all explicit bindings once, after all deployments are applied."""
        for context in self._interface_bindings:
            # Preserve registration order across targets before filtering this binding.
            for registration in self._pending_target_registrations.get(context.target_fqn, []):
                if id(registration.specification) not in self._applicable_spec_by_binding[context.network]:
                    continue
                key = DeploymentPropertyKey(registration.target_fqn, context.network)
                self._merge_properties_into_registry(
                    key, registration.parameters, registration.default_parameters, registration.specification, context
                )
                if registration.event_group_name is not None:
                    self._event_group_keys_by_interface_binding.setdefault(context, {})[
                        registration.event_group_name
                    ] = key

    def _merge_properties_into_registry(
        self,
        key: DeploymentPropertyKey,
        properties: dict[str, object],
        default_parameters: set[str],
        specification: DeploymentSpecification,
        context: DeploymentBindingKey | None = None,
    ) -> None:
        """Fill missing defaults and merge explicit values into one registry entry."""
        target_properties = self._target_parameter_map.setdefault(key, {})
        # Defaults only fill gaps; later explicit values overwrite earlier defaults or explicit values.
        for name, value in properties.items():
            if name in default_parameters:
                target_properties.setdefault(name, value)
            else:
                if name in target_properties:
                    self._warn_parameter_overwrite(
                        name, cast(str, key.target_fqn), specification, target_properties[name], value, context
                    )
                target_properties[name] = value

    def _apply_deployment_properties(
        self,
        deployment: DeploymentDefinition | DeploymentElement,
        specification: DeploymentSpecification,
        deferred_owner: InterfaceDefinition | None = None,
        *,
        target: object,
        target_fqn: str,
    ) -> bool:
        """Check parameters now; keep ordered interface contributions for binding merge."""
        hosts = self._hosts_for_deployment(deployment)
        # A declared host is applicable even when empty; inherited hosts count as well.
        if hosts is None or not any(
            host in current.hosts for current in self._specification_hierarchy(specification) for host in hosts
        ):
            return False
        if isinstance(deployment, (DatatypeDeployment, FieldDeployment)):
            deferred_owner = None
        registered_parameters: set[str] = set()
        event_group_name: Identifier | None = None
        if isinstance(deployment, EventGroup):
            event_group_name = deployment.name
            # Each group declaration satisfies required parameters independently.
        elif deferred_owner is not None:
            # Previous values from this spec or its bases can satisfy required
            # parameters. Values belonging only to another binding cannot.
            specification_ids = {id(current) for current in self._specification_hierarchy(specification)}
            registered_parameters = {
                name
                for registration in self._pending_target_registrations.get(get_fqn(deferred_owner), [])
                if registration.target_fqn == target_fqn and id(registration.specification) in specification_ids
                for name in registration.parameters
            }
        properties: dict[str, object] = {}
        if deferred_owner is None:
            # Datatype and field properties remain immediately visible on the design model.
            target_properties = (
                target.deployment_properties if isinstance(deployment, (DatatypeDeployment, FieldDeployment)) else {}
            )
            properties = self._target_parameter_map.setdefault(DeploymentPropertyKey(target_fqn), target_properties)
        default_parameters = self._apply_parameters(
            target, deployment.parameter_set, specification, hosts, properties, registered_parameters
        )
        if isinstance(deployment, EnumerationDeployment):
            self._apply_enum_backing_type(cast(EnumDataType, target))
        elif isinstance(deployment, (AttributeDeployment, BroadcastDeployment)):
            self._apply_event_group_reference(deployment.event_groups, specification, properties)
        elif isinstance(deployment, (ProvidedPortDeployment, RequiredPortDeployment)):
            self._apply_port_event_group(deployment, specification, properties)
        # Defer interface-owned targets (interface, members, arguments, event groups) for per-binding projection.
        # Datatype and field properties are applied directly above with deferred_owner=None.
        if deferred_owner is not None:
            self._pending_target_registrations.setdefault(get_fqn(deferred_owner), []).append(
                _TargetRegistration(
                    target_fqn,
                    specification,
                    properties,
                    default_parameters,
                    event_group_name,
                )
            )
            # Keep the legacy design-FQN entry independently of the later binding projection.
            self._merge_properties_into_registry(
                DeploymentPropertyKey(target_fqn), properties, default_parameters, specification
            )
        return True

    @staticmethod
    def _specification_hierarchy(specification: DeploymentSpecification) -> Iterator[DeploymentSpecification]:
        pending = [specification]
        visited: set[int] = set()
        while pending:
            current = pending.pop()
            if id(current) in visited:
                continue
            visited.add(id(current))
            yield current
            pending.extend(reversed(current.base_specifications))

    def _apply_event_group_reference(
        self,
        reference: EventGroupReference | None,
        specification: DeploymentSpecification,
        member_properties: dict[str, object],
    ) -> None:
        if reference is None or not reference.used_event_groups:
            return
        group_properties: dict[str, object] = {}
        for group in reference.used_event_groups:
            properties: dict[str, object] = {}
            self._apply_parameters(
                group, group.parameter_set, specification, self._HOSTS_BY_DEPLOYMENT_TYPE[EventGroup], properties
            )
            group_properties[cast(Identifier, group.name).as_str] = properties
        # "event_groups#<spec name>" -> {group name: {property name: value}}, stored on the member.
        member_properties[f"{EVENT_GROUP_REF_PREFIX}{specification.name.as_str}"] = group_properties

    def _apply_port_event_group(
        self,
        deployment: ProvidedPortDeployment | RequiredPortDeployment,
        specification: DeploymentSpecification,
        port_properties: dict[str, object],
    ) -> None:
        hosts = self._HOSTS_BY_DEPLOYMENT_TYPE[(type(deployment), EventGroupReference)]
        group_properties: dict[str, object] = {}
        for reference in deployment.event_group_refs:
            for group in reference.used_event_groups:
                properties = group_properties.setdefault(group.name.as_str, {})
                self._apply_parameters(deployment.target, reference.parameter_set, specification, hosts, properties)
        if group_properties:
            # Same nested shape as member event groups, but values come from the port's references.
            port_properties[f"{EVENT_GROUP_REF_PREFIX}{specification.name.as_str}"] = group_properties

    @classmethod
    def _apply_enum_backing_type(cls, target: EnumDataType) -> None:
        backing_type = target.deployment_properties.get("EnumBackingType")
        if backing_type is not None:
            storage = cls._ENUM_BACKING_TYPES.get(backing_type) if isinstance(backing_type, str) else None
            if storage is None:
                raise ValueError(f"Unsupported EnumBackingType value {backing_type!r}")
        else:
            someip_width = target.deployment_properties.get("SomeIpEnumWidth", 1)
            if not isinstance(someip_width, int) or isinstance(someip_width, bool):
                raise ValueError(
                    f"Unsupported SomeIpEnumWidth value {someip_width!r}: "
                    f"expected int, got {type(someip_width).__name__}"
                )
            storage = cls._SOMEIP_ENUM_WIDTHS.get(someip_width, cls._ENUM_BACKING_TYPES["UInt64"])
        target.size, target.signed = storage

    def _apply_parameters(
        self,
        target: object,
        parameters: list[DeploymentParameter],
        specification: DeploymentSpecification,
        hosts: set[str],
        applied_properties: dict[str, object],
        registered_parameters: set[str] | None = None,
    ) -> set[str]:
        default_parameters: set[str] = set()
        declarations = self._declarations_for_hosts(specification, hosts)
        # Explicit assignments take precedence over defaults and satisfy required declarations.
        for parameter in parameters:
            declaration = declarations.get(parameter.name.as_str)
            if declaration is None:
                logging.warning(
                    f"Ignoring undeclared deployment property {parameter.name.as_str} "
                    f"for {target.name.as_str} in specification {specification.name.as_str}"
                )
                continue
            self._validate_value(parameter.value, declaration)
            name = parameter.name.as_str
            value = self._normalize_value(parameter.value, declaration)
            if name in applied_properties:
                self._warn_parameter_overwrite(name, target.name.as_str, specification, applied_properties[name], value)
            applied_properties[name] = value
            if isinstance(target, (FrancaModelElement, InterfaceDefinition, DataTypeBase)):
                target.explicit_deployment_properties.add(name)
        # Legacy checks each specification's local declarations before visiting its bases.
        for current in self._specification_hierarchy(specification):
            for declaration in self._local_declarations_for_hosts(current, hosts).values():
                name = declaration.name.as_str
                if name in applied_properties or (registered_parameters is not None and name in registered_parameters):
                    continue
                default_value = self._default_value(declaration)
                if default_value is not None:
                    applied_properties[name] = self._normalize_value(default_value, declaration)
                    default_parameters.add(name)
                elif not self._is_optional(declaration):
                    raise ValueError(f"Required deployment property {name} is not set")
        return default_parameters

    def _warn_parameter_overwrite(
        self,
        name: str,
        target_name: str,
        specification: DeploymentSpecification,
        old_value: object,
        new_value: object,
        context: DeploymentBindingKey | None = None,
    ) -> None:
        location = ""
        if context is not None:
            interface = self._interface_bindings[context]
            location = f" in interface {get_fqn(interface)} ({context.network.value})"
        logging.warning(
            "Overwriting deployment property %s for %s%s in specification %s: %r -> %r",
            name,
            target_name,
            location,
            specification.name.as_str,
            old_value,
            new_value,
        )

    @staticmethod
    def _local_declarations_for_hosts(
        specification: DeploymentSpecification, hosts: set[str]
    ) -> dict[str, ParameterDeclaration]:
        return {
            name: declaration
            for host, declarations in specification.hosts.items()
            if host in hosts
            for name, declaration in declarations.items()
        }

    def _declarations_for_hosts(
        self, specification: DeploymentSpecification, hosts: set[str]
    ) -> dict[str, ParameterDeclaration]:
        declarations: dict[str, ParameterDeclaration] = {}
        # Resolve explicit assignments using the nearest declaration in the specification hierarchy.
        for current in self._specification_hierarchy(specification):
            for name, declaration in self._local_declarations_for_hosts(current, hosts).items():
                declarations.setdefault(name, declaration)
        return declarations

    @staticmethod
    def _default_value(declaration: ParameterDeclaration) -> object | None:
        return next(
            (
                liability.default_value
                for liability in declaration.liabilities
                if liability.property_flag is PropertyFlag.DEFAULT
            ),
            None,
        )

    @staticmethod
    def _is_optional(declaration: ParameterDeclaration) -> bool:
        return any(liability.property_flag is PropertyFlag.OPTIONAL for liability in declaration.liabilities)

    def _validate_value(self, value: object, declaration: ParameterDeclaration) -> None:
        values = value if isinstance(value, list) else [value]
        if declaration.type_reference.is_array != isinstance(value, list):
            raise ValueError(f"Invalid shape for deployment property {declaration.name.as_str}")
        for item in values:
            if not self._is_valid_scalar(item, declaration):
                raise ValueError(f"Invalid value for deployment property {declaration.name.as_str}")

    @staticmethod
    def _is_valid_scalar(value: object, declaration: ParameterDeclaration) -> bool:
        property_type = declaration.type_reference.property_type
        if property_type is DeploymentPropertyType.INTEGER:
            return isinstance(value, int) and not isinstance(value, bool)
        if property_type is DeploymentPropertyType.STRING:
            return isinstance(value, str)
        if property_type is DeploymentPropertyType.BOOLEAN:
            return isinstance(value, bool)
        if property_type is DeploymentPropertyType.ENUM:
            return isinstance(value, Identifier) and value in declaration.type_reference.enumerators
        return True

    @staticmethod
    def _normalize_value(value: object, declaration: ParameterDeclaration) -> object:
        if isinstance(value, list):
            return [DeploymentPropertyApplier._normalize_value(item, declaration) for item in value]
        if declaration.type_reference.property_type is DeploymentPropertyType.ENUM and isinstance(value, Identifier):
            return value.as_str
        return value
