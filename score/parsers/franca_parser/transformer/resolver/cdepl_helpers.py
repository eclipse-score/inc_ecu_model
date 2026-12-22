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

"""Component deployment and PDU reference resolution helpers."""

import logging

from score.ecu_model.data_types.identifier import QualifiedName
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.port_deployments import ProvidedPortDeployment, RequiredPortDeployment
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fdepl.interface_deployment import EventGroup
from score.parsers.franca_parser.transformer.resolver.fdepl_resolver import FDEPLResolver
from score.parsers.franca_parser.transformer.resolver.resolver_by_fqn import resolve_element_by_fqn
from score.parsers.franca_parser.transformer.resolver.util_helpers import (
    fqn_suffix_match,
    get_device_comp_prototype_reference,
    get_file_from_transformed_trees,
    get_svc_comp_prototype_reference,
    resolve_element,
    resolve_imported_element,
    resolve_pdu_reference_from_source_list,
)


def get_prototype_reference(target, transformed_trees, local_file):
    if prototype := get_svc_comp_prototype_reference(target.names[-2], target.names[-1], local_file, transformed_trees):
        return prototype
    if prototype := get_device_comp_prototype_reference(
        target.names[-2], target.names[-1], local_file, transformed_trees
    ):
        return prototype
    raise ValueError(f"Referenced component instance {target} not found")


def get_referenced_component(transformed_trees, target, local_file):
    if len(target.names) > 1:
        return get_prototype_reference(target, transformed_trees, local_file)
    raise ValueError(f"Referenced component instance {target} is invalid")


def get_referenced_port(port_fqn, component):
    for port in component.ports:
        if port.name == port_fqn.names[-1]:
            return port
    raise ValueError(f"Referenced port {port_fqn} not found")


def resolve_referenced_event_groups(event_group_ref, used_fd_interface, local_file):
    if not used_fd_interface:
        raise ValueError(
            f"No InterfaceDeployment is used, referenced event group {event_group_ref} in file {local_file.file_path} cannot be resolved"
        )
    for index, unresolved_eg in enumerate(event_group_ref.used_event_groups):
        for elem in used_fd_interface.deployment_elements:
            if isinstance(elem, EventGroup) and elem.name == unresolved_eg:
                event_group_ref.used_event_groups[index] = elem
                break
        else:
            raise ValueError(f"Referenced event group {unresolved_eg} in file {local_file.file_path} not found")


def resolve_realization_depl_members(franca_file, transformed_trees, resolver: FDEPLResolver):
    for realization_depl in franca_file.realization_deployments:
        resolve_realization_depl_target(realization_depl, transformed_trees, franca_file)
        resolve_realization_depl_whtbox_comp(realization_depl, transformed_trees, franca_file)
        resolve_realization_depl_blkbox_svc(realization_depl, transformed_trees, franca_file)
        resolve_realization_depl_svcs(realization_depl, transformed_trees, franca_file)
        resolve_realization_depl_spec(realization_depl, resolver, franca_file)


def resolve_realization_depl_target(realization_depl, transformed_trees, franca_file):
    target_fqn = realization_depl.target
    if prototype := get_device_comp_prototype_reference(
        target_fqn.names[-2], target_fqn.names[-1], franca_file, transformed_trees
    ):
        realization_depl.target = prototype
        return
    if prototype := get_svc_comp_prototype_reference(
        target_fqn.names[-2], target_fqn.names[-1], franca_file, transformed_trees
    ):
        realization_depl.target = prototype
        return
    raise ValueError(f"resolve target of realization deployment: {realization_depl.name.as_str} failed.")


def resolve_realization_depl_whtbox_comp(realization_depl, transformed_trees, franca_file):
    if whitebox_component := resolve_imported_element(
        realization_depl.whitebox_component, franca_file, transformed_trees, ["fcdl"], "realizations"
    ):
        realization_depl.whitebox_component = whitebox_component
        return
    raise ValueError(f"resolve whitebox component of realization deployment: {realization_depl.name.as_str} failed.")


