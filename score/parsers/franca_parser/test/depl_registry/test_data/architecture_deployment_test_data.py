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

"""Resolved architecture deployments for property registration tests."""

from pathlib import Path

from score.ecu_model.common.version import Version
from score.ecu_model.communication.service_interface import InterfaceDefinition
from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.parsers.franca_parser.model.cdepl.device_deployment import (
    AdapterDeployment,
    AEpGroupDeployment,
    ApplicationEndpointDeployment,
    BindPortDeployment,
    DeviceDeployment,
    NetworkEndpointDeployment,
)
from score.parsers.franca_parser.model.cdepl.port_deployments import ProvidedPortDeployment, RequiredPortDeployment
from score.parsers.franca_parser.model.cdepl.service_deployment import ServiceDeployment
from score.parsers.franca_parser.model.fcdl.components import Component
from score.parsers.franca_parser.model.fcdl.device import ECU, ComAdapter
from score.parsers.franca_parser.model.fcdl.ports import FCPort, FCPortType
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.model.fdepl.interface_deployment import (
    EventGroup,
    EventGroupReference,
    InterfaceDeployment,
)
from score.parsers.franca_parser.model.fdepl.specification import (
    DeploymentPropertyType,
    DeploymentPropertyTypeReference,
    DeploymentSpecification,
    ParameterDeclaration,
    ParameterLiability,
    PropertyFlag,
)
from score.parsers.franca_parser.model.franca_file import FrancaFileModel, SpecFlags


def architecture_deployments() -> list[tuple[str, str, ServiceDeployment | DeviceDeployment | AdapterDeployment]]:
    source = FrancaFileModel(Path("design.fcdl"), QualifiedName((Identifier("demo"),)))
    device = ECU(Identifier("Device"), container=source)
    cases = (
        (ServiceDeployment, Component(Identifier("Service"), container=source), "services", "demo.Service"),
        (ServiceDeployment, Component(Identifier("Component"), container=source), "components", "demo.Component"),
        (DeviceDeployment, device, "devices", "demo.Device"),
        (AdapterDeployment, ComAdapter(Identifier("Adapter"), container=device), "adapters", "demo.Device.Adapter"),
    )
    deployments = []
    for deployment_type, target, host, fqn in cases:
        marker = ParameterDeclaration(
            host, Identifier("Marker"), DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER)
        )
        default = ParameterDeclaration(
            host,
            Identifier("Default"),
            DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
            [ParameterLiability(PropertyFlag.DEFAULT, 7)],
        )
        base = DeploymentSpecification(
            QualifiedName((Identifier("base"),)), hosts={host: {"Marker": marker, "Default": default}}
        )
        spec = DeploymentSpecification(QualifiedName((Identifier("derived"),)), [base])
        used = deployment_type(
            target=target,
            specification=spec,
            name=QualifiedName((Identifier("Base"),)),
            container=source,
            parameter_set=[DeploymentParameter(Identifier("Marker"), 1)],
        )
        deployment = deployment_type(
            target=target,
            specification=spec,
            name=QualifiedName((Identifier("Final"),)),
            container=source,
            use_definitions=[used],
            parameter_set=[DeploymentParameter(Identifier("Marker"), 2)],
        )
        deployments.append((host, fqn, deployment))
    return deployments


def device_deployment_missing_required_property() -> DeviceDeployment:
    target = ECU(Identifier("Device"))
    declaration = ParameterDeclaration(
        "devices", Identifier("Required"), DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER)
    )
    specification = DeploymentSpecification(
        QualifiedName((Identifier("architecture"),)), hosts={"devices": {"Required": declaration}}
    )
    return DeviceDeployment(target=target, specification=specification)


