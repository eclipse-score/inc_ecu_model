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

"""Naming helpers for parsed Franca models and ``score_inc_ecu_model`` elements.

Containment traversal is only for legacy Franca parser models with an explicit
``container`` chain. It is not a general naming rule for ``score_inc_ecu_model`` classes.
The public FQN helpers use native naming properties for supported
``score_inc_ecu_model`` elements rather than traversing containers. Currently,
this support covers datatypes.
"""

from score.ecu_model.data_types.common import DataTypeBase
from score.parsers.franca_parser.model.cdepl.device_deployment import AdapterDeployment


def get_fqn_with_self_name(element: object) -> str:
    """Return the FQN of a ``score_inc_ecu_model`` datatype or a legacy Franca parser declaration."""
    if isinstance(element, DataTypeBase):
        return element.fully_qualified_name
    return ".".join(reversed(_containment_names(element)))


def get_fqn_without_self_name(element: object) -> str:
    """Return a ``score_inc_ecu_model`` datatype's namespace or a legacy Franca parser element's parent FQN."""
    if isinstance(element, DataTypeBase):
        return element.namespace.as_str
    return ".".join(reversed(get_all_parent_container_names(element)))


def get_all_parent_container_names(element: object) -> list[str]:
    """Return legacy Franca parser container names nearest-first, keeping file namespaces grouped."""
    if not hasattr(element, "container"):
        raise ValueError("Parent container names require a model element with explicit containment")
    return _containment_names(element.container)


def _containment_names(element: object | None) -> list[str]:
    """Walk the legacy Franca parser containment chain, not the ``score_inc_ecu_model`` hierarchy."""
    parts = []
    seen = set()
    while element is not None:
        if id(element) in seen:
            raise RuntimeError("Circular model containment")
        seen.add(id(element))
        name = getattr(element, "name", None)
        if name is None and isinstance(element, AdapterDeployment):
            name = getattr(element.target, "name", None)
        if name is not None:
            parts.append(name.as_str)
        if hasattr(element, "namespace"):
            namespace = element.namespace
            if namespace is not None and namespace.as_str:
                parts.append(namespace.as_str)
            break
        element = getattr(element, "container", None)
    return parts
