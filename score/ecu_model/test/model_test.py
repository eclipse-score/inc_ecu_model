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

import pickle
import unittest
from typing import ClassVar
from unittest.mock import patch
from uuid import UUID, uuid4

from pydantic import ValidationError

from score.ecu_model.common.version import Version
from score.ecu_model.communication.binding import CommunicationBinding, NetworkKind, ProtocolKind
from score.ecu_model.communication.service_interface import InterfaceDefinition, ServiceInterface
from score.ecu_model.model import ModelElement, ModelRegistry, RegisteredModelElement
from score.ecu_model.model_category import ModelCategory


class _RegisteredTestElement(RegisteredModelElement):
    """Concrete registry element for exercising supported category behavior."""

    category: ClassVar[ModelCategory] = ModelCategory.DATA_TYPES


class _ParsedFileGraphTestElement(RegisteredModelElement):
    """Test element in the parsed file graph category."""

    category: ClassVar[ModelCategory] = ModelCategory.PARSED_FILE_GRAPHS


class TestModelElement(unittest.TestCase):
    def test_identity_and_description_are_retained_without_registration(self) -> None:
        identity = uuid4()
        model_object = ModelElement(id=identity, description="Owned model object")

        self.assertEqual(model_object.id, identity)
        self.assertEqual(model_object.description, "Owned model object")
        self.assertNotIn(identity, ModelRegistry.get_all_elements())
        self.assertEqual(str(model_object), f"ModelElement(id={identity}, description=Owned model object)")

    def test_assignment_is_validated_without_registration(self) -> None:
        model_object = ModelElement()
        self.assertIsInstance(model_object.id, UUID)
        self.assertEqual(model_object.description, "")

        model_object.description = "updated"

        self.assertEqual(model_object.description, "updated")
        with self.assertRaises(ValidationError):
            model_object.id = "not-a-uuid"
        self.assertNotIn(model_object.id, ModelRegistry.get_all_elements())


class TestModelRegistry(unittest.TestCase):
    def test_parsed_file_graph_query_returns_a_snapshot(self) -> None:
        with patch.object(ModelRegistry, "elements", {}):
            self.assertEqual(ModelRegistry.get_all_parsed_file_graphs(), {})
            design = _ParsedFileGraphTestElement()

            self.assertEqual(ModelRegistry.get_all_parsed_file_graphs(), {design.id: design})
            snapshot = ModelRegistry.get_all_parsed_file_graphs()
            snapshot.clear()
            self.assertEqual(ModelRegistry.get_all_parsed_file_graphs(), {design.id: design})

    def test_service_interface_queries_filter_network_without_changing_registry(self) -> None:
        with patch.object(ModelRegistry, "elements", {}):
            self.assertEqual(ModelRegistry.get_all_service_interfaces(), {})
            self.assertEqual(ModelRegistry.get_all_service_interfaces(network=NetworkKind.SOMEIP), {})
            design = InterfaceDefinition(name="API", version=Version())
            bindings = (
                CommunicationBinding(protocol=ProtocolKind.ARA_COM, network=NetworkKind.SOMEIP),
                CommunicationBinding(protocol=ProtocolKind.MW_COM, network=NetworkKind.SOMEIP),
                CommunicationBinding(protocol=ProtocolKind.MW_COM, network=NetworkKind.IPC),
                None,
            )
            services = [
                ServiceInterface(name=f"Service{index}", design_element=design, deployment_binding=binding)
                for index, binding in enumerate(bindings)
            ]
            expected = {service.id: service for service in services}
            self.assertEqual(ModelRegistry.get_all_service_interfaces(), expected)
            self.assertEqual(ModelRegistry.get_all_service_interfaces(network=None), expected)
            someip = ModelRegistry.get_all_service_interfaces(network=NetworkKind.SOMEIP)
            self.assertEqual(someip, {service.id: service for service in services[:2]})
            self.assertEqual(
                ModelRegistry.get_all_service_interfaces(network=NetworkKind.IPC),
                {services[2].id: services[2]},
            )
            someip.clear()
            snapshot = ModelRegistry.get_all_service_interfaces()
            snapshot.clear()
            self.assertEqual(ModelRegistry.get_all_service_interfaces(), expected)

    def test_root_instantiation_succeeds(self) -> None:
        root = ModelRegistry()
        self.assertIsInstance(root, ModelRegistry)

    def test_root_instance_is_not_registered(self) -> None:
        root = ModelRegistry()
        self.assertNotIn(root, ModelRegistry.get_all_elements().values())

    def test_registration_rejects_an_owned_model_object(self) -> None:
        model_object = ModelElement()

        self.assertRaises(TypeError, ModelRegistry.register, model_object)
        self.assertNotIn(model_object.id, ModelRegistry.get_all_elements())


