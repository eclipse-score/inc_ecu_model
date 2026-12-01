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
from enum import Enum
from typing import Any, Optional

from franca_classmodel.common.franca_file import ConditionSet, FrancaModelElement, ValidIdentifier

from score.parsers.franca_parser.model.fcdl.activity import Activity
from score.parsers.franca_parser.model.fcdl.delegate import Delegate
from score.parsers.franca_parser.model.fcdl.ports import FCPort, FCSignalPort


class ComponentType(Enum):
    # pylint: disable=too-many-instance-attributes
    # Eight is reasonable in this case.
    ROOT = "root"
    DEVICE = "device"
    SERVICE = "service"
    ABSTRACT = "abstract"
    SINGLETON = "singleton"


@dataclass
class PrototypeInjection:
    # todo
    pass


@dataclass
class Prototype:
    name: ValidIdentifier = None
    component_instance: "Component" = None
    container: Any = None
    condition: ConditionSet | None = None


@dataclass
class AssemblyConnector:
    interface: bool = False
    frame: bool = False
    source: FCPort = None  # type REQUIRED
    destination: FCPort = None  # type PROVIDED
    condition: ConditionSet | None = None


@dataclass
class ActivityReference:
    name: str = None
    activity_instance: Activity = None


@dataclass
class ActivityBroadcastDelegation:
    # todo
    pass


@dataclass
class ActivityAttributeDelegation:
    # todo
    pass


@dataclass
class Component(FrancaModelElement):
    # pylint: disable=too-many-instance-attributes
    # This class has a lot of attributes. Maybe the component elements can be wrapped in an innner
    # class to reduce complexity and separate them from the 'header' attributes for the user.

    type: ComponentType = None
    extends: Optional["Component"] = None
    prototypes: list[Prototype] | None = field(default_factory=list)
    ports: list[FCPort | FCSignalPort] = field(default_factory=list)
    delegates: list[Delegate] | None = field(default_factory=list)
    injections: list[PrototypeInjection] | None = field(default_factory=list)
    assemblies: list[AssemblyConnector] | None = field(default_factory=list)
    activities: list[ActivityReference] | None = field(default_factory=list)
    activity_broadcast_delegates: list[ActivityBroadcastDelegation] | None = field(default_factory=list)
    activity_attribute_delegates: list[ActivityAttributeDelegation] | None = field(default_factory=list)