def resolve_realization_depl_blkbox_svc(realization_depl, transformed_trees, franca_file):
    if blackbox_service := resolve_element(
        realization_depl.blackbox_service, franca_file, transformed_trees, ["cdepl"], "service_deployments"
    ):
        realization_depl.blackbox_service = blackbox_service
        return
    raise ValueError(f"resolve blackbox service of realization deployment: {realization_depl.name.as_str} failed.")


def resolve_realization_depl_svcs(realization_depl, transformed_trees, franca_file):
    for index, service_fqn in enumerate(realization_depl.services):
        if svc_depl := resolve_element(service_fqn, franca_file, transformed_trees, ["cdepl"], "service_deployments"):
            if isinstance(svc_depl, ServiceDeployment):
                realization_depl.services[index] = svc_depl
                continue
            raise ValueError(f"The resolved svc depl type is wrong: {service_fqn}.")
        raise ValueError(
            f"resolve service {service_fqn.as_str} of realization deployment: {realization_depl.name.as_str} failed."
        )


def resolve_realization_depl_spec(realization_depl, resolver: FDEPLResolver, current_file):
    try:
        realization_depl.specification = resolver.resolve_base_specification(
            realization_depl.specification, current_file
        )
    except ValueError as original_exception:
        raise ValueError(
            f"resolve specification of realization deployment: {realization_depl.name.as_str} failed."
        ) from original_exception


def resolve_device_depl_extensions(franca_file, transformed_trees):
    for device_depl in franca_file.device_deployments:
        if device_depl.partitions is not None:
            for index, partition in enumerate(device_depl.partitions):
                if resolved_device_depl := resolve_element(
                    partition, franca_file, transformed_trees, ["cdepl"], "service_deployments"
                ):
                    device_depl.partitions[index] = resolved_device_depl
                else:
                    raise ValueError(f"Referenced extension(service deployment) {partition} not found.")


def resolve_adapter_depl_target(adapter_depl, device):
    for adapter in device.adapters:
        if adapter.name == adapter_depl.target.names[-1]:
            adapter_depl.target = adapter
            return
    raise ValueError(f"Target {adapter_depl.target.names} of adapter deployment not found")


def get_port_partition(bind_service_name, device_depl, franca_file):
    partition_map = {partition.name.as_str: partition for partition in device_depl.partitions}
    partition = partition_map.get(bind_service_name)
    if partition:
        return partition
    for realization_depl in franca_file.realization_deployments:
        if realization_depl.blackbox_service.name.as_str in partition_map:
            partition = next(
                (service for service in realization_depl.services if service.name.as_str == bind_service_name), None
            )
            if partition:
                return partition
    return None


def get_referenced_bind_port(bind_port, device_depl, franca_file):
    partition = get_port_partition(bind_port.names[-2].as_str, device_depl, franca_file)
    if partition is None:
        raise ValueError(f"Referenced partition {bind_port.names[-2].as_str} in bind port not found")
    for port_depl in partition.port_deployments:
        if bind_port.names[-1] == port_depl.name:
            return port_depl
    raise ValueError(f"Referenced bind port {bind_port} not found")


def get_referenced_bind_port_event_group(bind_port, franca_file, imports):
    event_group_fqn = bind_port.event_group
    if not isinstance(event_group_fqn, QualifiedName):
        return None
    name_ids = event_group_fqn.names
    port_depl = bind_port.port
    if not name_ids:
        logging.debug("The eventgroup FQN is empty for bind port deployment: %s.", port_depl.name.as_str)
        return None
    interface_depl_name, eventgroup_name = (name_ids[:-1], name_ids[-1]) if len(name_ids) > 1 else (None, name_ids[-1])
    if not interface_depl_name:
        if not isinstance(port_depl, (ProvidedPortDeployment, RequiredPortDeployment)):
            return None
        interface_depl = port_depl.used_fd_interface
        if interface_depl is None:
            raise ValueError(
                f"Can't resolve eventgroup {eventgroup_name.as_str} of bind port {port_depl.name.as_str} as neither used_fd_interface nor interface_depl_name is defined."
            )
    else:
        interface_depl = resolve_element(
            QualifiedName(interface_depl_name), franca_file, imports, ["depl"], "interface_deployments", True
        )
    for target in interface_depl.deployment_elements:
        if isinstance(target, EventGroup) and target.name == eventgroup_name:
            return target
    raise ValueError(f"Referenced event group {event_group_fqn.as_str} of bind port not found.")


