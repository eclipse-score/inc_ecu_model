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

"""Resolved PDU deployment trees for registration requirements."""

from pathlib import Path

from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduDeployment,
    PduNestedDeployment,
    PduSecuredDeployment,
    PduTimingCyclicDeployment,
    PduTriggeringDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import SignalNestedDeployment
from score.parsers.franca_parser.model.fdepl.definition import DeploymentParameter
from score.parsers.franca_parser.model.fdepl.specification import (
    DeploymentPropertyType,
    DeploymentPropertyTypeReference,
    DeploymentSpecification,
    ParameterDeclaration,
    ParameterLiability,
    PropertyFlag,
)
from score.parsers.franca_parser.model.franca_file import FrancaFileModel
from score.parsers.franca_parser.model.fsdl.pdu import FSigPdu
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal


def pdu_deployment_tree(secured: bool = False) -> PduDeployment | PduSecuredDeployment:
    source = FrancaFileModel(Path("design.fsdl"), QualifiedName((Identifier("design"),)))
    base = DeploymentSpecification(
        QualifiedName((Identifier("base"),)),
        hosts={
            host: {
                "Value": ParameterDeclaration(
                    host, Identifier("Value"), DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER)
                ),
                "Default": ParameterDeclaration(
                    host,
                    Identifier("Default"),
                    DeploymentPropertyTypeReference(DeploymentPropertyType.INTEGER),
                    [ParameterLiability(PropertyFlag.DEFAULT, 7)],
                ),
            }
            for host in ("pdus", "signal_in_pdu", "pdu_timings_cyclic")
        },
    )
    spec = DeploymentSpecification(QualifiedName((Identifier("pdu_spec"),)), [base])
    if secured:
        spec.hosts["pdus_secured"] = {
            "Secured": ParameterDeclaration(
                "pdus_secured",
                Identifier("Secured"),
                DeploymentPropertyTypeReference(DeploymentPropertyType.BOOLEAN),
            )
        }
    signal = SignalNestedDeployment(
        target=FSigSignal(Identifier("Signal"), container=source),
        parameter_set=[DeploymentParameter(Identifier("Value"), 2)],
    )
    deployment_type = PduSecuredDeployment if secured else PduDeployment
    return deployment_type(
        target=FSigPdu(Identifier("Pdu"), container=source),
        specification=spec,
        parameter_set=[DeploymentParameter(Identifier("Value"), 1)]
        + ([DeploymentParameter(Identifier("Secured"), True)] if secured else []),
        signal_deployments=[signal],
    )


def targetless_pdu_deployment_tree() -> PduNestedDeployment:
    deployment = pdu_deployment_tree()
    timing = PduTimingCyclicDeployment(parameter_set=[DeploymentParameter(Identifier("Value"), 3)])
    return PduNestedDeployment(
        specification=deployment.specification,
        nested=deployment.signal_deployments,
        triggerings=[PduTriggeringDeployment(timings=[timing])],
    )
