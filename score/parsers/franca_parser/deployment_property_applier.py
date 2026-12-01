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

from score.ecu_model.communication.binding import NetworkKind
from score.ecu_model.communication.service_interface import InterfaceDefinition, ServiceInterface
from score.ecu_model.data_types.composite import DataTypeField
from score.ecu_model.data_types.enum import EnumDataType
from score.ecu_model.data_types.identifier import Identifier, QualifiedName, SelectableIdentifier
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


@dataclass(frozen=True)
class DeploymentBindingKey:
    """A deployment target's fully qualified name and enabled network binding."""

    target_fqn: str
    network: NetworkKind


@dataclass(frozen=True)
class DeploymentPropertyKey:
    """A design element's fully qualified name and optional network."""

    target_fqn: str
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
    if isinstance(element, TypeCollection) and name is None and namespace_fqn:
        return namespace_fqn
    if isinstance(name, (Identifier, SelectableIdentifier)):
        name = name.as_str
    if not isinstance(name, str):
        raise RuntimeError(f"{element} cannot calculate its FQN")

    if isinstance(namespace, QualifiedName):
        return ".".join(part for part in (namespace_fqn, name) if part)
    if parent_fqn is None:
        raise RuntimeError(f"{element} cannot calculate its FQN without a namespace or parent FQN")
    return ".".join(part for part in (parent_fqn, name) if part)


class DeploymentPropertyApplier:
    """Reuse legacy traversal and merge order with binding-aware property keys."""

    _NETWORKS_BY_SPECIFICATION_NAME = {"someip": NetworkKind.SOMEIP, "ipc": NetworkKind.IPC}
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

    def __init__(self) -> None:
        self._target_parameter_map: dict[DeploymentPropertyKey, dict[str, object]] = {}
        self._event_group_keys_by_interface_binding: dict[
            DeploymentBindingKey, dict[Identifier, DeploymentPropertyKey]
        ] = {}
        # Retain objects as well as identities: temporary deployments must not suffer id reuse.
        self._registered: dict[int, DeploymentDefinition | DeploymentElement] = {}
        self._pending_target_registrations: dict[str, list[_TargetRegistration]] = {}
        self._interface_bindings: dict[DeploymentBindingKey, InterfaceDefinition] = {}
        self._applicable_spec_by_binding: dict[NetworkKind, set[int]] = {}

    @property
    def interface_bindings(self) -> Mapping[tuple[str, NetworkKind], InterfaceDefinition]:
        """Return explicitly enabled interfaces keyed by design FQN and network."""
        return {
            (context.target_fqn, context.network): interface for context, interface in self._interface_bindings.items()
        }

    def properties_for(self, target_fqn: str, network: NetworkKind | None = None) -> dict[str, object]:
        """Look up effective properties without creating an entry."""
        return self._target_parameter_map.get(DeploymentPropertyKey(target_fqn, network), {})

    def has_properties(self, target_fqn: str, network: NetworkKind | None = None) -> bool:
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
                raise TypeError("Cannot determine design FQN for deployment without a target")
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
            for used in deployment.use_definitions:
                # Legacy registration skips names left by circular imports. The graph
                # later fixes those references without replaying registered deployments.
                if isinstance(used, DeploymentDefinition):
                    self._apply(used, specification)

        if isinstance(deployment, InterfaceDeployment):
            deferred_owner = deployment.target
            if network is not None:
                context = DeploymentBindingKey(get_fqn(deferred_owner), network)
                self._interface_bindings[context] = deferred_owner
                registered = self._applicable_spec_by_binding.setdefault(network, set())
                if id(specification) not in registered:
                    registered.update(id(base) for base in self._specification_hierarchy(specification))

        target_fqn = get_fqn(target, parent_fqn)
        self._apply_deployment_properties(
            deployment, specification, deferred_owner, target=target, target_fqn=target_fqn
        )

        if isinstance(deployment, (TypeCollectionDeployment, InterfaceDeployment)):
            for element in deployment.deployment_elements:
                self._apply(element, specification, deferred_owner, target_fqn)
        elif isinstance(deployment, StructDeployment):
            for field in deployment.fields:
                self._apply(field, specification, parent_fqn=target_fqn)
        elif isinstance(deployment, MethodDeployment):
            for direction, arguments in (("inputs", deployment.inputs), ("outputs", deployment.outputs)):
                for argument in arguments.values():
                    self._apply(argument, specification, deferred_owner, f"{target_fqn}.{direction}")
        elif isinstance(deployment, BroadcastDeployment):
            for argument in deployment.outputs.values():
                self._apply(argument, specification, deferred_owner, f"{target_fqn}.outputs")

    def apply_interface_deployments(self) -> None:
        """Merge checked parameters into all explicit bindings once, after all deployments are applied."""
        for context in self._interface_bindings:
            # Preserve registration order across targets before filtering this binding.
            for registration in self._pending_target_registrations.get(context.target_fqn, []):
                if id(registration.specification) not in self._applicable_spec_by_binding[context.network]:
                    continue
                key = DeploymentPropertyKey(registration.target_fqn, context.network)
                properties = self._target_parameter_map.setdefault(key, {})
                for name, value in registration.parameters.items():
                    if name in registration.default_parameters:
                        properties.setdefault(name, value)
                    else:
                        if name in properties:
                            self._warn_parameter_overwrite(
                                name,
                                registration.target_fqn,
                                registration.specification,
                                properties[name],
                                value,
                                context,
                            )
                        properties[name] = value
                if registration.event_group_name is not None:
                    self._event_group_keys_by_interface_binding.setdefault(context, {})[
                        registration.event_group_name
                    ] = key

    def _apply_deployment_properties(
        self,
        deployment: DeploymentDefinition | DeploymentElement,
        specification: DeploymentSpecification,
        deferred_owner: InterfaceDefinition | None = None,
        *,
        target: object,
        target_fqn: str,
    ) -> None:
        """Check parameters now; keep ordered interface contributions for binding merge."""
        hosts = self._hosts_for_deployment(deployment)
        if hosts is None:
            return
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
            properties = self._target_parameter_map.setdefault(
                DeploymentPropertyKey(target_fqn), target.deployment_properties
            )
        default_parameters = self._apply_parameters(
            target, deployment.parameter_set, specification, hosts, properties, registered_parameters
        )
        if isinstance(deployment, EnumerationDeployment):
            self._apply_enum_backing_type(cast(EnumDataType, target))
        elif isinstance(deployment, (AttributeDeployment, BroadcastDeployment)):
            self._apply_event_group_reference(deployment.event_groups, specification, properties)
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
        member_properties[f"{ServiceInterface._EVENT_GROUP_REF_PREFIX}{specification.name.as_str}"] = group_properties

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