def resolve_aep_group_and_bind_ports_of_aep_depls(franca_file, transformed_trees):
    for device_depl in franca_file.device_deployments:
        for adapter_depl in device_depl.adapter_deployments:
            for adapter_bind_port in adapter_depl.bindings:
                adapter_bind_port.port = get_referenced_bind_port(adapter_bind_port.port, device_depl, franca_file)
                adapter_bind_port.event_group = get_referenced_bind_port_event_group(
                    adapter_bind_port, franca_file, transformed_trees
                )
                for index, triggering in enumerate(adapter_bind_port.triggerings):
                    adapter_bind_port.triggerings[index] = resolve_element_by_fqn(
                        triggering, franca_file, transformed_trees, ["cdepl"], "pdu_triggering_deployments", True
                    )
            for nwep_depl in adapter_depl.network_endpoints:
                for aep_depl in nwep_depl.application_endpoints:
                    if aep_depl.aep_group:
                        aep_depl.aep_group = resolve_element(
                            aep_depl.aep_group, franca_file, transformed_trees, ["cdepl"], "aep_group_deployments", True
                        )
                    for aep_bind_port in aep_depl.bindings:
                        aep_bind_port.port = get_referenced_bind_port(aep_bind_port.port, device_depl, franca_file)
                        aep_bind_port.event_group = get_referenced_bind_port_event_group(
                            aep_bind_port, franca_file, transformed_trees
                        )
                        for index, triggering in enumerate(aep_bind_port.triggerings):
                            aep_bind_port.triggerings[index] = resolve_element_by_fqn(
                                triggering,
                                franca_file,
                                transformed_trees,
                                ["cdepl"],
                                "pdu_triggering_deployments",
                                True,
                            )


def resolve_channel_depl_elements(franca_file, transformed_trees):
    unresolved_channel_elem = {}
    for channel_depl in franca_file.channel_deployments:
        if channel_depl.target:
            channel_depl.target = resolve_element_by_fqn(
                channel_depl.target, franca_file, transformed_trees, ["cdepl"], "bus_deployments", True
            )
        for attr_name in ("adapters", "endpoints"):
            for index, element in enumerate(getattr(channel_depl, attr_name)):
                found = get_channel_elem_from_all_devices(element, attr_name, franca_file, transformed_trees)
                if not found:
                    unresolved_channel_elem.setdefault(attr_name, []).append(channel_depl)
                else:
                    getattr(channel_depl, attr_name)[index] = found[0][0]
    return unresolved_channel_elem


def resolve_channel_membership_elements(franca_file, transformed_trees):
    unresolved_channel_membership_elem = {}
    for device_depl in franca_file.device_deployments:
        for adapter in device_depl.adapter_deployments:
            membership = adapter.channel_membership
            if membership:
                cluster = resolve_element(
                    membership.cluster, franca_file, transformed_trees, ["cdepl"], "cluster_deployments"
                )
                if cluster is not None:
                    membership.cluster = cluster
                else:
                    unresolved_channel_membership_elem.setdefault("cluster", []).append(membership)
                if membership.default_channel and (
                    cluster is None
                    or resolve_pdu_reference_from_source_list(
                        membership, "default_channel", membership.cluster, "channel_list", strict=False
                    )
                ):
                    unresolved_channel_membership_elem.setdefault("default_channel", []).append(membership)
                added_memberships = False
                for member in membership.memberships:
                    unresolved = resolve_pdu_reference_from_source_list(
                        member, "channel", membership.cluster, "channel_list", strict=False
                    )
                    if unresolved and not added_memberships:
                        unresolved_channel_membership_elem.setdefault("memberships", []).append(membership)
                        added_memberships = True
    return unresolved_channel_membership_elem


