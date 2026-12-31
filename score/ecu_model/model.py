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

from __future__ import annotations

import pickle
from typing import TYPE_CHECKING, Any, ClassVar
from uuid import UUID, uuid4

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
)

from score.ecu_model.model_category import ModelCategory

if TYPE_CHECKING:
    from score.ecu_model.architecture.ecu import Ecu
    from score.ecu_model.communication.binding import NetworkKind
    from score.ecu_model.communication.service_interface import ServiceInterface
    from score.ecu_model.data_types.common import DataTypeBase


class ModelRegistry:
    """
    This class provides a registry for categorized RegisteredModelElement instances. DataTypeBase and ServiceInterface
    models are tracked to ensure uniqueness and to make them resolvable by their identifier for the whole lifetime of
    the process.
    Future extensions, additional post-initialization, validation, etc. actions can be implemented here.
    """

    Category = ModelCategory

    elements: ClassVar[dict[str, dict[UUID, RegisteredModelElement]]] = {}

    @classmethod
    def _category_for(cls, element: RegisteredModelElement) -> ModelCategory | None:
        """Return the supported category declared by the element's model class."""
        category = getattr(type(element), "category", None)
        return category if isinstance(category, ModelCategory) else None

    @classmethod
    def register(cls, element: RegisteredModelElement) -> None:
        """
        Register a model element by its unique identifier.

        Args:
            element: Model element to register.

        Raises:
            TypeError: If the object is not a RegisteredModelElement.
            ValueError: If an element with the same ID already exists in the registry.

        Registered model elements without a supported category are not stored.
        """
        if not isinstance(element, RegisteredModelElement):
            raise TypeError(f"Expected instance of RegisteredModelElement, got {type(element).__name__}")
        category = cls._category_for(element)
        if category is None:
            return
        if any(element.id in category_elements for category_elements in ModelRegistry.elements.values()):
            raise ValueError(f"Duplicate instance {str(element)}")
        ModelRegistry.elements.setdefault(category.value, {})[element.id] = element

    @classmethod
    def get_all_elements(cls) -> dict[UUID, RegisteredModelElement]:
        """Return a flat snapshot of all registered elements keyed by UUID."""
        return {identity: element for category in cls.elements.values() for identity, element in category.items()}

    @classmethod
    def get_all_datatypes(cls) -> dict[UUID, DataTypeBase]:
        """Return a snapshot of all registered data type definitions."""
        elements = cls.elements.get(ModelCategory.DATA_TYPES.value, {})
        return dict(elements)

    @classmethod
    def get_all_service_interfaces(cls, *, network: NetworkKind | None = None) -> dict[UUID, ServiceInterface]:
        """Return a snapshot of deployed service interfaces, optionally filtered by network."""
        elements = cls.elements.get(ModelCategory.SERVICE_INTERFACES.value, {})
        if network is None:
            return dict(elements)

        return {
            identity: element
            for identity, element in elements.items()
            if element.deployment_binding is not None and element.deployment_binding.network == network
        }

    @classmethod
    def get_all_parsed_file_graphs(cls) -> dict[UUID, RegisteredModelElement]:
        """Return a snapshot of registered parsed file graphs."""
        elements = cls.elements.get(ModelCategory.PARSED_FILE_GRAPHS.value, {})
        return dict(elements)

    @classmethod
    def get_all_ecus(cls) -> dict[UUID, Ecu]:
        """Return a snapshot of registered ECUs."""
        elements = cls.elements.get(ModelCategory.ECUS.value, {})
        return dict(elements)

    @classmethod
    def serialize(cls) -> bytes:
        """
        Pickle every registered model element, grouped by its class category.
        """
        return pickle.dumps(ModelRegistry.elements, protocol=pickle.HIGHEST_PROTOCOL)

    @classmethod
    def deserialize(cls, data: bytes, *, validate_model: bool = False) -> int:
        """
        Replace the registry with a previously serialized one and return the number of restored elements.

        Args:
            data: Payload produced by serialize().
            validate_model: If true, validate the serialized model structure and entries before replacing the current registry.
        """
        restored = pickle.loads(data)
        if validate_model:
            cls._validate_serialized_registry(restored)
        # Replacing the contents rather than the dict itself keeps existing references to the registry valid.
        ModelRegistry.elements.clear()
        ModelRegistry.elements.update(restored)
        return sum(len(category_elements) for category_elements in restored.values())

    @classmethod
    def _validate_serialized_registry(cls, restored: object) -> None:
        """Validate registry categories and ensure each key matches its registered element."""
        if not isinstance(restored, dict):
            raise TypeError("Serialized model registry must be a category mapping")

        seen_ids: set[UUID] = set()
        for category_name, category_elements in restored.items():
            if not isinstance(category_name, str):
                raise TypeError("Serialized model registry category names must be strings")
            try:
                category = ModelCategory(category_name)
            except ValueError as error:
                raise ValueError(f"Unsupported model registry category: {category_name}") from error
            if not isinstance(category_elements, dict):
                raise TypeError(f"Serialized model registry category {category_name!r} must map IDs to elements")
            for identity, element in category_elements.items():
                if not isinstance(identity, UUID):
                    raise TypeError(f"Model registry keys in {category_name!r} must be UUIDs")
                if not isinstance(element, RegisteredModelElement):
                    raise TypeError(f"Model registry entry {identity} is not a RegisteredModelElement")
                if identity != element.id:
                    raise ValueError(f"Model registry key {identity} does not match element ID {element.id}")
                if cls._category_for(element) is not category:
                    raise ValueError(f"Model registry entry {identity} is stored under the wrong category")
                if identity in seen_ids:
                    raise ValueError(f"Duplicate model registry ID: {identity}")
                seen_ids.add(identity)


class ModelElement(BaseModel):
    """Base class providing common fields and behavior for model elements.

    Inheriting from this class does not automatically register instances in ModelRegistry.
    Inherit from RegisteredModelElement when automatic registration is required.
    """

    model_config = ConfigDict(
        validate_assignment=True,
    )

    id: UUID = Field(default_factory=uuid4, description="Unique identifier of the model element")
    description: str = Field(default="", description="Human-readable description of the model element")

    def __str__(self) -> str:
        return f"{self.__class__.__name__}(id={self.id}, description={self.description})"


class RegisteredModelElement(ModelElement, ModelRegistry):
    """A model element auto-registered when subclasses declare category: ClassVar[ModelCategory]."""

    def model_post_init(self, context: Any, /) -> None:
        """Register the element after its fields have been validated."""
        super().model_post_init(context)
        ModelRegistry.register(self)
