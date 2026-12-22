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

import logging
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace

from lark import v_args

from score.ecu_model.data_types.identifier import (
    Identifier as ValidIdentifier,
)
from score.ecu_model.data_types.identifier import (
    QualifiedName as FullyQualifiedName,
)
from score.parsers.franca_parser.deployment_property_applier import DeploymentPropertyApplier
from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.component_deployment import (
    ComponentDeployment,
)
from score.parsers.franca_parser.model.cdepl.device_deployment import (
    AdapterDeployment,
    AEpGroupDeployment,
    AEpType,
    ApplicationEndpointDeployment,
    BindPortDeployment,
    ChannelDeployment,
    ChannelMember,
    ChannelMembership,
    ClusterDeployment,
    DeviceDeployment,
    MacMulticastGroup,
    NetworkEndpointDeployment,
    NwEpType,
    ResponseError,
)
from score.parsers.franca_parser.model.cdepl.partial_network_deployment import (
    ActivePartialNetworkDeploymentSet,
    PartialNetworkBasicDeployment,
    PartialNetworkDeploymentRef,
    PartialNetworkDeploymentSet,
    PartialNetworkFunctionalDeployment,
)
from score.parsers.franca_parser.model.cdepl.port_deployments import (
    InterfaceMappingAttribute,
    InterfaceMappingBroadcast,
    InterfaceMappingMethod,
    PduMapping,
    ProvidedPortDeployment,
    RequiredPortDeployment,
    SignalMapping,
    SignalReceivePortDeployment,
    SignalSendPortDeployment,
)
from score.parsers.franca_parser.model.cdepl.realization_deployment import (
    RealizationDeployment,
)
from score.parsers.franca_parser.model.cdepl.service_deployment import (
    ServiceDeployment,
)
from score.parsers.franca_parser.model.fdepl.interface_deployment import EventGroupReference as EventGroupRef
from score.parsers.franca_parser.model.fdepl.interface_deployment import InterfaceDeployment
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.model.fdepl.type_collection_deployment import TypeCollectionDeployment
from score.parsers.franca_parser.model.franca_file import ConditionSet
from score.parsers.franca_parser.transformer.fdepl_transformer import FDEPLTransformer
from score.parsers.franca_parser.transformer.resolver.cdepl_helpers import (
    get_referenced_component,
    get_referenced_port,
    resolve_adapter_depl_target,
    resolve_aep_group_and_bind_ports_of_aep_depls,
    resolve_channel_depl_elements,
    resolve_channel_membership_elements,
    resolve_cluster_channels,
    resolve_device_depl_extensions,
    resolve_realization_depl_members,
    resolve_referenced_event_groups,
)
from score.parsers.franca_parser.transformer.resolver.condition_check import check_condition_subset
from score.parsers.franca_parser.transformer.resolver.fdepl_resolver import (
    FDEPLResolver,
)
from score.parsers.franca_parser.transformer.resolver.util_helpers import resolve_imported_element


def _deployment(model_type, **values):
    metadata = {
        name: values.pop(name) for name in ("annotations", "condition", "container", "_deployed_type") if name in values
    }
    deployment = model_type(**values)
    for name, value in metadata.items():
        setattr(deployment, "target" if name == "_deployed_type" else name, value)
    return deployment