def resolve_cluster_channels(franca_file, transformed_trees):
    unresolved_cluster_channels = {}
    for cluster in franca_file.cluster_deployments:
        added_in_unresolved = False
        for index, channel in enumerate(cluster.channel_list):
            if channel_depl := resolve_element(
                channel, franca_file, transformed_trees, ["cdepl"], "channel_deployments"
            ):
                cluster.channel_list[index] = channel_depl
            elif not added_in_unresolved:
                unresolved_cluster_channels.setdefault("channel_list", []).append(cluster)
                added_in_unresolved = True
    return unresolved_cluster_channels


def get_channel_elem_from_all_devices(fqn, attr_name, file, transformed_trees):
    def _get_channel_elem(model, found):
        for device_depl in model.device_deployments:
            if attr_name == "adapters":
                found.extend(
                    (adapter, model.file_path)
                    for adapter in device_depl.adapter_deployments
                    if fqn_suffix_match(fqn, adapter)
                )
            else:
                for adapter_depl in device_depl.adapter_deployments:
                    if adapter_depl:
                        found.extend(
                            (endpoint, model.file_path)
                            for endpoint in adapter_depl.network_endpoints
                            if fqn_suffix_match(fqn, endpoint)
                        )

    found = []
    attr_name_map = {"adapters": "adapter", "endpoints": "endpoint"}
    if isinstance(file, ComponentDeploymentModel):
        _get_channel_elem(file, found)
        imported_files = file.imported_files
    else:
        imported_files = file
    for imported_file in imported_files:
        if not str(imported_file.file_path).endswith("cdepl"):
            continue
        imported_f = get_file_from_transformed_trees(transformed_trees, imported_file.file_path)
        if imported_f is not None:
            _get_channel_elem(imported_f, found)
    if len(found) > 1:
        raise RuntimeError(
            f"Name clash for referenced {attr_name_map[attr_name]} {fqn.as_str} with file {', '.join(str(file) for _, file in found)}"
        )
    return found


def resolve_unresolved_pdu_cdepl_elements(unresolved_elements_dict, transformed_trees):
    for file_path, unresolved_elements in unresolved_elements_dict.items():
        cdepl_file = get_file_from_transformed_trees(transformed_trees, file_path)
        if cdepl_file is None:
            raise NameError(f"File path: {file_path} does not exist.")
        for unresolved in unresolved_elements.get("cluster", []):
            unresolved.cluster = resolve_element(
                unresolved.cluster, cdepl_file, transformed_trees, ["cdepl"], "cluster_deployments", True
            )
        for attr_name, unresolved_list in unresolved_elements.items():
            for unresolved in unresolved_list:
                if attr_name == "default_channel":
                    resolve_pdu_reference_from_source_list(
                        unresolved, "default_channel", unresolved.cluster, "channel_list"
                    )
                elif attr_name in ("memberships", "channel_list", "adapters", "endpoints"):
                    resolve_unresolved_pdu_cdepl_list_elements(unresolved, attr_name, cdepl_file, transformed_trees)


def resolve_unresolved_pdu_cdepl_list_elements(unresolved, attr_name, cdepl_file, transformed_trees):
    for index, elem in enumerate(getattr(unresolved, attr_name)):
        if attr_name == "memberships" and isinstance(elem.channel, QualifiedName):
            resolve_pdu_reference_from_source_list(elem, "channel", unresolved.cluster, "channel_list")
        elif not isinstance(elem, QualifiedName):
            continue
        elif attr_name == "channel_list":
            getattr(unresolved, attr_name)[index] = resolve_element(
                elem, cdepl_file, transformed_trees, ["cdepl"], "channel_deployments", True
            )
        else:
            found = get_channel_elem_from_all_devices(elem, attr_name, cdepl_file.imported_files, transformed_trees)
            if not found:
                raise ValueError(
                    f"Reference of {elem.as_str} in channel deployment({unresolved.name.as_str}) not found."
                )
            getattr(unresolved, attr_name)[index] = found[0][0]