def port_deployments_with_event_groups() -> list[ProvidedPortDeployment | RequiredPortDeployment]:
    owner = Component(Identifier("Service"))
    deployments = []
    for deployment_type, port_type, host, group_host in (
        (ProvidedPortDeployment, FCPortType.PROVIDES, "provided_ports", "provided_port_eventgroups"),
        (RequiredPortDeployment, FCPortType.REQUIRES, "required_ports", "required_port_eventgroups"),
    ):
        declarations = {
            host: {
                "PortValue": ParameterDeclaration(
                    host, Identifier("PortValue"), DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER)
                )
            },
            group_host: {
                name: ParameterDeclaration(
                    group_host,
                    Identifier(name),
                    DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                    [ParameterLiability(PropertyFlag.DEFAULT, 7)] if name == "Default" else [],
                )
                for name in ("ReferenceValue", "Default")
            },
        }
        base = DeploymentSpecification(QualifiedName((Identifier("base"),)), hosts=declarations)
        spec = DeploymentSpecification(QualifiedName((Identifier("ipc"),)), [base])
        groups = [
            EventGroup(name=Identifier(name), parameter_set=[DeploymentParameter(Identifier("GroupValue"), 99)])
            for name in ("First", "Second")
        ]
        deployments.append(
            deployment_type(
                target=FCPort(Identifier(port_type.value), type=port_type, container=owner),
                specification=spec,
                parameter_set=[DeploymentParameter(Identifier("PortValue"), 3)],
                event_group_refs=[
                    EventGroupReference(groups, [DeploymentParameter(Identifier("ReferenceValue"), 1)]),
                    EventGroupReference(groups[:1], [DeploymentParameter(Identifier("ReferenceValue"), 2)]),
                ],
            )
        )
    return deployments


def adapter_deployment_with_endpoints() -> AdapterDeployment:
    source = FrancaFileModel(Path("endpoints.cdepl"), QualifiedName((Identifier("deployment"),)))
    design = FrancaFileModel(Path("design.fcdl"), QualifiedName((Identifier("design"),)))
    device = ECU(Identifier("Device"), container=design)
    adapter = ComAdapter(Identifier("Adapter"), container=device)
    base = DeploymentSpecification(
        QualifiedName((Identifier("base"),)),
        hosts={
            host: {
                name: ParameterDeclaration(
                    host,
                    Identifier(name),
                    DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                    [ParameterLiability(PropertyFlag.DEFAULT, 7)] if name == "Default" else [],
                )
                for name in ("Value", "Default")
            }
            for host in ("network_endpoints", "application_endpoints", "provided_ports")
        },
    )
    spec = DeploymentSpecification(QualifiedName((Identifier("someip"),)), [base])
    service = ServiceDeployment(target=Component(Identifier("Service"), container=design))
    port = ProvidedPortDeployment(
        target=FCPort(Identifier("Port"), type=FCPortType.PROVIDES),
        specification=spec,
        container=service,
        parameter_set=[DeploymentParameter(Identifier("Value"), 3)],
    )
    deployment = AdapterDeployment(target=adapter, specification=spec, container=source)
    network = NetworkEndpointDeployment(
        name=QualifiedName((Identifier("Network"),)),
        container=deployment,
        parameter_set=[DeploymentParameter(Identifier("Value"), 1)],
    )
    for name, value in (("First", 2), ("Second", 4)):
        application = ApplicationEndpointDeployment(
            name=Identifier(name),
            specification=spec,
            container=network,
            parameter_set=[DeploymentParameter(Identifier("Value"), value)],
            bindings=[BindPortDeployment(port=port), BindPortDeployment(port=port)],
        )
        network.application_endpoints.append(application)
    deployment.network_endpoints.append(network)
    return deployment


def adapter_deployment_with_endpoint_group() -> AdapterDeployment:
    deployment = adapter_deployment_with_endpoints()
    declarations = {
        name: ParameterDeclaration(
            "aep_groups",
            Identifier(name),
            DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
            [ParameterLiability(PropertyFlag.DEFAULT, 9)] if name == "GroupDefault" else [],
        )
        for name in ("Value", "GroupValue", "GroupDefault")
    }
    group_spec = DeploymentSpecification(QualifiedName((Identifier("group_spec"),)), hosts={"aep_groups": declarations})
    group = AEpGroupDeployment(
        name=QualifiedName((Identifier("Group"),)),
        specification=group_spec,
        parameter_set=[
            DeploymentParameter(Identifier("Value"), 1),
            DeploymentParameter(Identifier("GroupValue"), 5),
        ],
    )
    first, second = deployment.network_endpoints[0].application_endpoints
    first.parameter_set.clear()
    first.aep_group = group
    second.aep_group = group
    return deployment


