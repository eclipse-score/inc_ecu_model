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

import sys

import pytest
from lark.exceptions import VisitError

from score.parsers.franca_parser.model.fcdl.fcdl_file import FCDLFile
from score.parsers.franca_parser.model.franca_file import ImportedNamespace
from score.parsers.franca_parser.test.transformer.design.component.test_data_component.component_transform_test_data import (
    CONDITION_SET_FAIL_CHILD_SUPERSET_PATH,
    CONDITION_SET_FAIL_DISJOINT_PATH,
    CONDITION_SET_FAIL_NO_PARENT_PATH,
    CONDITION_SET_FAIL_PARTIAL_OVERLAP_PATH,
    CONDITION_SET_PASS_FILE_PATH,
    DUPLICATE_INTERFACE_FIDL_IMPORT_FILE,
    DUPLICATE_INTERFACE_FIDL_IMPORT_FILE_PATH,
    FCDL_IMPORT_FILE,
    FCDL_IMPORT_FILE_PATH,
    FIDL_IMPORT_FILE,
    FIDL_IMPORT_FILE_PATH,
    ROOT_COMPONENT_FILE_PATH,
    expected_condition_set_component,
    expected_device_component,
    expected_root_component,
    expected_service_component,
    fail_child_superset_tree,
    fail_disjoint_tree,
    fail_no_parent_tree,
    fail_partial_overlap_tree,
    fcdl_namespace,
    interface_with_missing_elements,
    missing_attribute,
    missing_base_component,
    missing_broadcast,
    missing_interface,
    missing_method,
    more_than_one_reference_interface,
    rc_missing_assembly_destination,
    rc_missing_assembly_source,
    unresolved_assembly_missing_destination,
    unresolved_assembly_missing_source,
    valid_condition_set_component_tree,
    valid_device_component_tree,
    valid_root_component_tree,
    valid_service_component_tree,
)
from score.parsers.franca_parser.transformer.fcdl_transformer import FCDLTransformer
from score.parsers.franca_parser.transformer.resolver.fcdl_helpers import (
    get_referenced_interface,
    get_referenced_interface_element,
    resolve_assemblies,
    resolve_component_extension,
)


