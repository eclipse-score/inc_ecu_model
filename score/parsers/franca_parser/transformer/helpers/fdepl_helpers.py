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

"""Deployment specification lookup shared with CDEPL transformers."""

from score.ecu_model.data_types.identifier import QualifiedName
from score.parsers.franca_parser.model.fdepl.fdepl_file import FDEPLFileModel
from score.parsers.franca_parser.model.fdepl.interface_deployment import InterfaceDeployment
from score.parsers.franca_parser.transformer.helpers.util_helpers import resolve_element


def get_imports_of_type(trees, model_type):
    return [model for model in trees.values() if isinstance(model, model_type)]


def check_specifications_of_import_f(import_f, spec_fqn):
    namespace_len = 0 if import_f.namespace is None else len(import_f.namespace.names)
    local_spec_name = spec_fqn if len(spec_fqn.names) == 1 else QualifiedName(spec_fqn.names[namespace_len:])
    for specification in import_f.specifications:
        if specification.name.as_str == local_spec_name.as_str:
            return specification
    return None


def get_imported_referenced_spec(spec_fqn, transformed_trees):
    for import_f in get_imports_of_type(transformed_trees, FDEPLFileModel):
        referenced_spec = check_specifications_of_import_f(import_f, spec_fqn)
        if referenced_spec is not None:
            return referenced_spec
    raise NameError("Could not find referenced specification: " + spec_fqn.as_str)


def get_referenced_spec(tranformed_trees, referenced_spec, deploy_model):
    for local_spec in deploy_model.specifications:
        if local_spec.name.as_str == referenced_spec.as_str:
            return local_spec
    return get_imported_referenced_spec(referenced_spec, tranformed_trees)


def resolve_use_definitions(unresolved_targets, franca_file, transformed_trees, unresolved_elements):
    for unresolved_target in unresolved_targets:
        is_added = False
        for index, use_ref_fqn in enumerate(unresolved_target.use_definitions):
            use_definition = resolve_element(
                use_ref_fqn, franca_file, transformed_trees, ["depl"], "type_collection_deployments"
            )
            if use_definition is None and isinstance(unresolved_target, InterfaceDeployment):
                use_definition = resolve_element(
                    use_ref_fqn, franca_file, transformed_trees, ["depl"], "interface_deployments"
                )
            if use_definition is None:
                if not is_added:
                    unresolved_elements.append(unresolved_target)
                    is_added = True
            else:
                unresolved_target.use_definitions[index] = use_definition