class TestRegisteredModelElement(unittest.TestCase):
    def test_default_fields(self) -> None:
        element = RegisteredModelElement()
        self.assertIsInstance(element.id, UUID)
        self.assertEqual(element.description, "")

    def test_custom_description(self) -> None:
        element = RegisteredModelElement(description="Another test element")
        self.assertEqual(element.description, "Another test element")

    def test_registered_in_the_registry(self) -> None:
        element = _RegisteredTestElement()
        self.assertIsInstance(element, ModelElement)
        self.assertIs(ModelRegistry.elements[ModelCategory.DATA_TYPES.value][element.id], element)

    def test_duplicate_id_raises_validation_error(self) -> None:
        shared_id = uuid4()
        _RegisteredTestElement(id=shared_id)
        with self.assertRaises(ValidationError):
            _RegisteredTestElement(id=shared_id)

    def test_str_representation(self) -> None:
        element = RegisteredModelElement(description="desc")
        self.assertEqual(str(element), f"RegisteredModelElement(id={element.id}, description=desc)")

    def test_assignment_is_validated(self) -> None:
        element = RegisteredModelElement()
        element.description = "updated"
        self.assertEqual(element.description, "updated")

    def test_invalid_assignment_raises_validation_error(self) -> None:
        element = RegisteredModelElement()
        with self.assertRaises(ValidationError):
            element.id = "not-a-uuid"


class TestSerialization(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_registry = dict(ModelRegistry.elements)
        ModelRegistry.elements.clear()

    def tearDown(self) -> None:
        ModelRegistry.elements.clear()
        ModelRegistry.elements.update(self._saved_registry)

    def test_round_trip_restores_all_elements(self) -> None:
        elements = [_RegisteredTestElement(description="first"), _RegisteredTestElement(description="second")]
        blob = ModelRegistry.serialize()
        ModelRegistry.elements.clear()

        self.assertEqual(ModelRegistry.deserialize(blob), 2)
        for element in elements:
            restored = ModelRegistry.elements[ModelCategory.DATA_TYPES.value][element.id]
            self.assertIsNot(restored, element)
            self.assertEqual(restored.description, element.description)

    def test_registered_model_element_retains_inherited_registry_operations(self) -> None:
        element = _RegisteredTestElement(description="registered model object")
        blob = _RegisteredTestElement.serialize()
        ModelRegistry.elements.clear()

        self.assertEqual(_RegisteredTestElement.deserialize(blob), 1)
        self.assertEqual(
            ModelRegistry.elements[ModelCategory.DATA_TYPES.value][element.id].description, element.description
        )

    def test_deserialize_detaches_pre_existing_instances(self) -> None:
        original = _RegisteredTestElement(description="original")
        blob = ModelRegistry.serialize()
        squatter = _RegisteredTestElement(description="squatter")
        ModelRegistry.elements[ModelCategory.DATA_TYPES.value][original.id] = squatter

        ModelRegistry.deserialize(blob)

        restored = ModelRegistry.elements[ModelCategory.DATA_TYPES.value][original.id]
        self.assertEqual(restored.description, "original")
        self.assertIsNot(restored, original)

    def test_deserialize_drops_elements_absent_from_the_payload(self) -> None:
        blob = ModelRegistry.serialize()
        orphan = _RegisteredTestElement()

        ModelRegistry.deserialize(blob)

        self.assertNotIn(orphan.id, ModelRegistry.get_all_elements())

    def test_malformed_payload_is_rejected(self) -> None:
        with self.assertRaises(TypeError):
            ModelRegistry.deserialize(pickle.dumps(["not a registry"]), validate_model=True)

    def test_deserialize_validation_is_opt_in(self) -> None:
        model_object = ModelElement()
        payload = pickle.dumps({"data_types": {model_object.id: model_object}})

        self.assertEqual(ModelRegistry.deserialize(payload), 1)
        restored = ModelRegistry.elements["data_types"][model_object.id]
        self.assertIsInstance(restored, ModelElement)
        with self.assertRaises(TypeError):
            ModelRegistry.deserialize(payload, validate_model=True)
        self.assertIs(ModelRegistry.elements["data_types"][model_object.id], restored)

    def test_deserialize_rejects_an_owned_model_object_as_a_registry_entry(self) -> None:
        model_object = ModelElement()
        payload = pickle.dumps({"data_types": {model_object.id: model_object}})

        with self.assertRaises(TypeError):
            ModelRegistry.deserialize(payload, validate_model=True)
        self.assertNotIn(model_object.id, ModelRegistry.get_all_elements())


if __name__ == "__main__":
    unittest.main()
