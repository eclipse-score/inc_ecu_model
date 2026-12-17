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
from pathlib import Path

from lark import v_args

from score.ecu_model.data_types.identifier import (
    Identifier as ValidIdentifier,
)
from score.ecu_model.data_types.identifier import (
    QualifiedName as FullyQualifiedName,
)
from score.parsers.franca_parser.model.cdepl.device_deployment import (
    AEpGroupDeployment,
    ChannelDeployment,
    ClusterDeployment,
    DeviceDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.bus_deployment import BusDeployment
from score.parsers.franca_parser.model.cdepl.pdu.frame_deployment import (
    FrameDeployment,
    FrameNestedDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.pdu_cdepl_file import PduCdeplFile
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    AbstractPduTimingDeployment,
    PduDeployment,
    PduMultiplexDeployment,
    PduNestedDeployment,
    PduSecuredDeployment,
    PduTimingCyclicDeployment,
    PduTimingEventDeployment,
    PduTimingRequestDeployment,
    PduTriggeringDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import (
    SignalDeployment,
    SignalNestedDeployment,
)
from score.parsers.franca_parser.model.cdepl.service_deployment import (
    ServiceDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import DeploymentSpecification
from score.parsers.franca_parser.transformer.cdepl_transformer import CDEPLTransformer, _deployment
from score.parsers.franca_parser.transformer.fsdl_transformer import FSDLTransformer
from score.parsers.franca_parser.transformer.helpers.cdepl_helpers import (
    resolve_aep_group_and_bind_ports_of_aep_depls,
    resolve_channel_depl_elements,
    resolve_channel_membership_elements,
    resolve_cluster_channels,
    resolve_device_depl_extensions,
)
from score.parsers.franca_parser.transformer.helpers.fdepl_helpers import (
    get_referenced_spec,
)
from score.parsers.franca_parser.transformer.helpers.resolver_by_fqn import resolve_imported_element_by_fqn
from score.parsers.franca_parser.transformer.helpers.util_helpers import (
    get_fqn_with_self_name,
)


# pylint: disable=R0901,R0912,R0904
@dataclass
class PduCdeplTransformer(CDEPLTransformer, FSDLTransformer):
    franca_file: PduCdeplFile = field(default_factory=lambda: PduCdeplFile(file_path=Path(), namespace=None))

    @v_args(inline=True)
    def pdu_fd_model(self, namespace, *elements):
        self.franca_file.namespace = namespace
        for elem in elements:
            elem.container = self.franca_file
            # legacy cdepl
            if isinstance(elem, DeploymentSpecification):
                self.franca_file.specifications.append(elem)
            if isinstance(elem, ServiceDeployment):
                self.franca_file.service_deployments.append(elem)
            if isinstance(elem, DeviceDeployment):
                self.franca_file.device_deployments.append(elem)
            if isinstance(elem, AEpGroupDeployment):
                self.franca_file.aep_group_deployments.append(elem)
            if isinstance(elem, ChannelDeployment):
                self.franca_file.channel_deployments.append(elem)
            if isinstance(elem, ClusterDeployment):
                self.franca_file.cluster_deployments.append(elem)

            # pdu specific deployment
            if isinstance(elem, SignalDeployment):
                self.franca_file.signal_deployments[get_fqn_with_self_name(elem)] = elem
            if isinstance(elem, PduDeployment):
                self.franca_file.pdu_deployments[get_fqn_with_self_name(elem)] = elem
            if isinstance(elem, PduMultiplexDeployment):
                self.franca_file.pdu_multiplex_deployments[get_fqn_with_self_name(elem)] = elem
            if isinstance(elem, PduSecuredDeployment):
                self.franca_file.pdu_secured_deployments[get_fqn_with_self_name(elem)] = elem
            if isinstance(elem, PduTriggeringDeployment):
                self.franca_file.pdu_triggering_deployments[get_fqn_with_self_name(elem)] = elem
            if isinstance(elem, FrameDeployment):
                self.franca_file.frame_deployments[get_fqn_with_self_name(elem)] = elem
            if isinstance(elem, BusDeployment):
                self.franca_file.bus_deployments[get_fqn_with_self_name(elem)] = elem

        # de-reference unresolved specifications
        for spec in self.franca_file.specifications:
            base_specs = spec.base_specifications
            # pylint: disable=consider-using-enumerate
            # enumerate will not yield any advantage here
            for i in range(len(base_specs)):
                if isinstance(base_specs[i], FullyQualifiedName):
                    base_specs[i] = get_referenced_spec(self.transformed_trees, base_specs[i], self.franca_file)

        resolve_device_depl_extensions(self.franca_file, self.transformed_trees)
        resolve_aep_group_and_bind_ports_of_aep_depls(self.franca_file, self.transformed_trees)
        self.unresolved_pdu_cdepl_elements.update(
            resolve_channel_depl_elements(self.franca_file, self.transformed_trees)
        )
        self.unresolved_pdu_cdepl_elements.update(resolve_cluster_channels(self.franca_file, self.transformed_trees))
        self.unresolved_pdu_cdepl_elements.update(
            resolve_channel_membership_elements(self.franca_file, self.transformed_trees)
        )

        self._local_resolve_referenced_elements()

        return self.franca_file

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_definition(element):
        return element

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_related_root_element(element):
        return element

    @v_args(inline=True)
    def fd_signal(
        self,
        annotation,
        spec: FullyQualifiedName,
        target: FullyQualifiedName,
        name: ValidIdentifier,
        overwrite,
        parameters,
        activations,
    ):
        signal_depl = SignalDeployment(name=name)
        signal_depl.annotations = annotation
        self.resolve_element_for_types(
            signal_depl,
            "target",
            target,
            ["fsdl"],
            ["signals", "crc_signals", "alive_signals", "qualifier_signals"],
            True,
        )
        signal_depl.specification = get_referenced_spec(self.transformed_trees, spec, self.franca_file)
        if parameters:
            signal_depl.parameter_set.extend(parameters[1])
        signal_depl.activations.extend(activations)
        for activation in activations:
            activation.container = signal_depl
        signal_depl.parameter_overwrites = overwrite
        return signal_depl

    @v_args(inline=True)
    def fd_pdu(
        self,
        annotation,
        spec: FullyQualifiedName,
        target: FullyQualifiedName,
        name: ValidIdentifier,
        parameters,
        *signal_nested,
    ):
        pdu_depl = _deployment(
            PduDeployment,
            name=name,
            annotations=annotation,
        )
        pdu_depl.specification = get_referenced_spec(self.transformed_trees, spec, self.franca_file)
        pdu_depl.target = resolve_imported_element_by_fqn(
            target, self.franca_file, self.transformed_trees, ["fsdl"], "pdus", True
        )
        if parameters:
            pdu_depl.parameter_set.extend(parameters[1])
        for elem in signal_nested:
            pdu_depl.signal_deployments.append(elem)
            elem.container = pdu_depl
        return pdu_depl

    @v_args(inline=True)
    def fd_signal_nested(self, annotation, signal_depl: FullyQualifiedName, name: ValidIdentifier, *parameters):
        signal_nested_depl = _deployment(
            SignalNestedDeployment,
            name=name,
            annotations=annotation,
        )
        for elem in parameters:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                signal_nested_depl.parameter_set.extend(elem[1])
        if signal_deployment := resolve_imported_element_by_fqn(
            signal_depl, self.franca_file, self.transformed_trees, ["cdepl"], "signal_deployments"
        ):
            signal_nested_depl.deploy = signal_deployment
        else:
            signal_nested_depl.deploy = signal_depl
            self._unresolved_elements.append((signal_nested_depl, [("deploy", "signal_deployments")]))
        return signal_nested_depl

    @v_args(inline=True)
    def fd_pdu_multiplex(
        self,
        annotation,
        spec: FullyQualifiedName,
        target: FullyQualifiedName,
        name: ValidIdentifier,
        parameters,
        *pdu_refs,
    ):
        pdu_multiplex_depl = _deployment(
            PduMultiplexDeployment,
            name=name,
            annotations=annotation,
        )
        pdu_multiplex_depl.specification = get_referenced_spec(self.transformed_trees, spec, self.franca_file)
        pdu_multiplex_depl.target = resolve_imported_element_by_fqn(
            target, self.franca_file, self.transformed_trees, ["fsdl"], "pdus", True
        )
        if parameters:
            pdu_multiplex_depl.parameter_set.extend(parameters[1])
        unresolved_added = False
        for elem in pdu_refs:
            if pdu_deployment := resolve_imported_element_by_fqn(
                elem, self.franca_file, self.transformed_trees, ["cdepl"], "pdu_deployments"
            ):
                pdu_multiplex_depl.pdurefs.append(pdu_deployment)
            else:
                pdu_multiplex_depl.pdurefs.append(elem)
                if not unresolved_added:
                    self._unresolved_elements.append((pdu_multiplex_depl, [("pdurefs", "pdu_deployments")]))
                    unresolved_added = True
        return pdu_multiplex_depl

    @v_args(inline=True)
    def fd_pdu_secured(
        self,
        annotation,
        spec: FullyQualifiedName,
        target: FullyQualifiedName,
        name: ValidIdentifier,
        secoc_payload: FullyQualifiedName,
        parameters,
        *signal_nested,
    ):
        pdu_secured_depl = _deployment(
            PduSecuredDeployment,
            name=name,
            annotations=annotation,
        )
        pdu_secured_depl.specification = get_referenced_spec(self.transformed_trees, spec, self.franca_file)
        pdu_secured_depl.target = resolve_imported_element_by_fqn(
            target, self.franca_file, self.transformed_trees, ["fsdl"], "pdus", True
        )
        if secoc_payload:
            if pdu_deployment := resolve_imported_element_by_fqn(
                secoc_payload, self.franca_file, self.transformed_trees, ["cdepl"], "pdu_deployments"
            ):
                pdu_secured_depl.secpayload = pdu_deployment
            else:
                pdu_secured_depl.secpayload = secoc_payload
                self._unresolved_elements.append((pdu_secured_depl, [("secpayload", "pdu_deployments")]))
        if parameters:
            pdu_secured_depl.parameter_set.extend(parameters[1])
        for elem in signal_nested:
            pdu_secured_depl.signal_deployments.append(elem)
            elem.container = pdu_secured_depl
        return pdu_secured_depl

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_timing_nested(element):
        return element

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_timing_cyclic_nested(*elements):
        pdu_timing_cyclic_depl = PduTimingCyclicDeployment(name=None)
        for elem in elements:
            if CDEPLTransformer.consume_annotations(pdu_timing_cyclic_depl, elem):
                continue
            if isinstance(elem, ValidIdentifier):
                pdu_timing_cyclic_depl.name = elem
            if isinstance(elem, tuple) and elem[0] in ["parameter_set", "conditional"]:
                setattr(pdu_timing_cyclic_depl, elem[0], elem[1])
        return pdu_timing_cyclic_depl

    @staticmethod
    # pylint: disable=W0613
    def conditional(value):
        return ("conditional", True)

    @v_args(inline=True)
    def fd_pdu_timing_event_nested(self, annotation, name: ValidIdentifier, parameters, signalrefs, triggers):
        pdu_timing_event_depl = _deployment(
            PduTimingEventDeployment,
            name=name,
            annotations=annotation,
        )
        if parameters:
            pdu_timing_event_depl.parameter_set.extend(parameters[1])
        if signalrefs:
            pdu_timing_event_depl.signal_deployments.extend(signalrefs[0])
            if signalrefs[1]:  # need local resolve
                self._unresolved_elements.append(
                    (pdu_timing_event_depl, [("signal_deployments", "signal_deployments")])
                )
        if triggers:
            pdu_timing_event_depl.signals.extend(triggers)
        return pdu_timing_event_depl

    @v_args(inline=True)
    def fd_signalrefs(self, *elements):
        signalrefs, flag = [], False
        for elem in elements:
            if signal_deployment := resolve_imported_element_by_fqn(
                elem, self.franca_file, self.transformed_trees, ["cdepl"], "signal_deployments"
            ):
                signalrefs.append(signal_deployment)
            else:
                flag = True
                signalrefs.append(elem)
        return signalrefs, flag

    @v_args(inline=True)
    def fd_triggers(self, *elements):
        triggers = []
        for elem in elements:
            if signal := resolve_imported_element_by_fqn(
                elem, self.franca_file, self.transformed_trees, ["fsdl"], "signals"
            ):
                triggers.append(signal)
        return triggers

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_timing_request_nested(annotation, name: ValidIdentifier, parameters):
        pdu_timing_request_depl = _deployment(
            PduTimingRequestDeployment,
            name=name,
            annotations=annotation,
        )
        if parameters:
            pdu_timing_request_depl.parameter_set.extend(parameters[1])
        return pdu_timing_request_depl

    @v_args(inline=True)
    def fd_pdu_triggering(
        self, annotation, spec: FullyQualifiedName, pduref: FullyQualifiedName, name: ValidIdentifier, *elements
    ):
        fd_pdu_triggering = _deployment(
            PduTriggeringDeployment,
            name=name,
            annotations=annotation,
        )
        fd_pdu_triggering.specification = get_referenced_spec(self.transformed_trees, spec, self.franca_file)
        self.resolve_element_for_types(
            fd_pdu_triggering, "pduref", pduref, ["cdepl"], ["pdu_deployments", "pdu_secured_deployments"]
        )
        for elem in elements:
            # TBD: bypass "timingref" currently
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                fd_pdu_triggering.parameter_set.extend(elem[1])
            if isinstance(elem, AbstractPduTimingDeployment):
                fd_pdu_triggering.timings.append(elem)
                elem.container = fd_pdu_triggering
        return fd_pdu_triggering

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_timing_ref(element):
        return element

    @staticmethod
    @v_args(inline=True)
    def fd_pdu_triggering_nested(annotation, name: ValidIdentifier, *elements):
        triggering_nested_depl = _deployment(
            PduTriggeringDeployment,
            name=name,
            annotations=annotation,
        )
        for elem in elements:
            # TBD: bypass "timingref" currently
            if isinstance(elem, tuple):
                if elem[0] == "parameter_set":
                    triggering_nested_depl.parameter_set = elem[1]
            elif isinstance(elem, AbstractPduTimingDeployment):
                elem.container = triggering_nested_depl
                triggering_nested_depl.timings.append(elem)
        return triggering_nested_depl

    @staticmethod
    @v_args(inline=True)
    def triggering_ref(element):
        return {"triggering_ref": element}

    @v_args(inline=True)
    def fd_pdu_nested(self, annotation, pduref: FullyQualifiedName, name: ValidIdentifier, *elements):
        pdu_nested_depl = _deployment(
            PduNestedDeployment,
            name=name,
            annotations=annotation,
        )
        self.resolve_element_for_types(
            pdu_nested_depl,
            "deploy",
            pduref,
            ["cdepl"],
            ["pdu_deployments", "pdu_secured_deployments", "pdu_multiplex_deployments"],
        )
        for elem in elements:
            if isinstance(elem, PduTriggeringDeployment):
                elem.container = pdu_nested_depl
                pdu_nested_depl.triggerings.append(elem)
            elif isinstance(elem, PduNestedDeployment):
                elem.container = pdu_nested_depl
                pdu_nested_depl.pdus.append(elem)
            elif isinstance(elem, SignalNestedDeployment):
                elem.container = pdu_nested_depl
                pdu_nested_depl.nested.append(elem)
            elif isinstance(elem, dict) and ("triggering_ref" in elem):
                triggering_ref_fqn = elem["triggering_ref"]
                if triggering_ref := resolve_imported_element_by_fqn(
                    triggering_ref_fqn,
                    self.franca_file,
                    self.transformed_trees,
                    ["cdepl"],
                    "pdu_triggering_deployments",
                ):
                    pdu_nested_depl.triggeringrefs.append(triggering_ref)
                else:
                    pdu_nested_depl.triggeringrefs.append(triggering_ref_fqn)
                    self._unresolved_elements.append(
                        (pdu_nested_depl, [("triggeringrefs", "pdu_triggering_deployments")])
                    )
            elif isinstance(elem, tuple):
                if elem[0] == "parameter_set":
                    pdu_nested_depl.parameter_set = elem[1]
        return pdu_nested_depl

    @v_args(inline=True)
    def fd_frame(
        self,
        annotation,
        spec: FullyQualifiedName,
        target: FullyQualifiedName,
        name: ValidIdentifier,
        parameters,
        activations,
        *nested_pdu_depls,
    ):
        frame_depl = _deployment(FrameDeployment, name=name, annotations=annotation)
        frame_depl.target = resolve_imported_element_by_fqn(
            target, self.franca_file, self.transformed_trees, ["fsdl"], "frames", True
        )
        frame_depl.specification = get_referenced_spec(self.transformed_trees, spec, self.franca_file)
        if isinstance(parameters, tuple) and parameters[0] == "parameter_set":
            frame_depl.parameter_set.extend(parameters[1])
        frame_depl.activations.extend(activations)
        for activation in activations:
            activation.container = frame_depl
        for pdu_depl in nested_pdu_depls:
            pdu_depl.container = frame_depl
            frame_depl.pdus.append(pdu_depl)
        return frame_depl

    @v_args(inline=True)
    def fd_bus(
        self,
        annotation,
        condition_set,
        spec: FullyQualifiedName,
        bus: FullyQualifiedName,
        name: ValidIdentifier,
        *elements,
    ):
        bus_depl = _deployment(
            BusDeployment,
            name=name,
            annotations=annotation,
            condition=condition_set,
        )
        bus_depl.specification = get_referenced_spec(self.transformed_trees, spec, self.franca_file)
        bus_depl.target = resolve_imported_element_by_fqn(
            bus, self.franca_file, self.transformed_trees, ["fsdl"], "buses", True
        )
        for elem in elements:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                bus_depl.parameter_set.extend(elem[1])
            if isinstance(elem, FrameNestedDeployment):
                bus_depl.frames.append(elem)
                elem.container = bus_depl
        return bus_depl

    @v_args(inline=True)
    def fd_frame_nested(self, annotation, fqn: FullyQualifiedName, name: ValidIdentifier, *elements):
        frame_nested = _deployment(
            FrameNestedDeployment,
            name=name,
            annotations=annotation,
        )
        if frame_deployment := resolve_imported_element_by_fqn(
            fqn, self.franca_file, self.transformed_trees, ["cdepl"], "frame_deployments"
        ):
            frame_nested.deploy = frame_deployment
        else:
            frame_nested.deploy = fqn
            self._unresolved_elements.append((frame_nested, [("deploy", "frame_deployments")]))
        for elem in elements:
            if isinstance(elem, tuple) and elem[0] == "parameter_set":
                frame_nested.parameter_set.extend(elem[1])
            if isinstance(elem, PduNestedDeployment):
                frame_nested.nested.append(elem)
                elem.container = frame_nested
        return frame_nested

    def resolve_element_for_types(self, inst, attr_name, fqn, file_types, element_types, import_only=False):
        """
        Resolve elements not for single type but for different types
        e.g
            signal_depl.target can be ['signals', 'crc_signals', 'alive_signals', 'qualifier_signals']

        Parameters:
        - inst: Target instant
        - attr_name: Attribute name to set
        - fqn: fqn of PDU reference to be resolved
        - file_types: List of file types to try resolving
        - element_types: List of element types to try resolving
        """

        # Initialize attribute as None
        setattr(inst, attr_name, None)

        # Resolve element in imported files
        for elem_type in element_types:
            resolved_elem = resolve_imported_element_by_fqn(
                fqn, self.franca_file, self.transformed_trees, file_types, elem_type
            )
            if resolved_elem is not None:
                setattr(inst, attr_name, resolved_elem)
                return

        if import_only:
            raise ValueError(f"Referenced {element_types}:{fqn.as_str} in file {self.franca_file.file_path} not found")

        # Resovle element in local file
        if not getattr(inst, attr_name):
            setattr(inst, attr_name, fqn)
            # Build tuple list for unresolved elements
            unresolved_tuples = [(attr_name, elem_type) for elem_type in element_types]
            self._unresolved_elements.append((inst, unresolved_tuples))
