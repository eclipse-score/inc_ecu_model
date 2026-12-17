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

from lark import lexer, v_args

from score.ecu_model.common.version import Version
from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.parsers.franca_parser.model.fcdl.components import (
    AssemblyConnector,
    Component,
    ComponentType,
    Prototype,
)
from score.parsers.franca_parser.model.fcdl.delegate import Delegate
from score.parsers.franca_parser.model.fcdl.device import (
    ECU,
    ComAdapter,
    DaisyChain,
    Switch,
    SwitchPort,
)
from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.fcdl.ports import (
    FCPort,
    FCPortCardinality,
    FCPortType,
    FCSignalPort,
    FCSignalPortType,
    FCSignalSubselect,
)
from score.parsers.franca_parser.model.fcdl.realization import Realization
from score.parsers.franca_parser.model.franca_file import ConditionSet
from score.parsers.franca_parser.transformer.franca_file_transformer import FrancaFileTransformer
from score.parsers.franca_parser.transformer.helpers.condition_check import check_condition_subset
from score.parsers.franca_parser.transformer.helpers.fcdl_helpers import (
    get_referenced_interface,
    get_referenced_interface_element,
    resolve_assemblies,
    resolve_component_extension,
    resolve_delegate_ports,
    resolve_local_ecu_elements,
    resolve_prototypes,
    resolve_realization_targets,
    resolve_wired_to_adapter_of_switch_port,
)
from score.parsers.franca_parser.transformer.helpers.resolver_by_fqn import resolve_imported_element_by_fqn
from score.parsers.franca_parser.transformer.helpers.util_helpers import (
    collect_extended_fields,
    resolve_pdu_reference_from_source_list,
)


def assign_component(single_elem: Component, fcdl_tranformer: FrancaFileTransformer):
    single_elem.container = fcdl_tranformer.franca_file
    if isinstance(single_elem.extends, QualifiedName):
        fcdl_tranformer.unresolved_component_extensions.append(single_elem)
    fcdl_tranformer.franca_file.components.append(single_elem)


def resolve_referenced_elements(fcdl_tranformer: FrancaFileTransformer):
    if len(fcdl_tranformer.unresolved_prototypes) != 0:
        resolve_prototypes(
            fcdl_tranformer.unresolved_prototypes, fcdl_tranformer.franca_file, fcdl_tranformer.transformed_trees
        )

    if len(fcdl_tranformer.unresolved_assemblies) != 0:
        resolve_assemblies(fcdl_tranformer.unresolved_assemblies)

    if len(fcdl_tranformer.unresolved_component_extensions) != 0:
        resolve_component_extension(
            fcdl_tranformer.unresolved_component_extensions,
            fcdl_tranformer.franca_file,
            fcdl_tranformer.transformed_trees,
        )

    for component_with_unresolved_delegates in fcdl_tranformer.unresolved_delegates:
        if isinstance(component_with_unresolved_delegates, Component):
            resolve_delegate_ports(component_with_unresolved_delegates)

    if len(fcdl_tranformer.unresolved_ecu_elements) != 0:
        resolve_local_ecu_elements(fcdl_tranformer.franca_file, fcdl_tranformer.unresolved_ecu_elements)

    if len(fcdl_tranformer.unresolved_realization_targets) != 0:
        resolve_realization_targets(
            fcdl_tranformer.unresolved_realization_targets,
            fcdl_tranformer.franca_file,
            fcdl_tranformer.transformed_trees,
        )

    fcdl_tranformer.unresolved_ecu_elements = []
    fcdl_tranformer.unresolved_delegates = []
    fcdl_tranformer.unresolved_component_extensions = []
    fcdl_tranformer.unresolved_prototypes = []
    fcdl_tranformer.unresolved_assemblies = []
    fcdl_tranformer.unresolved_realization_targets = []


def set_type_of_component(component_type: dict, component: Component):
    if "root_type" in component_type:
        component.type = ComponentType.ROOT
    if "device_type" in component_type:
        component.type = ComponentType.DEVICE
    if "service_type" in component_type:
        component.type = ComponentType.SERVICE
    if "abstract_type" in component_type:
        component.type = ComponentType.ABSTRACT
    if "singleton_type" in component_type:
        component.type = ComponentType.SINGLETON


