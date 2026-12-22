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

"""Component, prototype, delegate, and device reference resolution."""

import logging

from score.ecu_model.data_types.identifier import Identifier, QualifiedName, SelectableIdentifier
from score.parsers.franca_parser.model.fcdl.components import Component, Prototype
from score.parsers.franca_parser.model.fcdl.device import ECU
from score.parsers.franca_parser.model.fcdl.realization import Realization
from score.parsers.franca_parser.transformer.resolver.condition_check import check_condition_subset
from score.parsers.franca_parser.transformer.resolver.util_helpers import (
    get_device_comp_prototype_reference,
    resolve_element,
    resolve_element_from_imported_files,
)


def resolve_component_extension(derived_comps, local_file, transformed_trees):
    for derived_comp in derived_comps:
        if base_comp := resolve_element(derived_comp.extends, local_file, transformed_trees, ["fcdl"], "components"):
            if isinstance(base_comp, Component):
                derived_comp.extends = base_comp
                continue
            raise ValueError(f"Invalid resolved extends type: {base_comp}")
        raise ValueError(f"Could not find extended component {derived_comp.extends}")


def resolve_prototypes(unresolved_prototypes, franca_file, transformed_trees=None):
    for unresolved_prototype in unresolved_prototypes:
        comp_fqn = unresolved_prototype.component_instance
        if comp := resolve_element(comp_fqn, franca_file, transformed_trees, ["fcdl"], "components"):
            if isinstance(comp, Component):
                unresolved_prototype.component_instance = comp
                continue
            raise ValueError(
                f"The resolved component type is wrong: {comp_fqn} of prototype {unresolved_prototype.name}"
            )
        raise ValueError(f"Could not find component {comp_fqn} of prototype {unresolved_prototype.name}")


def set_source_of_assembly(assembly, component):
    source_prototype = next(
        (prototype for prototype in component.prototypes if prototype.name == assembly.source.names[0]), None
    )
    if source_prototype is not None:
        for port in source_prototype.component_instance.ports:
            if assembly.source.names[-1] == port.name:
                assembly.source = port
                return port
    return None


def set_destination_of_assembly(assembly, component):
    dest_prototype = next(
        (prototype for prototype in component.prototypes if prototype.name == assembly.destination.names[0]), None
    )
    if dest_prototype is not None:
        for port in dest_prototype.component_instance.ports:
            if assembly.destination.names[-1] == port.name:
                assembly.destination = port
                return port
    return None


def resolve_assemblies(unresolved_assemblies):
    for component in unresolved_assemblies:
        for assembly in component.assemblies:
            resolved_source = set_source_of_assembly(assembly, component)
            resolved_dest = set_destination_of_assembly(assembly, component)
            if not resolved_source:
                raise ValueError(f"Assembly source port {assembly.source} not found")
            if not resolved_dest:
                raise ValueError(f"Assembly destination port {assembly.destination} not found")


def get_interface_element(interface, referenced_elem, elem_type):
    referenced_elem_name = referenced_elem.names[-1]
    elements = getattr(interface, elem_type, [])
    for element in elements.values() if isinstance(elements, dict) else elements:
        name = element.name
        if isinstance(name, SelectableIdentifier) and name.as_str.split(":")[-1] == referenced_elem_name.as_str:
            return element
        if isinstance(name, Identifier) and name == referenced_elem_name:
            return element
    raise ValueError(f"Could not find referenced {elem_type} {referenced_elem.names} in interface {interface.name}.")


def get_referenced_interface_element(interface, referenced_elem):
    if isinstance(referenced_elem, dict):
        for kind, element_type in (("attribute", "attributes"), ("method", "methods"), ("broadcast", "broadcasts")):
            if kind in referenced_elem:
                return get_interface_element(interface, referenced_elem[kind], element_type)
    raise ValueError(f"Could not find referenced interface element {next(iter(referenced_elem.values()))}")


def get_referenced_interface(referenced_interface_id, local_file, transformed_trees):
    interface_list = resolve_element_from_imported_files(
        referenced_interface_id, local_file.imported_files, transformed_trees, ["fidl"], "interfaces"
    )
    if len(interface_list) > 1:
        raise RuntimeError(
            f"name clash for referenced interface {referenced_interface_id} with file {', '.join(str(file) for _, file in interface_list)}"
        )
    if len(interface_list) == 1:
        return interface_list[0][0]
    raise ValueError(f"Could not find referenced interface {referenced_interface_id} in file {local_file.file_path}")


