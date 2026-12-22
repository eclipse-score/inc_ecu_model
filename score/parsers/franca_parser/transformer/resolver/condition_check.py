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

"""Condition set cross-check validation helper."""

from score.parsers.franca_parser.transformer.resolver.util_helpers import get_fqn_with_self_name


def _safe_label(element):
    try:
        return get_fqn_with_self_name(element)
    except (RuntimeError, AttributeError):
        type_name = type(element).__name__
        name = getattr(element, "name", None)
        if name and hasattr(name, "as_str"):
            return f"{type_name}({name.as_str})"
        return type_name


def check_condition_subset(parent, child, file_path=""):
    child_cond = getattr(child, "condition", None)
    if child_cond is None:
        return
    parent_cond = getattr(parent, "condition", None)
    parent_label = _safe_label(parent)
    child_label = _safe_label(child)
    if parent_cond is None:
        raise ValueError(
            f"[{file_path}] Condition set violation: "
            f"parent {parent_label} has no condition set, "
            f"but child {child_label} has "
            f"({', '.join(f'#{condition}' for condition in sorted(child_cond.conditions))})"
        )
    extra = child_cond.conditions - parent_cond.conditions
    if extra:
        raise ValueError(
            f"[{file_path}] Condition set violation: "
            f"child {child_label} "
            f"({', '.join(f'#{condition}' for condition in sorted(child_cond.conditions))}) \u2284 "
            f"parent {parent_label} "
            f"({', '.join(f'#{condition}' for condition in sorted(parent_cond.conditions))}), "
            f"extra: {{{', '.join(f'#{condition}' for condition in sorted(extra))}}}"
        )