# pylint: disable=R0912,R0904
@dataclass
class CDEPLTransformer(FDEPLTransformer):
    franca_file: ComponentDeploymentModel = field(
        default_factory=lambda: ComponentDeploymentModel(file_path=Path(), namespace=None)
    )
    _unresolved_elements: list = field(default_factory=list)
    _deployment_property_applier: DeploymentPropertyApplier = field(kw_only=True)

    def __post_init__(self):
        self._transformed_files = self.transformed_trees
        self._parsed_file = SimpleNamespace(
            file_path=self.franca_file.file_path, imports=self.franca_file.imported_files
        )
        self._resolver = FDEPLResolver(self.transformed_trees)
        self._pending_use_definitions = []

    def _resolve_base_specification(self, reference):
        return self._resolver.resolve_base_specification(reference, self.franca_file)

    @v_args(inline=True)
    def fd_model(self, namespace, *elements):
        self.franca_file.namespace = namespace
        for elem in elements:
            elem.container = self.franca_file
            if isinstance(elem, DeploymentSpecification):
                self.franca_file.specifications.append(elem)
            if isinstance(elem, ServiceDeployment):
                self.franca_file.service_deployments.append(elem)
            if isinstance(elem, ComponentDeployment):
                self.franca_file.component_deployments.append(elem)
            if isinstance(elem, RealizationDeployment):
                self.franca_file.realization_deployments.append(elem)
            if isinstance(elem, TypeCollectionDeployment):
                self.franca_file.type_collection_deployments.append(elem)
            if isinstance(elem, InterfaceDeployment):
                self.franca_file.interface_deployments.append(elem)
            if isinstance(elem, DeviceDeployment):
                self.franca_file.device_deployments.append(elem)
            if isinstance(elem, AEpGroupDeployment):
                self.franca_file.aep_group_deployments.append(elem)
            if isinstance(elem, ChannelDeployment):
                self.franca_file.channel_deployments.append(elem)
            if isinstance(elem, ClusterDeployment):
                self.franca_file.cluster_deployments.append(elem)

        if len(self.franca_file.realization_deployments) != 0:
            resolve_realization_depl_members(self.franca_file, self.transformed_trees, self._resolver)

        # de-reference unresolved specifications
        for spec in self.franca_file.specifications:
            base_specs = spec.base_specifications
            # pylint: disable=consider-using-enumerate
            # enumerate will not yield any advantage here
            for i in range(len(base_specs)):
                if isinstance(base_specs[i], FullyQualifiedName):
                    base_specs[i] = self._resolve_base_specification(base_specs[i])

        for deployment in self.franca_file.type_collection_deployments:
            if isinstance(deployment.specification, FullyQualifiedName):
                deployment.specification = self._resolve_base_specification(deployment.specification)
            self._resolver.resolve_datatype_deployments(deployment, self.franca_file)
        for deployment in self.franca_file.interface_deployments:
            if isinstance(deployment.specification, FullyQualifiedName):
                deployment.specification = self._resolve_base_specification(deployment.specification)
            self._resolver.resolve_interface_deployment_elements(deployment, self.franca_file)

        for deployment in (*self.franca_file.type_collection_deployments, *self.franca_file.interface_deployments):
            self._pending_use_definitions.extend(self._resolver.resolve_use_definitions(deployment, self.franca_file))
        resolve_device_depl_extensions(self.franca_file, self.transformed_trees)
        resolve_aep_group_and_bind_ports_of_aep_depls(self.franca_file, self.transformed_trees)
        resolve_channel_depl_elements(self.franca_file, self.transformed_trees)
        resolve_cluster_channels(self.franca_file, self.transformed_trees)
        resolve_channel_membership_elements(self.franca_file, self.transformed_trees)

        for deployment in (*self.franca_file.type_collection_deployments, *self.franca_file.interface_deployments):
            self._deployment_property_applier.apply(deployment)

        return self.franca_file

    def fc_fqn(self, valid_ids):
        return self.transform_fqn(valid_ids)

    @staticmethod
    @v_args(inline=True)
    def fd_definition(element):
        return element

    @staticmethod
    @v_args(inline=True)
    def string(value):
        return str(value)

    @v_args(inline=True)
    def fc_valid_id(self, name):
        return self.transform_valid_id(name)

    @staticmethod
    @v_args(inline=True)
    def fd_overwritable_root_element(element):
        return element

    #################################################################################################################
    #########################  FD SERVICE TRANSFORMER  ##############################################################
    #################################################################################################################

    @v_args(inline=True)
    def fd_service(
        self,
        annotation,
        condition_set,
        spec: FullyQualifiedName,
        target: FullyQualifiedName,
        name: ValidIdentifier,
        *svc_depl_elements,
    ):
        svc_depl = ServiceDeployment(name=name)
        svc_depl.specification = self._resolve_base_specification(spec)
        svc_depl.annotations = annotation
        svc_depl.condition = condition_set
        svc_depl.prototype = get_referenced_component(self.transformed_trees, target, self.franca_file)
        svc_depl.target = svc_depl.prototype.component_instance
        for elem in svc_depl_elements:
            if isinstance(
                elem,
                (ProvidedPortDeployment, RequiredPortDeployment, SignalReceivePortDeployment, SignalSendPortDeployment),
            ):
                elem.target = get_referenced_port(elem.target, svc_depl.target)
                elem.container = svc_depl
                check_condition_subset(svc_depl, elem, self.franca_file.file_path)
                svc_depl.port_deployments.append(elem)
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                svc_depl.parameter_set.extend(elem[1])
        return svc_depl

    @v_args(inline=True)
    def fd_provided_port(
        self,
        annotation,
        condition_set,
        port_fqn: FullyQualifiedName,
        spec: FullyQualifiedName,
        name: ValidIdentifier,
        used_interface_depl: FullyQualifiedName,
        *provided_port_elements,
    ):
        p_port_depl = _deployment(ProvidedPortDeployment, annotations=annotation, condition=condition_set, name=name)
        p_port_depl.specification = self._resolve_base_specification(spec)
        p_port_depl.target = port_fqn
        if used_interface_depl is not None:
            # TBD: Only resolve fd_interface from imported files but NOT from current cdepl file due to no real-world case yet.
            p_port_depl.used_fd_interface = resolve_imported_element(
                used_interface_depl, self.franca_file, self.transformed_trees, ["depl"], "interface_deployments"
            )
        for elem in provided_port_elements:
            if isinstance(elem, InterfaceMappingAttribute):
                p_port_depl.attributemappings.append(elem)
            if isinstance(elem, InterfaceMappingBroadcast):
                p_port_depl.broadcastmappings.append(elem)
            if isinstance(elem, InterfaceMappingMethod):
                p_port_depl.methodmappings.append(elem)
            if isinstance(elem, EventGroupRef):
                resolve_referenced_event_groups(elem, p_port_depl.used_fd_interface, self.franca_file)
                p_port_depl.event_group_refs.append(elem)
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                p_port_depl.parameter_set.extend(elem[1])
        return p_port_depl

    @v_args(inline=True)
    def fd_required_port(
        self,
        annotation,
        condition_set,
        port_fqn: FullyQualifiedName,
        spec: FullyQualifiedName,
        name: ValidIdentifier,
        used_interface_depl: FullyQualifiedName,
        *required_port_elements,
    ):
        r_port_depl = _deployment(RequiredPortDeployment, annotations=annotation, condition=condition_set, name=name)
        r_port_depl.specification = self._resolve_base_specification(spec)
        r_port_depl.target = port_fqn
        if used_interface_depl is not None:
            # TBD: Only resolve fd_interface from imported files but NOT from current cdepl file due to no real-world case yet.
            r_port_depl.used_fd_interface = resolve_imported_element(
                used_interface_depl, self.franca_file, self.transformed_trees, ["depl"], "interface_deployments"
            )
        for elem in required_port_elements:
            if isinstance(elem, InterfaceMappingAttribute):
                r_port_depl.attributemappings.append(elem)
            if isinstance(elem, InterfaceMappingBroadcast):
                r_port_depl.broadcastmappings.append(elem)
            if isinstance(elem, EventGroupRef):
                resolve_referenced_event_groups(elem, r_port_depl.used_fd_interface, self.franca_file)
                r_port_depl.event_group_refs.append(elem)
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                r_port_depl.parameter_set.extend(elem[1])
        return r_port_depl

    @staticmethod
    @v_args(inline=True)
    def fd_port_event_group_ref(referenced_event_group: ValidIdentifier, *parameters):
        event_group_ref = EventGroupRef()
        event_group_ref.used_event_groups.append(referenced_event_group)
        for elem in parameters:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                event_group_ref.parameter_set.extend(elem[1])
        return event_group_ref

    @staticmethod
    @v_args(inline=True)
    def fd_interface_mapping_attribute(attribute, *map_attribute_elements):
        interface_map_attribute = InterfaceMappingAttribute(attribute=attribute)
        for elem in map_attribute_elements:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                interface_map_attribute.parameter_set.extend(elem[1])
        return interface_map_attribute

    @staticmethod
    @v_args(inline=True)
    def fd_interface_mapping_broadcast(broadcast, *properties):
        interface_map_broadcast = InterfaceMappingBroadcast(broadcast=broadcast)
        for elem in properties:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                interface_map_broadcast.parameter_set.extend(elem[1])
        return interface_map_broadcast

    @staticmethod
    @v_args(inline=True)
    def fd_interface_mapping_method(method, *properties):
        interface_map_method = InterfaceMappingMethod(method=method)
        for elem in properties:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                interface_map_method.parameter_set.extend(elem[1])
        return interface_map_method

    @v_args(inline=True)
    def fd_overwrite_statement(self):  # pragma: no cover
        # todo
        pass

    @v_args(inline=True)
    def fd_signal_send_port(self, annotation, condition_set, target_fqn, spec_fqn, name, overwrites, params, *elements):
        port_depl = _deployment(
            SignalSendPortDeployment,
            annotations=annotation,
            condition=condition_set,
            _deployed_type=target_fqn,
            name=name,
            parameter_overwrites=overwrites,
        )
        port_depl.specification = self._resolve_base_specification(spec_fqn)
        if params:
            port_depl.parameter_set.extend(params[1])
        for elem in elements:
            if isinstance(elem, SignalMapping):
                port_depl.signal_mappings.append(elem)
            elif isinstance(elem, PduMapping):
                port_depl.pdu_mappings.append(elem)
            elem.container = port_depl
        return port_depl

    @staticmethod
    @v_args(inline=True)
    def fd_signal_mapping(signal, *elements):
        # NOTE: signal resolution is not implemented yet
        signal_mapping = SignalMapping(signal=signal)
        for elem in elements:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                signal_mapping.parameter_set.extend(elem[1])
        return signal_mapping

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_mapping(pdu, *elements):
        # NOTE: pdu resolution is not implemented yet
        pdu_mapping = PduMapping(pdu=pdu)
        for elem in elements:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                pdu_mapping.parameter_set.extend(elem[1])
        return pdu_mapping

    @v_args(inline=True)
    def fd_signal_receive_port(
        self, annotation, condition_set, target_fqn, spec_fqn, name, overwrites, params, *elements
    ):
        port_depl = _deployment(
            SignalReceivePortDeployment,
            annotations=annotation,
            condition=condition_set,
            _deployed_type=target_fqn,
            name=name,
            parameter_overwrites=overwrites,
        )
        port_depl.specification = self._resolve_base_specification(spec_fqn)
        if params:
            port_depl.parameter_set.extend(params[1])
        for elem in elements:
            if isinstance(elem, SignalMapping):
                port_depl.signal_mappings.append(elem)
            elif isinstance(elem, PduMapping):
                port_depl.pdu_mappings.append(elem)
            elem.container = port_depl
        return port_depl

    #################################################################################################################
    #########################  FD COMPONENT TRANSFORMER  ############################################################
    #################################################################################################################

    @staticmethod
    @v_args(inline=True)
    # pylint: disable=W0613
    # NOTE: Grammar 'for component' in .cdepl file has been deprecated in Franca++. Use 'for service' instead.
    def fd_component(annotation, spec, target, name, *component_depl_elements):
        logging.error(
            f"{name}: Grammar 'for component' in .cdepl file has been deprecated in Franca++. Use 'for service' instead."
        )
        return _deployment(ComponentDeployment, name=name, annotations=annotation)

    #################################################################################################################
    #########################  FD REALIZATION TRANSFORMER  ##########################################################
    #################################################################################################################

    @staticmethod
    @v_args(inline=True)
    # pylint: disable=W0613
    def fd_realization(annotations, spec, target, depl_name, whtbox_comp, blkbox_comp, *services):
        realization_depl = RealizationDeployment(name=depl_name)
        realization_depl.annotations = annotations
        realization_depl.specification = spec
        realization_depl.target = target
        realization_depl.whitebox_component = whtbox_comp
        realization_depl.blackbox_service = blkbox_comp
        realization_depl.services = list(services)
        return realization_depl

    @v_args(inline=True)
    def valid_id(self, name):
        return self.transform_valid_id(name)

    @v_args(inline=True)
    def fi_keywords(self, keyword):
        return self.transform_keyword(keyword)

    @v_args(inline=True)
    def fc_keywords(self, keyword):
        return self.transform_keyword(keyword)

    @staticmethod
    def fd_condition_set(toks):
        return ConditionSet(conditions={tok.value.lstrip("#") for tok in toks})

    #################################################################################################################
    #########################  FD CHANNEL ###########################################################
    #################################################################################################################
    @v_args(inline=True)
    def fd_channel(self, annotation, condition_set, spec_fqn, name, fd_bus, fd_adapters_or_endpoints_fqn, params):
        channel_depl = _deployment(ChannelDeployment, annotations=annotation, condition=condition_set, name=name)
        channel_depl.specification = self._resolve_base_specification(spec_fqn)
        channel_depl.target = fd_bus
        if fd_adapters_or_endpoints_fqn:
            for fqn in fd_adapters_or_endpoints_fqn:
                if isinstance(fqn, dict):
                    if fd_adapter_fqn := fqn.get("adapter_fqn"):
                        channel_depl.adapters.append(fd_adapter_fqn)
                    if fd_endpoint_fqn := fqn.get("endpoint_fqn"):
                        channel_depl.endpoints.append(fd_endpoint_fqn)
        if isinstance(params, tuple) and params[0] == "parameter_set":
            channel_depl.parameter_set.extend(params[1])
        return channel_depl

    @staticmethod
    @v_args(inline=True)
    def fd_adapter_or_endpoint(*fd_adapters_or_endpoints_fqn):
        return fd_adapters_or_endpoints_fqn

    @staticmethod
    @v_args(inline=True)
    def fd_adapter(fd_adapter_fqn):
        return {"adapter_fqn": fd_adapter_fqn}

    @staticmethod
    @v_args(inline=True)
    def fd_endpoint(fd_endpoint_fqn):
        return {"endpoint_fqn": fd_endpoint_fqn}

    #################################################################################################################
    #########################  FD CLUSTER ###########################################################
    #################################################################################################################
    @v_args(inline=True)
    def fd_cluster(self, annotation, condition_set, spec_fqn, name, params, *channel_and_multicast_group_lists):
        cluster_depl = _deployment(ClusterDeployment, annotations=annotation, condition=condition_set, name=name)
        cluster_depl.specification = self._resolve_base_specification(spec_fqn)
        if isinstance(params, tuple) and params[0] == "parameter_set":
            cluster_depl.parameter_set.extend(params[1])
        for elem in channel_and_multicast_group_lists:
            elem: dict
            if channel_list := elem.get("channel_list"):
                cluster_depl.channel_list.extend(channel_list)
            if mac_multicast_groups := elem.get("mac_multicast_groups"):
                for mac_multicast_group in mac_multicast_groups:
                    mac_multicast_group.container = cluster_depl
                    check_condition_subset(cluster_depl, mac_multicast_group, self.franca_file.file_path)
                    cluster_depl.mac_multicast_groups.append(mac_multicast_group)
        return cluster_depl

    @staticmethod
    @v_args(inline=True)
    def fd_channel_list(*channel_list):
        return {"channel_list": list(channel_list)}

    @staticmethod
    @v_args(inline=True)
    def fd_mac_multicast_groups(*mac_multicast_groups):
        return {"mac_multicast_groups": list(mac_multicast_groups)}

    @staticmethod
    @v_args(inline=True)
    def fd_mac_multicast_group(condition_set, name, address):
        return MacMulticastGroup(condition=condition_set, name=name, address=address.value.strip("'\""))

    #################################################################################################################
    #########################  FD APPLICATION_ENDPOINT GROUP ###########################################################
    #################################################################################################################
    @v_args(inline=True)
    def fd_aep_group(self, annotation, spec_fqn, name, params):
        aep_group_depl = _deployment(AEpGroupDeployment, annotations=annotation, name=name)
        aep_group_depl.specification = self._resolve_base_specification(spec_fqn)
        if isinstance(params, tuple) and params[0] == "parameter_set":
            aep_group_depl.parameter_set.extend(params[1])
        return aep_group_depl

    #################################################################################################################
    #########################  FD DEVICE TRANSFORMER ###########################################################
    #################################################################################################################

    @v_args(inline=True)
    def fd_device(
        self, annotations, condition_set, spec, target, depl_name, base_depl, extensions, params, *adapter_depls
    ):
        device_depl = _deployment(DeviceDeployment, annotations=annotations, condition=condition_set, name=depl_name)
        device_depl.specification = self._resolve_base_specification(spec)
        device_depl.target = resolve_imported_element(
            target, self.franca_file, self.transformed_trees, ["fcdl"], "devices", True
        )
        if extensions is not None:
            device_depl.partitions = extensions
        if isinstance(params, tuple) and params[0] == "parameter_set":
            device_depl.parameter_set.extend(params[1])
        if base_depl:
            device_depl.extends = base_depl
        for adapter_depl in adapter_depls:
            resolve_adapter_depl_target(adapter_depl, device_depl.target)
            adapter_depl.container = device_depl
            check_condition_subset(device_depl, adapter_depl, self.franca_file.file_path)
            device_depl.adapter_deployments.append(adapter_depl)

        return device_depl

    @staticmethod
    @v_args(inline=True)
    def fd_device_extensions(*extensions):
        return list(extensions)

    @v_args(inline=True)
    def fd_com_adapter(
        self, annotations, condition_set, target, spec_fqn, depl_name, overwrites, params, com_elements, *nw_endpoints
    ):
        com_adapter_depl = _deployment(
            AdapterDeployment, annotations=annotations, condition=condition_set, name=depl_name
        )
        com_adapter_depl.specification = self._resolve_base_specification(spec_fqn)
        com_adapter_depl.target = target
        com_adapter_depl.parameter_overwrites = overwrites
        if isinstance(params, tuple) and params[0] == "parameter_set":
            com_adapter_depl.parameter_set.extend(params[1])
        for nw_ep in nw_endpoints:
            nw_ep.container = com_adapter_depl
            check_condition_subset(com_adapter_depl, nw_ep, self.franca_file.file_path)
            com_adapter_depl.network_endpoints.append(nw_ep)
            if hasattr(nw_ep, "unresolved_aep"):
                for aep in nw_ep.unresolved_aep:
                    aep.specification = com_adapter_depl.specification
                del nw_ep.unresolved_aep
        if com_elements:
            for elem in com_elements:
                if isinstance(elem, ChannelMembership):
                    elem.container = com_adapter_depl
                    com_adapter_depl.channel_membership = elem
                if isinstance(elem, BindPortDeployment):
                    check_condition_subset(com_adapter_depl, elem, self.franca_file.file_path)
                    com_adapter_depl.bindings.append(elem)
        return com_adapter_depl

    @staticmethod
    @v_args(inline=True)
    def fd_com_elements(*elements):
        return elements

    @v_args(inline=True)
    def fd_network_endpoint(self, annotation, condition_set, endpoint_type, name, overwrite, params, *app_endpoints):
        nwep_depl = _deployment(NetworkEndpointDeployment, annotations=annotation, condition=condition_set, name=name)
        if endpoint_type is not None:
            nwep_depl.type = NwEpType(endpoint_type)
        nwep_depl.parameter_overwrites = overwrite  # todo
        if isinstance(params, tuple) and params[0] == "parameter_set":
            nwep_depl.parameter_set.extend(params[1])
        for aep_depl in app_endpoints:
            aep_depl.container = nwep_depl
            check_condition_subset(nwep_depl, aep_depl, self.franca_file.file_path)
            nwep_depl.application_endpoints.append(aep_depl)
            if aep_depl.specification is None:
                # NOTE: inherit the spec from the adapter_depl if not specified
                if hasattr(nwep_depl, "unresolved_aep"):
                    nwep_depl.unresolved_aep.append(aep_depl)
                else:
                    nwep_depl.unresolved_aep = [aep_depl]
        return nwep_depl

    @v_args(inline=True)
    def fd_application_endpoint(
        self, annotation, condition_set, endpoint_type, name, spec_fqn, overwrite, params, aep_group_fqn, *bind_ports
    ):
        aep_depl = _deployment(
            ApplicationEndpointDeployment, name=name, annotations=annotation, condition=condition_set
        )
        aep_depl.type = AEpType(endpoint_type) if endpoint_type else None
        if spec_fqn is not None:
            aep_depl.specification = self._resolve_base_specification(spec_fqn)
        aep_depl.parameter_overwrites = overwrite  # todo
        aep_depl.aep_group = aep_group_fqn
        if isinstance(params, tuple) and params[0] == "parameter_set":
            aep_depl.parameter_set.extend(params[1])
        for bind_port in bind_ports:
            check_condition_subset(aep_depl, bind_port, self.franca_file.file_path)
            aep_depl.bindings.append(bind_port)
        return aep_depl

    @staticmethod
    @v_args(inline=True)
    def fd_bind_port(annotation, condition_set, port, triggerings_or_event_group, params):
        bind_port = _deployment(BindPortDeployment, annotations=annotation, condition=condition_set)
        bind_port.port = port
        if isinstance(triggerings_or_event_group, dict):
            if "bind_port_event_group" in triggerings_or_event_group:
                bind_port.event_group = triggerings_or_event_group["bind_port_event_group"]
            elif "fd_bind_port_triggerings" in triggerings_or_event_group:
                bind_port.triggerings.extend(triggerings_or_event_group["fd_bind_port_triggerings"])
        if isinstance(params, tuple) and params[0] == "parameter_set":
            bind_port.parameter_set.extend(params[1])
        return bind_port

    @staticmethod
    @v_args(inline=True)
    def fd_bind_port_triggerings(*triggering_fqns: FullyQualifiedName):
        return {"fd_bind_port_triggerings": list(triggering_fqns)}

    @staticmethod
    @v_args(inline=True)
    def fd_bind_port_event_group(event_group_fqn: FullyQualifiedName):
        return {"bind_port_event_group": event_group_fqn}

    @staticmethod
    @v_args(inline=True)
    def fd_response_error(*signal_refs):
        # NOTE: The relevant content is not implemented due to no real-world cases
        return ResponseError(signal_refs=list(signal_refs))  # pragma: no cover

    @v_args(inline=True)
    def fd_channel_membership(
        self, cluster: FullyQualifiedName, default_channel: FullyQualifiedName, params, *channel_members
    ):
        channel_membership = ChannelMembership(cluster=cluster, default_channel=default_channel)
        if isinstance(params, tuple) and params[0] == "parameter_set":
            channel_membership.parameter_set.extend(params[1])
        for elem in channel_members:
            elem.container = channel_membership
            check_condition_subset(channel_membership, elem, self.franca_file.file_path)
            channel_membership.memberships.append(elem)
        return channel_membership

    @staticmethod
    @v_args(inline=True)
    def fd_channel_member(condition_set, channel, priority, params):
        channel_member = _deployment(
            ChannelMember, channel=channel, condition=condition_set, priority=int(priority.value, 0)
        )
        if isinstance(params, tuple) and params[0] == "parameter_set":
            channel_member.parameter_set.extend(params[1])
        return channel_member

    #################################################################################################################
    #########################  FD PARTIAL NETWORK SET TRANSFORMER  ##############################################################
    #################################################################################################################
    @v_args(inline=True)
    def fd_partial_network_set(self, annotation, condition_set, name, *abstract_partial_network):
        partial_network_set = PartialNetworkDeploymentSet(
            name=name,
            annotations=annotation,
            condition=condition_set,
            members=list(abstract_partial_network),
        )
        partial_network_set.container = self.franca_file
        self.franca_file.partial_network_sets.append(partial_network_set)
        return partial_network_set

    @staticmethod
    @v_args(inline=True)
    def fd_abstract_partial_network(elem):
        return elem

    @staticmethod
    @v_args(inline=True)
    def fd_partial_network_basic(annotation, name, value):
        partial_network_basic = PartialNetworkBasicDeployment(
            name=name,
            annotations=annotation,
            value=int(value.value, 0) if value is not None else None,
        )
        return partial_network_basic

    @staticmethod
    @v_args(inline=True)
    def fd_partial_network_functional(annotation, name, value):
        partial_network_functional = PartialNetworkFunctionalDeployment(
            name=name,
            annotations=annotation,
            value=int(value.value, 0) if value is not None else None,
        )
        return partial_network_functional

    @staticmethod
    @v_args(inline=True)
    def fd_partial_network_ref(annotation, condition_set, name):
        partial_network_ref = PartialNetworkDeploymentRef(
            # TBD: the 'name' should be resolved as a partial_network for full implementation of partial network
            name=name,
            annotations=annotation,
            condition=condition_set,
        )
        return partial_network_ref

    @v_args(inline=True)
    def fd_active_partial_network_set(
        self, annotation, condition_set, partial_network_set_fqn, *fd_partial_network_ref
    ):
        active_partial_network_set = ActivePartialNetworkDeploymentSet(
            annotations=annotation,
            condition=condition_set,
            partial_network_refs=list(fd_partial_network_ref),
            # assume partial_network_set is defined in particular files
            partial_network_set=resolve_imported_element(
                partial_network_set_fqn,
                self.franca_file,
                self.transformed_trees,
                ["cdepl"],
                "partial_network_sets",
                True,
            ),
        )
        for ref in active_partial_network_set.partial_network_refs:
            check_condition_subset(active_partial_network_set, ref, self.franca_file.file_path)
        return active_partial_network_set

    @staticmethod
    @v_args(inline=True)
    def fd_activations(*fd_active_partial_network_set):
        activations = []
        for elem in fd_active_partial_network_set:
            if isinstance(elem, ActivePartialNetworkDeploymentSet):
                activations.append(elem)
        return activations