@dataclass
class FCDLTransformer(FrancaFileTransformer):
    franca_file: FCDLFile = field(default_factory=FCDLFile)

    @v_args(inline=True)
    def fc_model(self, *franca_file_elements):
        for elem in franca_file_elements:
            if isinstance(elem, QualifiedName):
                self.franca_file.namespace = elem
            if isinstance(elem, list):
                for single_elem in elem:
                    if isinstance(single_elem, Component):
                        assign_component(single_elem, self)
                    if isinstance(single_elem, dict) and "devices" in single_elem:
                        single_elem["devices"].container = self.franca_file
                        self.franca_file.devices.append(single_elem["devices"])
                    if isinstance(single_elem, Realization):
                        single_elem.container = self.franca_file
                        self.franca_file.realizations.append(single_elem)

        resolve_referenced_elements(self)

        for component in self.franca_file.components:
            if hasattr(component, "ports"):
                component.ports = collect_extended_fields(component, ["ports"])["ports"]

        return self.franca_file

    def fi_fqn(self, valid_ids):
        return self.transform_fqn(valid_ids)

    def fc_fqn(self, valid_ids):
        return self.transform_fqn(valid_ids)

    @v_args(inline=True)
    def fc_valid_id(self, name):
        return self.transform_valid_id(name)

    @v_args(inline=True)
    def f_valid_id(self, name):
        return self.transform_valid_id(name)

    @staticmethod
    @v_args(inline=True)
    def f_version(major, minor):
        return Version(major=int(major.value), minor=int(minor.value))

    @staticmethod
    @v_args(inline=True)
    def fc_version_spec(major):
        return Version(major=int(major.value))

    @staticmethod
    @v_args(inline=True)
    def fc_model_elements(*model_elements):
        return list(model_elements)

    @staticmethod
    def fc_annotation_block(toks):
        pass

    @staticmethod
    @v_args(inline=True)
    def fc_annotation(*elements):
        pass

    @staticmethod
    @v_args(inline=True)
    def fc_builtin_annotation_type(value):
        pass

    @staticmethod
    @v_args(inline=True)
    def fc_tag_ref(tag):
        pass

    @staticmethod
    @v_args(inline=True)
    def fc_tag_decl(*elements):
        pass

    @staticmethod
    @v_args(inline=True)
    def fc_tags_declaration(*elements):
        pass

    @staticmethod
    @v_args(inline=True)
    def fc_predefined_type(value):
        pass

    @v_args(inline=True)
    def fc_component(self, *component_elements):
        component = Component(name=None)
        for elem in component_elements:
            if isinstance(elem, ConditionSet):
                component.condition = elem
            if isinstance(elem, Identifier):
                component.name = elem
            if isinstance(elem, QualifiedName):
                component.extends = elem
            if isinstance(elem, Version):
                component.version = elem
            if isinstance(elem, (FCPort, FCSignalPort)):
                elem.container = component
                check_condition_subset(component, elem, self.franca_file.file_path)
                component.ports.append(elem)
            if isinstance(elem, Prototype):
                if elem.name is None:
                    elem.name = elem.component_instance.names[-1]
                elem.container = component
                check_condition_subset(component, elem, self.franca_file.file_path)
                component.prototypes.append(elem)
            if isinstance(elem, AssemblyConnector):
                check_condition_subset(component, elem, self.franca_file.file_path)
                component.assemblies.append(elem)
                self.unresolved_assemblies.append(component)
            if isinstance(elem, Delegate):
                check_condition_subset(component, elem, self.franca_file.file_path)
                component.delegates.append(elem)
                self.unresolved_delegates.append(component)
            if isinstance(elem, dict):
                set_type_of_component(elem, component)
        return component

    @staticmethod
    def root(value):
        return {"root_type": value}

    @staticmethod
    def device(value):
        return {"device_type": value}

    @staticmethod
    def service(value):
        return {"service_type": value}

    @staticmethod
    def abstract(value):
        return {"abstract_type": value}

    @staticmethod
    def singleton(value):
        return {"singleton_type": value}

    @staticmethod
    @v_args(inline=True)
    def fc_component_element(component_element):
        return component_element

    @v_args(inline=True)
    def fc_required_port(self, *Rport_element):
        r_port = FCPort(name=None, type=FCPortType.REQUIRES)
        for elem in Rport_element:
            if isinstance(elem, ConditionSet):
                r_port.condition = elem
            if isinstance(elem, Identifier):
                r_port.name = elem
            if isinstance(elem, Version):
                r_port.version = elem
            if isinstance(elem, QualifiedName):
                r_port.interface = get_referenced_interface(elem, self.franca_file, self.transformed_trees)
            if isinstance(elem, dict):
                if "cardinality" in elem:
                    r_port.cardinality = FCPortCardinality.OPTIONAL
                if "fully" in elem:
                    r_port.fully_ = True
                if "internal" in elem:
                    r_port.internal_ = True
            if isinstance(elem, tuple):
                for sub in elem:
                    if sub[0] == "include":
                        sub_select_item = get_referenced_interface_element(r_port.interface, sub[1])
                        r_port.sub_selections_include.append(sub_select_item)
                    if sub[0] == "exclude":
                        sub_select_item = get_referenced_interface_element(r_port.interface, sub[1])
                        r_port.sub_selections_exclude.append(sub_select_item)
                    if sub[0] == "unsupported":
                        sub_select_item = get_referenced_interface_element(r_port.interface, sub[1])
                        r_port.sub_selections_unsupported.append(sub_select_item)
        return r_port

    @v_args(inline=True)
    def fc_provided_port(self, *Pport_element):
        p_port = FCPort(name=None, type=FCPortType.PROVIDES)
        for elem in Pport_element:
            if isinstance(elem, ConditionSet):
                p_port.condition = elem
            if isinstance(elem, Identifier):
                p_port.name = elem
            if isinstance(elem, Version):
                p_port.version = elem
            if isinstance(elem, QualifiedName):
                p_port.interface = get_referenced_interface(elem, self.franca_file, self.transformed_trees)
            if isinstance(elem, dict):
                if "fully" in elem:
                    p_port.fully_ = True
                if "internal" in elem:
                    p_port.internal_ = True
            if isinstance(elem, tuple):
                for sub in elem:
                    if sub[0] == "include":
                        sub_select_item = get_referenced_interface_element(p_port.interface, sub[1])
                        p_port.sub_selections_include.append(sub_select_item)
                    if sub[0] == "exclude":
                        sub_select_item = get_referenced_interface_element(p_port.interface, sub[1])
                        p_port.sub_selections_exclude.append(sub_select_item)
                    if sub[0] == "unsupported":
                        sub_select_item = get_referenced_interface_element(p_port.interface, sub[1])
                        p_port.sub_selections_unsupported.append(sub_select_item)
        return p_port

    @staticmethod
    @v_args(inline=True)
    def interface_id(*ids):
        return QualifiedName(tuple(Identifier(identifier.value) for identifier in ids))

    @staticmethod
    @v_args(inline=True)
    def referenced_id(*ids):
        return QualifiedName(tuple(Identifier(identifier.value) for identifier in ids))

    @staticmethod
    @v_args(inline=True)
    def fc_subselect(*subselect):
        return subselect

    @staticmethod
    @v_args(inline=True)
    def include_subselect(subselect_element):
        return "include", subselect_element

    @staticmethod
    @v_args(inline=True)
    def exclude_subselect(subselect_element):
        return "exclude", subselect_element

    @staticmethod
    @v_args(inline=True)
    def unsupported_subselect(subselect_element):
        return "unsupported", subselect_element

    @staticmethod
    @v_args(inline=True)
    def subselect_element(sub_element):
        return sub_element

    @staticmethod
    @v_args(inline=True)
    def subselect_attribute(attribute):
        return {"attribute": attribute}

    @staticmethod
    @v_args(inline=True)
    def subselect_method(method):
        return {"method": method}

    @staticmethod
    @v_args(inline=True)
    def subselect_broadcast(broadcast):
        return {"broadcast": broadcast}

    @staticmethod
    def cardinality(value):
        return {"cardinality": value}

    @staticmethod
    def fully(value):
        return {"fully": value}

    @staticmethod
    def internal(value):
        return {"internal": True}

    @v_args(inline=True)
    def fc_prototype(self, *prototype_elements):
        prototype = Prototype(name=None)
        for elem in prototype_elements:
            if isinstance(elem, ConditionSet):
                prototype.condition = elem
            if isinstance(elem, Identifier):
                prototype.name = elem
            if isinstance(elem, QualifiedName):
                prototype.component_instance = elem
                self.unresolved_prototypes.append(prototype)
        return prototype

    @staticmethod
    @v_args(inline=True)
    def fc_assembly_connector(*connector_elements):
        connector = AssemblyConnector(interface=False)
        for elem in connector_elements:
            if isinstance(elem, ConditionSet):
                connector.condition = elem
            if isinstance(elem, dict) and "interface_port" in elem:
                source, dest = elem["interface_port"]
                connector.source = source
                connector.destination = dest
        return connector

    @staticmethod
    @v_args(inline=True)
    def fc_connecting_interface_port(source_port, destination_port):
        return {"interface_port": (source_port, destination_port)}

    @staticmethod
    @v_args(inline=True)
    def fc_source_comp(*source_values):
        return QualifiedName(tuple(Identifier(value.value) for value in source_values))

    @staticmethod
    @v_args(inline=True)
    def fc_target_comp(*target_values):
        return QualifiedName(tuple(Identifier(value.value) for value in target_values))

    @staticmethod
    @v_args(inline=True)
    def port_kind(value):
        return {"port_type": value[0]}

    @staticmethod
    def port_required(value):
        return ("required", value)

    @staticmethod
    def port_provided(value):
        return ("provided", value)

    @staticmethod
    @v_args(inline=True)
    def fc_delegate_connector(*delegate_elements):
        delegate = Delegate(port_type=None)
        for elem in delegate_elements:
            if isinstance(elem, ConditionSet):
                delegate.condition = elem
            if isinstance(elem, dict):
                if "port_type" in elem:
                    delegate.port_type = elem["port_type"]
                if "delegate_from" in elem:
                    delegate.source_port = elem["delegate_from"]
                if "delegate_to" in elem:
                    delegate.destination_port = elem["delegate_to"]
        return delegate

    @staticmethod
    @v_args(inline=True)
    def fc_outer(value):
        return {"delegate_from": value}

    @staticmethod
    @v_args(inline=True)
    def fc_inner(*values):
        delegate_to = QualifiedName(tuple(Identifier(val.value) for val in values))
        return {"delegate_to": delegate_to}

    @v_args(inline=True)
    def fc_ecu(self, *ecu_elements):
        ecu = ECU(name=None)
        for elem in ecu_elements:
            if isinstance(elem, ConditionSet):
                ecu.condition = elem
            if isinstance(elem, Identifier):
                ecu.name = elem
            if isinstance(elem, dict):
                if "adapter" in elem:
                    elem["adapter"].container = ecu
                    check_condition_subset(ecu, elem["adapter"], self.franca_file.file_path)
                    ecu.adapters.append(elem["adapter"])
                if "devices" in elem:
                    elem["devices"].container = ecu
                    if isinstance(elem["devices"], ECU):
                        check_condition_subset(ecu, elem["devices"], self.franca_file.file_path)
                    if isinstance(elem["devices"], Switch):
                        resolve_wired_to_adapter_of_switch_port(elem["devices"], ecu)
                    ecu.devices.append(elem["devices"])
        return {"devices": ecu}

    @staticmethod
    @v_args(inline=True)
    def fc_ecu_element(ecu_element):
        return ecu_element

    @staticmethod
    @v_args(inline=True)
    def fc_com_adapter(*com_adapter_elements):
        adapter = ComAdapter(name=None)
        for elem in com_adapter_elements:
            if isinstance(elem, ConditionSet):
                adapter.condition = elem
            if isinstance(elem, Identifier):
                adapter.name = elem
            if isinstance(elem, lexer.Token) and elem.type == "PRIVATE":
                adapter.private_ = True
            if isinstance(elem, dict):
                if "parent_adapter" in elem:
                    adapter.parent = elem["parent_adapter"]
                if "wired_to_adapter" in elem:
                    adapter.wired_to = elem["wired_to_adapter"]
        return {"adapter": adapter}

    @v_args(inline=True)
    def fc_parent(self, return_value):
        if isinstance(return_value, QualifiedName):
            ref_adapter = {"parent_adapter": return_value}
            self.unresolved_ecu_elements.append(ref_adapter)
            return ref_adapter
        return None

    @v_args(inline=True)
    def fc_wired_to(self, return_value):
        if isinstance(return_value, QualifiedName) and isinstance(return_value, QualifiedName):
            ref_adapter = {"wired_to_adapter": return_value}
            self.unresolved_ecu_elements.append(ref_adapter)
            return ref_adapter
        return None

    @staticmethod
    @v_args(inline=True)
    def fc_switch_port(*switch_port_elements):
        switch_port = SwitchPort(name=None)
        for elem in switch_port_elements:
            if isinstance(elem, ConditionSet):
                switch_port.condition = elem
            if isinstance(elem, Identifier):
                switch_port.name = elem
            if isinstance(elem, dict) and "wired_to_adapter" in elem:
                switch_port.wired_to = elem["wired_to_adapter"]
        return {"switch_port": switch_port}

    @v_args(inline=True)
    def fc_switch(self, *switch_elements):
        switch = Switch(name=None)
        for elem in switch_elements:
            if isinstance(elem, Identifier):
                switch.name = elem
            if isinstance(elem, dict) and "switch_port" in elem:
                elem["switch_port"].container = switch
                check_condition_subset(switch, elem["switch_port"], self.franca_file.file_path)
                switch.switch_ports.append(elem["switch_port"])
        return {"devices": switch}

    @v_args(inline=True)
    def fc_daisy_chain(self, *daisy_chain_elements):
        daisy_chain = DaisyChain(name=None)
        for elem in daisy_chain_elements:
            if isinstance(elem, Identifier):
                daisy_chain.name = elem
            if isinstance(elem, dict) and "switch_port" in elem:
                elem["switch_port"].container = daisy_chain
                check_condition_subset(daisy_chain, elem["switch_port"], self.franca_file.file_path)
                daisy_chain.switch_ports.append(elem["switch_port"])
        return {"devices": daisy_chain}

    @v_args(inline=True)
    def fc_realization(self, *realization_elements):
        realization = Realization(name=None)
        for elem in realization_elements:
            if isinstance(elem, ConditionSet):
                realization.condition = elem
            if isinstance(elem, Identifier):
                realization.name = elem
            if isinstance(elem, Version):
                realization.version = elem
            if isinstance(elem, QualifiedName):
                realization.target = elem
                self.unresolved_realization_targets.append(realization)
            if isinstance(elem, Prototype):
                if elem.name is None:
                    elem.name = elem.component_instance.names[-1]
                elem.container = realization
                check_condition_subset(realization, elem, self.franca_file.file_path)
                realization.prototypes.append(elem)
            if isinstance(elem, Delegate):
                check_condition_subset(realization, elem, self.franca_file.file_path)
                realization.delegates.append(elem)
                self.unresolved_delegates.append(realization)
        return realization

    @staticmethod
    @v_args(inline=True)
    def fc_realization_element(realization_element):
        return realization_element

    @v_args(inline=True)
    def fc_signal_port(self, *signal_port_element):
        signal_port = FCSignalPort(name=None)
        for elem in signal_port_element:
            if isinstance(elem, ConditionSet):
                signal_port.condition = elem
            elif isinstance(elem, Identifier):
                signal_port.name = elem
            elif isinstance(elem, QualifiedName):
                signal_port.frame = elem
            elif isinstance(elem, lexer.Token):
                if elem.type == "SIGNAL_PORT_TYPE":
                    signal_port.type = FCSignalPortType(elem.value)
                elif elem.type == "FRAME":
                    signal_port.is_frame = True
            elif isinstance(elem, dict) and "internal" in elem:
                signal_port.internal_ = True
            elif isinstance(elem, FCSignalSubselect):
                signal_port.sub_selections.append(elem)
        if len(signal_port.sub_selections) == 0:
            signal_port.fully_ = True
        signal_port.frame = resolve_imported_element_by_fqn(
            signal_port.frame, self.franca_file, self.transformed_trees, ["fsdl"], "frames", strict=True
        )
        for sub_selection in signal_port.sub_selections:
            resolve_pdu_reference_from_source_list(sub_selection, "pdu", signal_port.frame, "pdurefs", "pdu")
            resolve_pdu_reference_from_source_list(sub_selection, "signals", sub_selection.pdu, "signalrefs", "signal")
        return signal_port

    @staticmethod
    @v_args(inline=True)
    def fc_signal_subselect(*signal_subselect_element):
        signal_subselect = FCSignalSubselect(pdu=None)
        for elem in signal_subselect_element:
            if isinstance(elem, QualifiedName):
                signal_subselect.pdu = elem
            elif isinstance(elem, dict):
                signal_subselect.signals = elem["signals"]
        if len(signal_subselect.signals) == 0:
            signal_subselect.fully = True
        return signal_subselect

    @staticmethod
    @v_args(inline=True)
    def signal_fqn_list(*signal_fqn_list):
        return {"signals": list(signal_fqn_list)}

    def fs_fqn(self, valid_ids):
        return self.transform_fqn(valid_ids)

    @v_args(inline=True)
    def fs_valid_id(self, name):
        return self.transform_valid_id(name)

    @staticmethod
    def fc_condition_set(toks):
        return ConditionSet(conditions={tok.value.lstrip("#") for tok in toks})
