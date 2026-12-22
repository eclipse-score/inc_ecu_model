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

"""Fully qualified reference resolution without a model registry."""

from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.parsers.franca_parser.transformer.resolver.util_helpers import (
    get_file_from_transformed_trees,
    get_fqn_with_self_name,
)


def get_target_fqns(import_ns, ref_fqn, pkg_ns):
    ns_names = list((import_ns and import_ns.names) or (pkg_ns and pkg_ns.names) or [])
    rf_names = list(ref_fqn.names)
    merged_results = []
    for overlap in range(min(len(ns_names), len(rf_names)), 0, -1):
        if ns_names[-overlap:] == rf_names[:overlap]:
            merged_results.append(ns_names + rf_names[overlap:])
    merged_results.append(ns_names + rf_names)
    return merged_results


def retrieve_element_from_target_file(ns_in_import_statement, ref_fqn, target_file_model, element_type):
    elements = getattr(target_file_model, element_type, [])
    if not elements:
        return None
    namespace = target_file_model.namespace
    if (
        ns_in_import_statement is not None
        and namespace is not None
        and namespace.names[: len(ns_in_import_statement.names)] != ns_in_import_statement.names
    ):
        return None
    target_names = {
        ".".join(name.as_str for name in names) for names in get_target_fqns(ns_in_import_statement, ref_fqn, namespace)
    }
    values = elements.values() if isinstance(elements, dict) else elements
    found = []
    for element in values:
        name = get_fqn_with_self_name(element)
        if getattr(element, "container", None) is None and namespace is not None:
            name = f"{namespace.as_str}.{name}"
        if name in target_names:
            found.append(element)
    return found


def _result(ref_fqn, local_file_model, element_type, elements, strict):
    if len(elements) == 1:
        return elements[0][0]
    if not elements:
        if not strict:
            return None
        raise ValueError(f"Referenced {element_type} {ref_fqn.as_str} in file {local_file_model.file_path} not found")
    raise RuntimeError(
        f"Name clash for referenced {element_type} {ref_fqn.as_str} with file {', '.join(str(file) for _, file in elements)}"
    )


def resolve_imported_element_by_fqn(
    ref_fqn,
    local_file_model,
    transformed_trees,
    file_extensions_list,
    element_type,
    strict=False,
    return_all_found=False,
):
    if isinstance(ref_fqn, Identifier):
        ref_fqn = QualifiedName((ref_fqn,))
    element_list = []
    imports = {import_file.file_path: import_file for import_file in local_file_model.imported_files}
    for import_statement in imports.values():
        if not any(str(import_statement.file_path).endswith(extension) for extension in file_extensions_list):
            continue
        target_model = get_file_from_transformed_trees(transformed_trees, import_statement.file_path)
        if target_model is not None:
            found = retrieve_element_from_target_file(import_statement.namespace, ref_fqn, target_model, element_type)
            element_list.extend((element, str(import_statement.file_path)) for element in found or [])
    if return_all_found:
        return element_list
    return _result(ref_fqn, local_file_model, element_type, element_list, strict)


def resolve_local_element_by_fqn(ref_fqn, local_file_model, element_type, strict=False):
    if isinstance(ref_fqn, Identifier):
        ref_fqn = QualifiedName((ref_fqn,))
    found = retrieve_element_from_target_file(None, ref_fqn, local_file_model, element_type)
    return _result(
        ref_fqn,
        local_file_model,
        element_type,
        [(element, local_file_model.file_path) for element in found or []],
        strict,
    )


def resolve_element_by_fqn(
    ref_fqn, local_file_model, transformed_trees, file_extensions_list, element_type, strict=False
):
    if isinstance(ref_fqn, Identifier):
        ref_fqn = QualifiedName((ref_fqn,))
    element_list = []
    element = resolve_local_element_by_fqn(ref_fqn, local_file_model, element_type)
    if element is not None:
        element_list.append((element, local_file_model.file_path))
    element_list.extend(
        resolve_imported_element_by_fqn(
            ref_fqn, local_file_model, transformed_trees, file_extensions_list, element_type, return_all_found=True
        )
    )
    return _result(ref_fqn, local_file_model, element_type, element_list, strict)
