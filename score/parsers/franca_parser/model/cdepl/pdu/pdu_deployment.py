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
from typing import Optional

from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import (
    SignalDeployment,
    SignalNestedDeployment,
)
from score.parsers.franca_parser.model.fdepl.definition import DeploymentDefinition
from score.parsers.franca_parser.model.fsdl.signal import FSigSignal


@dataclass
class AbstractPduTimingDeployment(DeploymentDefinition):
    pass


@dataclass
class PduTimingEventDeployment(AbstractPduTimingDeployment):
    signal_deployments: list[SignalDeployment] | None = field(default_factory=list)
    signals: list[FSigSignal] | None = field(default_factory=list)
    pduref: Optional["PduDeployment"] = None


@dataclass
class PduTimingCyclicDeployment(AbstractPduTimingDeployment):
    conditional: bool | None = False


@dataclass
class PduTimingRequestDeployment(AbstractPduTimingDeployment):
    pass


@dataclass
class PduTriggeringDeployment(DeploymentDefinition):
    pduref: "PduDeployment" = None
    timings: list[AbstractPduTimingDeployment] = field(default_factory=list)
    timingrefs: list[AbstractPduTimingDeployment] = field(default_factory=list)


@dataclass
class AbstractPduDeployment(DeploymentDefinition):
    pass


@dataclass
class PduNestedDeployment(AbstractPduDeployment):
    deploy: AbstractPduDeployment = None
    pdus: list["PduNestedDeployment"] = field(default_factory=list)
    triggerings: list[PduTriggeringDeployment] = field(default_factory=list)
    triggeringrefs: list[PduTriggeringDeployment] = field(default_factory=list)
    nested: list[SignalNestedDeployment] = field(default_factory=list)


@dataclass
class PduDeployment(AbstractPduDeployment):
    signal_deployments: list[SignalNestedDeployment] = field(default_factory=list)


@dataclass
class PduMultiplexDeployment(AbstractPduDeployment):
    pdurefs: list[PduDeployment] = field(default_factory=list)


@dataclass
class PduSecuredDeployment(AbstractPduDeployment):
    signal_deployments: list[SignalNestedDeployment] = field(default_factory=list)
    secpayload: PduDeployment | None = None