# pylint: disable=R0201
class TestFcdlComponentTransformer:
    def test_device_component_success(self):
        transformed_trees: dict = {}
        transformed_trees[FIDL_IMPORT_FILE_PATH] = FIDL_IMPORT_FILE
        transformed_trees[FCDL_IMPORT_FILE_PATH] = FCDL_IMPORT_FILE
        valid_fcdl_instance = FCDLFile(
            file_path=ROOT_COMPONENT_FILE_PATH,
            namespace=fcdl_namespace,
            imported_files=[
                ImportedNamespace(file_path=FIDL_IMPORT_FILE_PATH, namespace=None),
                ImportedNamespace(file_path=FCDL_IMPORT_FILE_PATH, namespace=None),
            ],
        )
        fcdl_transformer = FCDLTransformer(valid_fcdl_instance)
        fcdl_transformer.transformed_trees = transformed_trees

        assert len(valid_fcdl_instance.components) == 0
        fcdl_transformer.transform(valid_device_component_tree)
        assert len(valid_fcdl_instance.components) == 1

        assert expected_device_component.name == valid_fcdl_instance.components[-1].name
        assert expected_device_component.type == valid_fcdl_instance.components[-1].type
        assert len(expected_device_component.ports) == len(valid_fcdl_instance.components[-1].ports)

        for i, port in enumerate(valid_fcdl_instance.components[-1].ports):
            assert expected_device_component.ports[i].name == port.name
            assert expected_device_component.ports[i].type == port.type
            assert expected_device_component.ports[i].interface.name == port.interface.name
            assert len(expected_device_component.ports[i].sub_selections_include) == len(port.sub_selections_include)
            assert len(expected_device_component.ports[i].sub_selections_include) == len(port.sub_selections_include)
            assert len(expected_device_component.ports[i].sub_selections_exclude) == len(port.sub_selections_exclude)
            assert len(expected_device_component.ports[i].sub_selections_unsupported) == len(
                port.sub_selections_unsupported
            )
            for j, sub_select in enumerate(expected_device_component.ports[i].sub_selections_include):
                assert sub_select.name == port.sub_selections_include[j].name
            for j, sub_select in enumerate(expected_device_component.ports[i].sub_selections_exclude):
                assert sub_select.name == port.sub_selections_exclude[j].name
            for j, sub_select in enumerate(expected_device_component.ports[i].sub_selections_unsupported):
                assert sub_select.name == port.sub_selections_unsupported[j].name

    def test_root_component_success(self):
        transformed_trees: dict = {}
        transformed_trees[FIDL_IMPORT_FILE_PATH] = FIDL_IMPORT_FILE
        transformed_trees[FCDL_IMPORT_FILE_PATH] = FCDL_IMPORT_FILE
        valid_fcdl_instance = FCDLFile(
            file_path=ROOT_COMPONENT_FILE_PATH,
            namespace=fcdl_namespace,
            components=[],
            imported_files=[ImportedNamespace(file_path=FCDL_IMPORT_FILE_PATH, namespace=None)],
        )
        fcdl_transformer = FCDLTransformer(valid_fcdl_instance)
        fcdl_transformer.transformed_trees = transformed_trees
        assert len(valid_fcdl_instance.components) == 0
        fcdl_transformer.transform(valid_root_component_tree)
        assert len(valid_fcdl_instance.components) == 1

        assert expected_root_component.name == valid_fcdl_instance.components[-1].name

        assert expected_root_component.type == valid_fcdl_instance.components[-1].type

        assert len(expected_root_component.assemblies) == len(valid_fcdl_instance.components[-1].assemblies)
        for i, assembly in enumerate(valid_fcdl_instance.components[-1].assemblies):
            assert expected_root_component.assemblies[i].interface == assembly.interface
            assert expected_root_component.assemblies[i].source.name == assembly.source.name
            assert expected_root_component.assemblies[i].source.type == assembly.source.type
            assert expected_root_component.assemblies[i].destination.name == assembly.destination.name
            assert expected_root_component.assemblies[i].destination.type == assembly.destination.type

        assert len(expected_root_component.prototypes) == len(valid_fcdl_instance.components[-1].prototypes)
        for i, prototype in enumerate(valid_fcdl_instance.components[-1].prototypes):
            assert expected_root_component.prototypes[i].name == prototype.name
            assert expected_root_component.prototypes[i].component_instance.name == prototype.component_instance.name

        assert len(expected_root_component.delegates) == len(valid_fcdl_instance.components[-1].delegates)
        for i, delegate in enumerate(valid_fcdl_instance.components[-1].delegates):
            assert expected_root_component.delegates[i].port_type == delegate.port_type
            assert expected_root_component.delegates[i].source_port.name == delegate.source_port.name
            assert expected_root_component.delegates[i].source_port.type == delegate.source_port.type
            assert expected_root_component.delegates[i].destination_port.name == delegate.destination_port.name
            assert expected_root_component.delegates[i].destination_port.type == delegate.destination_port.type

    def test_service_component_success(self):
        transformed_trees: dict = {}
        transformed_trees[FIDL_IMPORT_FILE_PATH] = FIDL_IMPORT_FILE
        transformed_trees[FCDL_IMPORT_FILE_PATH] = FCDL_IMPORT_FILE
        valid_fcdl_instance = FCDLFile(
            file_path=ROOT_COMPONENT_FILE_PATH,
            namespace=fcdl_namespace,
            imported_files=[
                ImportedNamespace(file_path=FIDL_IMPORT_FILE_PATH, namespace=None),
                ImportedNamespace(file_path=FCDL_IMPORT_FILE_PATH, namespace=None),
            ],
        )
        fcdl_transformer = FCDLTransformer(valid_fcdl_instance)
        fcdl_transformer.transformed_trees = transformed_trees
        assert len(valid_fcdl_instance.components) == 0
        fcdl_transformer.transform(valid_service_component_tree)
        assert len(valid_fcdl_instance.components) == 1
        assert expected_service_component.name == valid_fcdl_instance.components[-1].name
        assert expected_service_component.type == valid_fcdl_instance.components[-1].type
        assert len(expected_service_component.ports) == len(valid_fcdl_instance.components[-1].ports)

        for i, port in enumerate(valid_fcdl_instance.components[-1].ports):
            assert expected_service_component.ports[i].name == port.name
            assert expected_service_component.ports[i].type == port.type
            assert expected_service_component.ports[i].interface.name == port.interface.name
            if port.type.value == "requires":
                assert expected_service_component.ports[i].cardinality == port.cardinality
            assert expected_service_component.ports[i].fully_ == port.fully_
            assert expected_service_component.ports[i].internal_ == port.internal_
            assert len(expected_service_component.ports[i].sub_selections_include) == len(port.sub_selections_include)
            assert len(expected_service_component.ports[i].sub_selections_exclude) == len(port.sub_selections_exclude)
            assert len(expected_service_component.ports[i].sub_selections_unsupported) == len(
                port.sub_selections_unsupported
            )
            for j, sub_select in enumerate(expected_service_component.ports[i].sub_selections_include):
                assert sub_select.name == port.sub_selections_include[j].name
            for j, sub_select in enumerate(expected_service_component.ports[i].sub_selections_exclude):
                assert sub_select.name == port.sub_selections_exclude[j].name
            for j, sub_select in enumerate(expected_service_component.ports[i].sub_selections_unsupported):
                assert sub_select.name == port.sub_selections_unsupported[j].name

    def test_assembly_source_port_not_found(self):
        unresolved_assemblies = [rc_missing_assembly_source]
        with pytest.raises(ValueError) as context:
            resolve_assemblies(unresolved_assemblies)
        assert str(context.value) == f"Assembly source port {unresolved_assembly_missing_source.source} not found"

    def test_assembly_destination_port_not_found(self):
        unresolved_assemblies = [rc_missing_assembly_destination]
        with pytest.raises(ValueError) as context:
            resolve_assemblies(unresolved_assemblies)
        assert (
            str(context.value) == f"Assembly destination port "
            f"{unresolved_assembly_missing_destination.destination} not found"
        )

    def test_referenced_interface_element_not_found(self):
        with pytest.raises(ValueError) as context:
            get_referenced_interface_element(interface_with_missing_elements, missing_method)
        assert (
            str(context.value)
            == f"Could not find referenced methods {next(iter(missing_method.values())).names} in interface {interface_with_missing_elements.name}."
        )

        with pytest.raises(ValueError) as context:
            get_referenced_interface_element(interface_with_missing_elements, missing_broadcast)
        assert (
            str(context.value)
            == f"Could not find referenced broadcasts {next(iter(missing_broadcast.values())).names} in interface {interface_with_missing_elements.name}."
        )

        with pytest.raises(ValueError) as context:
            get_referenced_interface_element(interface_with_missing_elements, missing_attribute)
        assert (
            str(context.value)
            == f"Could not find referenced attributes {next(iter(missing_attribute.values())).names} in interface {interface_with_missing_elements.name}."
        )

    def test_referenced_interface_not_found(self):
        transformed_trees: dict = {}
        transformed_trees[FIDL_IMPORT_FILE_PATH] = FIDL_IMPORT_FILE
        with pytest.raises(ValueError) as context:
            get_referenced_interface(missing_interface, FIDL_IMPORT_FILE, transformed_trees)
        assert f"Could not find referenced interface {missing_interface}" in str(context.value)

    def test_more_than_one_referenced_interface_found(self):
        transformed_trees: dict = {}
        transformed_trees[FIDL_IMPORT_FILE_PATH] = FIDL_IMPORT_FILE
        transformed_trees[DUPLICATE_INTERFACE_FIDL_IMPORT_FILE_PATH] = DUPLICATE_INTERFACE_FIDL_IMPORT_FILE
        import_name_space = ImportedNamespace(file_path=DUPLICATE_INTERFACE_FIDL_IMPORT_FILE_PATH, namespace=None)
        FCDL_IMPORT_FILE.imported_files.append(import_name_space)
        with pytest.raises(RuntimeError) as context:
            get_referenced_interface(more_than_one_reference_interface, FCDL_IMPORT_FILE, transformed_trees)
        assert f"name clash for referenced interface {more_than_one_reference_interface}" in str(context.value)
        FCDL_IMPORT_FILE.imported_files.remove(import_name_space)

    def test_invalid_extends_device_component(self):
        transformed_trees: dict = {}
        transformed_trees[FIDL_IMPORT_FILE_PATH] = FIDL_IMPORT_FILE
        transformed_trees[FCDL_IMPORT_FILE_PATH] = FCDL_IMPORT_FILE
        with pytest.raises(ValueError) as context:
            resolve_component_extension([missing_base_component], FCDL_IMPORT_FILE, transformed_trees)
        assert "Could not find extended component" in str(context.value)

    def test_condition_set_pass(self):
        transformed_trees: dict = {}
        transformed_trees[FIDL_IMPORT_FILE_PATH] = FIDL_IMPORT_FILE
        valid_fcdl_instance = FCDLFile(
            file_path=CONDITION_SET_PASS_FILE_PATH,
            namespace=fcdl_namespace,
            imported_files=[
                ImportedNamespace(file_path=FIDL_IMPORT_FILE_PATH, namespace=None),
            ],
        )
        fcdl_transformer = FCDLTransformer(valid_fcdl_instance)
        fcdl_transformer.transformed_trees = transformed_trees

        fcdl_transformer.transform(valid_condition_set_component_tree)

        comp = valid_fcdl_instance.components[0]
        # Source keeps an annotation to verify parser acceptance; the transformer still ignores it.
        assert comp.annotations == []
        assert comp.condition == expected_condition_set_component.condition

        for i, port in enumerate(comp.ports):
            assert port.condition == expected_condition_set_component.ports[i].condition

    def _make_fail_transformer(self, file_path, transformed_trees):
        fcdl_instance = FCDLFile(
            file_path=file_path,
            namespace=fcdl_namespace,
            imported_files=[ImportedNamespace(file_path=FIDL_IMPORT_FILE_PATH, namespace=None)],
        )
        transformer = FCDLTransformer(fcdl_instance)
        transformer.transformed_trees = transformed_trees
        return transformer

    def test_condition_set_fail_no_parent(self):
        transformed_trees = {FIDL_IMPORT_FILE_PATH: FIDL_IMPORT_FILE}
        transformer = self._make_fail_transformer(CONDITION_SET_FAIL_NO_PARENT_PATH, transformed_trees)
        with pytest.raises(VisitError) as exc_info:
            transformer.transform(fail_no_parent_tree)
        assert isinstance(exc_info.value.orig_exc, ValueError)
        assert "Condition set violation" in str(exc_info.value.orig_exc)

    def test_condition_set_fail_child_superset(self):
        transformed_trees = {FIDL_IMPORT_FILE_PATH: FIDL_IMPORT_FILE}
        transformer = self._make_fail_transformer(CONDITION_SET_FAIL_CHILD_SUPERSET_PATH, transformed_trees)
        with pytest.raises(VisitError) as exc_info:
            transformer.transform(fail_child_superset_tree)
        assert isinstance(exc_info.value.orig_exc, ValueError)
        assert "Condition set violation" in str(exc_info.value.orig_exc)

    def test_condition_set_fail_disjoint(self):
        transformed_trees = {FIDL_IMPORT_FILE_PATH: FIDL_IMPORT_FILE}
        transformer = self._make_fail_transformer(CONDITION_SET_FAIL_DISJOINT_PATH, transformed_trees)
        with pytest.raises(VisitError) as exc_info:
            transformer.transform(fail_disjoint_tree)
        assert isinstance(exc_info.value.orig_exc, ValueError)
        assert "Condition set violation" in str(exc_info.value.orig_exc)

    def test_condition_set_fail_partial_overlap(self):
        transformed_trees = {FIDL_IMPORT_FILE_PATH: FIDL_IMPORT_FILE}
        transformer = self._make_fail_transformer(CONDITION_SET_FAIL_PARTIAL_OVERLAP_PATH, transformed_trees)
        with pytest.raises(VisitError) as exc_info:
            transformer.transform(fail_partial_overlap_tree)
        assert isinstance(exc_info.value.orig_exc, ValueError)
        assert "Condition set violation" in str(exc_info.value.orig_exc)


if __name__ == "__main__":
    sys.exit(pytest.main(args=["-vv", __file__]))