def resolve_source_port(delegate, component_or_realization):
    logging.debug(
        "Start to resolve source port %s for delegate in %s...", delegate.source_port, component_or_realization.name
    )
    if isinstance(component_or_realization, Realization):
        if not isinstance(component_or_realization.target, Prototype):
            raise ValueError(f"realization target {component_or_realization.target} is invalid.")
        source_port_container = component_or_realization.target.component_instance
    elif isinstance(component_or_realization, Component):
        source_port_container = component_or_realization.extends
    else:
        return
    if not isinstance(source_port_container, Component):
        raise ValueError(f"source port container {source_port_container} is invalid.")
    for source_port in source_port_container.ports:
        if source_port.name == delegate.source_port:
            delegate.source_port = source_port
            return
    raise ValueError(f"source port {delegate.source_port} transform failed.")


def resolve_destination_port(delegate, component_or_realization):
    logging.debug(
        "Start to resolve destination port %s for delegate in %s...",
        delegate.destination_port,
        component_or_realization.name,
    )
    destination_container_name, destination_name = delegate.destination_port.names[-2:]
    destination_container = next(
        (
            prototype.component_instance
            for prototype in component_or_realization.prototypes
            if prototype.name == destination_container_name
        ),
        None,
    )
    if not isinstance(destination_container, Component):
        raise ValueError(f"destination port container {destination_container} is invalid.")
    for destination_port in destination_container.ports:
        if destination_port.name == destination_name:
            delegate.destination_port = destination_port
            return
    raise ValueError(f"destination port {delegate.destination_port} transform failed.")


def resolve_delegate_ports(component_or_realization):
    file_path = getattr(getattr(component_or_realization, "container", None), "file_path", "")
    for delegate in component_or_realization.delegates:
        resolve_source_port(delegate, component_or_realization)
        resolve_destination_port(delegate, component_or_realization)
        check_condition_subset(delegate.source_port, delegate.destination_port, file_path)


def resolve_realization_targets(unresolved_realization_targets, franca_file, transformed_trees):
    for realization in unresolved_realization_targets:
        root_comp_name, prototype_name = realization.target.names[-2:]
        prototype = get_device_comp_prototype_reference(root_comp_name, prototype_name, franca_file, transformed_trees)
        if prototype:
            if isinstance(prototype, Prototype):
                realization.target = prototype
                resolve_delegate_ports(realization)
                continue
            raise ValueError(f"The resolved device component prototype type is wrong: {prototype_name.as_str}")
        raise ValueError(f"resolve realization target {prototype_name.as_str} failed.")


def update_unresolved_adapter(unresolved_adapter, resolved, fcdl_file):
    for ecu in fcdl_file.devices:
        for device in ecu.devices:
            if not isinstance(device, ECU):
                for switch_port in device.switch_ports:
                    if switch_port.wired_to == unresolved_adapter:
                        switch_port.wired_to = resolved
        for adapter in ecu.adapters:
            if adapter.wired_to == unresolved_adapter:
                adapter.wired_to = resolved


def check_adapters_in_current_file(fcdl_file, unresolved_elem):
    for kind in ("wired_to_adapter", "parent_adapter"):
        if kind in unresolved_elem:
            for device in fcdl_file.devices:
                for adapter in device.adapters:
                    if adapter.name == unresolved_elem[kind].names[-1]:
                        update_unresolved_adapter(unresolved_elem[kind], adapter, fcdl_file)
                        return adapter
    return None


def resolve_local_ecu_elements(fcdl_file, unresolved_ecu_elements):
    for unresolved_elem in unresolved_ecu_elements:
        if (
            "wired_to_adapter" in unresolved_elem or "parent_adapter" in unresolved_elem
        ) and check_adapters_in_current_file(fcdl_file, unresolved_elem) is None:
            raise NameError("This adapter is not defined or does not exist.", unresolved_elem)


def resolve_wired_to_adapter_of_switch_port(switch, ecu):
    for switch_port in switch.switch_ports:
        if isinstance(switch_port.wired_to, QualifiedName):
            for adapter in ecu.adapters:
                if switch_port.wired_to.names[-1] == adapter.name:
                    switch_port.wired_to = adapter
                    break
            else:
                raise ValueError(
                    f"resolve wired_to adapter {switch_port.wired_to} of switch port {switch_port.name} failed."
                )