def service_deployment_with_ports() -> ServiceDeployment:
    source = FrancaFileModel(Path("services.cdepl"), QualifiedName((Identifier("deployment"),)))
    design = FrancaFileModel(Path("design.fcdl"), QualifiedName((Identifier("design"),)))
    target = Component(Identifier("Service"), container=design)
    architecture = DeploymentSpecification(QualifiedName((Identifier("architecture"),)))
    ipc = DeploymentSpecification(QualifiedName((Identifier("ipc"),)))
    event = DeploymentSpecification(QualifiedName((Identifier("event_depl"),)))
    someip = DeploymentSpecification(QualifiedName((Identifier("someip"),)))
    used = ServiceDeployment(
        target=target,
        specification=architecture,
        name=QualifiedName((Identifier("Base"),)),
        container=source,
    )
    return ServiceDeployment(
        target=target,
        specification=architecture,
        name=QualifiedName((Identifier("Final"),)),
        container=source,
        use_definitions=[used],
        port_deployments=[
            ProvidedPortDeployment(
                target=FCPort(Identifier("Provided"), type=FCPortType.PROVIDES, spec_flags=SpecFlags.PERSISTENCY_SPEC),
                specification=ipc,
            ),
            RequiredPortDeployment(
                target=FCPort(Identifier("Required"), type=FCPortType.REQUIRES), specification=someip
            ),
            ProvidedPortDeployment(target=FCPort(Identifier("Unspecified"), type=FCPortType.PROVIDES)),
            RequiredPortDeployment(
                target=FCPort(Identifier("Diagnostic"), type=FCPortType.REQUIRES),
                specification=event,
                used_fd_interface=InterfaceDeployment(
                    target=InterfaceDefinition(
                        name=Identifier("Diagnostic"),
                        namespace=QualifiedName((Identifier("design"),)),
                        version=Version(major=1, minor=0, patch=0),
                    ),
                    name=QualifiedName((Identifier("Event"),)),
                    specification=event,
                    container=source,
                ),
            ),
            ProvidedPortDeployment(
                target=FCPort(Identifier("Unknown"), type=FCPortType.PROVIDES), specification=architecture
            ),
        ],
    )


def diagnostic_service_deployment() -> ServiceDeployment:
    source = FrancaFileModel(Path("diagnostics.cdepl"), QualifiedName((Identifier("deployment"),)))
    interface = InterfaceDefinition(
        name=Identifier("Diagnostic"),
        namespace=QualifiedName((Identifier("design"),)),
        version=Version(major=1, minor=0, patch=0),
    )
    service = ServiceDeployment(
        target=Component(Identifier("Service"), container=source),
        name=QualifiedName((Identifier("ServiceDeployment"),)),
        specification=DeploymentSpecification(QualifiedName((Identifier("architecture"),))),
        container=source,
    )
    for name, value, port_type in (
        ("event_depl", 1, ProvidedPortDeployment),
        ("monitor_depl", 2, RequiredPortDeployment),
    ):
        spec = DeploymentSpecification(
            QualifiedName((Identifier(name),)),
            hosts={
                "interfaces": {
                    "Value": ParameterDeclaration(
                        "interfaces",
                        Identifier("Value"),
                        DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                    ),
                    "Default": ParameterDeclaration(
                        "interfaces",
                        Identifier("Default"),
                        DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                        [ParameterLiability(PropertyFlag.DEFAULT, 7)],
                    ),
                }
            },
        )
        deployment = InterfaceDeployment(
            target=interface,
            name=QualifiedName((Identifier(name),)),
            specification=spec,
            container=source,
            parameter_set=[DeploymentParameter(Identifier("Value"), value)],
        )
        service.use_definitions.append(deployment)
        service.port_deployments.append(
            port_type(
                target=FCPort(
                    Identifier(name),
                    type=FCPortType.PROVIDES if port_type is ProvidedPortDeployment else FCPortType.REQUIRES,
                ),
                specification=spec,
                used_fd_interface=deployment,
            )
        )
    return service
