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

"""Reference lookup against structured Franca file models."""

from pathlib import Path

from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.parsers.franca_parser.model.cdepl.device_deployment import AdapterDeployment
from score.parsers.franca_parser.model.fcdl.components import ComponentType


def get_fqn_with_self_name(element):
    parts = []
    seen = set()
    while element is not None:
        if id(element) in seen:
            raise RuntimeError("Circular model containment")
        seen.add(id(element))
        if hasattr(element, "namespace"):
            namespace = element.namespace
            if namespace is not None:
                parts.insert(0, namespace.as_str)
            break
        name = getattr(element, "name", None)
        if name is None and isinstance(element, AdapterDeployment):
            name = getattr(element.target, "name", None)
        if name is not None:
            parts.insert(0, name.as_str)
        element = getattr(element, "container", None)
    return ".".join(parts)


def _as_fqn(name):
    return QualifiedName((name,)) if isinstance(name, Identifier) else name


def _values(elements):
    return elements.values() if isinstance(elements, dict) else elements


def get_svc_comp_prototype_reference(realization_name, svc_comp_prototype_name, local_file, transformed_trees):
    realization = resolve_element(realization_name, local_file, transformed_trees, ["fcdl"], "realizations")
    if realization:
        return next(
            (prototype for prototype in realization.prototypes if prototype.name == svc_comp_prototype_name), None
        )
    return None


def get_device_comp_prototype_reference(root_comp_name, device_comp_prototype_name, local_file, transformed_trees):
    component = resolve_element(root_comp_name, local_file, transformed_trees, ["fcdl"], "components")
    if component and component.type == ComponentType.ROOT:
        return next(
            (prototype for prototype in component.prototypes if prototype.name == device_comp_prototype_name), None
        )
    return None


def resolve_element(fqn, local_file, transformed_trees, file_extensions_list, element_type, strict=False):
    fqn = _as_fqn(fqn)
    element_list = []
    if (element := resolve_local(fqn, local_file, element_type)) is not None:
        element_list.append((element, str(local_file.file_path)))
    element_list.extend(
        resolve_element_from_imported_files(
            fqn, local_file.imported_files, transformed_trees, file_extensions_list, element_type
        )
    )
    if len(element_list) == 1:
        return element_list[0][0]
    if not element_list:
        if not strict:
            return None
        raise ValueError(f"Referenced {element_type} {fqn.as_str} in file {local_file.file_path} not found")
    raise RuntimeError(f"name clash for {fqn.as_str} with file {', '.join(str(file) for _, file in element_list)}")


def resolve_local(fqn, local_file, element_type):
    fqn = _as_fqn(fqn)
    for element in _values(getattr(local_file, element_type, [])):
        name = element.name
        if name is None:
            continue
        name_parts = name.names if isinstance(name, QualifiedName) else (name,)
        if len(fqn.names) < len(name_parts) or fqn.names[-len(name_parts) :] != tuple(name_parts):
            continue
        namespace_parts = fqn.names[: -len(name_parts)]
        if namespace_parts:
            namespace = local_file.namespace
            if namespace is None or namespace.names[-len(namespace_parts) :] != namespace_parts:
                continue
        return element
    return None


def get_file_from_transformed_trees(transformed_trees, relative_file_path):
    transformed_trees = transformed_trees or {}
    return (
        transformed_trees.get(relative_file_path)
        or transformed_trees.get(str(relative_file_path))
        or transformed_trees.get(Path(relative_file_path))
    )


def resolve_element_from_imported_files(fqn, imported_files, transformed_trees, file_extensions_list, element_type):
    element_list = []
    for import_file in {import_file.file_path: import_file for import_file in imported_files}.values():
        if not any(str(import_file.file_path).endswith(extension) for extension in file_extensions_list):
            continue
        import_model = get_file_from_transformed_trees(transformed_trees, import_file.file_path)
        if import_model is not None:
            referenced_element = check_element_of_import_file(
                import_model, _as_fqn(fqn), import_file.namespace, element_type
            )
            if referenced_element is not None:
                element_list.append((referenced_element, str(import_file.file_path)))
    return element_list


def check_element_of_import_file(import_f, fqn, namespace, element_type):
    package = import_f.namespace
    if namespace is not None and package is not None and package.names[: len(namespace.names)] != namespace.names:
        return None
    element = resolve_local(fqn, import_f, element_type)
    if element is None:
        return None
    name = element.name
    name_length = len(name.names) if isinstance(name, QualifiedName) else 1
    if (
        namespace is not None
        and package is not None
        and len(fqn.names) - name_length + len(namespace.names) < len(package.names)
    ):
        return None
    return element


def collect_extended_fields(obj, field_names):
    collected_values = {field_name: [] for field_name in field_names}
    current_obj = obj
    while current_obj is not None:
        for field_name in field_names:
            field_value = getattr(current_obj, field_name, None)
            if field_value is not None:
                if isinstance(field_value, list):
                    collected_values[field_name].extend(field_value)
                else:
                    collected_values[field_name].append(field_value)
        current_obj = getattr(current_obj, "extends", None)
    return collected_values


def resolve_imported_element(
    fqn, franca_file, transformed_trees, file_extensions_list, element_type, import_only=False
):
    fqn = _as_fqn(fqn)
    element_list = resolve_element_from_imported_files(
        fqn, franca_file.imported_files, transformed_trees, file_extensions_list, element_type
    )
    if len(element_list) == 1:
        return element_list[0][0]
    if not element_list:
        if not import_only:
            return None
        raise ValueError(f"Referenced {element_type} {fqn.as_str} in file {franca_file.file_path} not found")
    raise RuntimeError(
        f"Name clash for referenced {element_type} {fqn.as_str} with file {', '.join(str(file) for _, file in element_list)}"
    )


def fqn_suffix_match(src_fqn, tgt_elem):
    src_parts = [name.as_str for name in src_fqn.names]
    tgt_parts = get_fqn_with_self_name(tgt_elem).split(".")
    return bool(src_parts) and len(src_parts) <= len(tgt_parts) and tgt_parts[-len(src_parts) :] == src_parts


def resolve_pdu_reference_from_source_list(
    elem, tgt_type_in_elem, refs_source_container, refs_source_type, tgt_type_in_ref=None, strict=True
):
    target = getattr(elem, tgt_type_in_elem)
    is_list = not isinstance(target, QualifiedName)
    targets = target if is_list else [target]
    unresolved = []
    for index, fqn in enumerate(targets):
        resolved_result = []
        if not isinstance(refs_source_container, QualifiedName):
            for ref in getattr(refs_source_container, refs_source_type):
                ref_target = getattr(ref, tgt_type_in_ref) if tgt_type_in_ref else ref
                if not isinstance(ref_target, QualifiedName) and fqn_suffix_match(fqn, ref_target):
                    resolved_result.append(ref_target)
            err_msg = f"{tgt_type_in_ref or tgt_type_in_elem} {fqn.as_str} in {type(refs_source_container).__name__} {getattr(refs_source_container, 'name', '')}"
        else:
            err_msg = f"{refs_source_container.as_str} is not resolved yet"
        if not resolved_result:
            if strict:
                raise ValueError(f"Could not find {err_msg}")
            unresolved.append((elem, tgt_type_in_elem, index))
            continue
        if len(resolved_result) > 1:
            raise ValueError(f"Name clash for {err_msg}")
        if is_list:
            target[index] = resolved_result[0]
        else:
            setattr(elem, tgt_type_in_elem, resolved_result[0])
    return unresolved
