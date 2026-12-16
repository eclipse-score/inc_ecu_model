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

from score.parsers.franca_parser.model.cdepl.cdepl_file import ComponentDeploymentModel
from score.parsers.franca_parser.model.cdepl.pdu.bus_deployment import BusDeployment, ScheduleTableDeployment
from score.parsers.franca_parser.model.cdepl.pdu.frame_deployment import FrameDeployment
from score.parsers.franca_parser.model.cdepl.pdu.pdu_deployment import (
    PduDeployment,
    PduMultiplexDeployment,
    PduSecuredDeployment,
    PduTimingCyclicDeployment,
    PduTimingEventDeployment,
    PduTimingRequestDeployment,
    PduTriggeringDeployment,
)
from score.parsers.franca_parser.model.cdepl.pdu.signal_deployment import (
    SignalDeployment,
)


@dataclass
# pylint: disable=R0902
class PduCdeplFile(ComponentDeploymentModel):
    # dict to map fqn to element
    signal_deployments: dict[str, SignalDeployment] = field(default_factory=dict)
    pdu_deployments: dict[str, PduDeployment] = field(default_factory=dict)
    pdu_secured_deployments: dict[str, PduSecuredDeployment] = field(default_factory=dict)
    pdu_multiplex_deployments: dict[str, PduMultiplexDeployment] = field(default_factory=dict)
    pdu_triggering_deployments: dict[str, PduTriggeringDeployment] = field(default_factory=dict)
    frame_deployments: dict[str, FrameDeployment] = field(default_factory=dict)
    bus_deployments: dict[str, BusDeployment] = field(default_factory=dict)
    pdu_timing_cyclic_deployments: dict[str, PduTimingCyclicDeployment] = field(default_factory=dict)
    pdu_timing_event_deployments: dict[str, PduTimingEventDeployment] = field(default_factory=dict)
    pdu_timing_request_deployments: dict[str, PduTimingRequestDeployment] = field(default_factory=dict)
    schedule_table_deployments: dict[str, ScheduleTableDeployment] = field(default_factory=dict)
