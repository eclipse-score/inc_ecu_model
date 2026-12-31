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

import json
import unittest
from datetime import timedelta

from pydantic import ValidationError

from score.ecu_model.architecture.activity import Activity
from score.ecu_model.architecture.application import Application
from score.ecu_model.architecture.chain import Chain, ChainNode
from score.ecu_model.architecture.ecu import Ecu
from score.ecu_model.data_types.identifier import Identifier, QualifiedName
from score.ecu_model.model import ModelRegistry


class TestEcu(unittest.TestCase):
    def setUp(self) -> None:
        ModelRegistry.elements.clear()

    def _application(self, name: str = "DrivingApp") -> Application:
        return Application(name=name, activities=[Activity(name="SpeedLimiter")])

    def test_ecu_groups_applications(self) -> None:
        application = self._application()
        ecu = Ecu(
            name="AdpEcu",
            namespace=QualifiedName(("adp", "platform")),
            description="Automated driving platform ECU",
            applications=[application],
            deployment_properties={"variant": "high"},
        )

        self.assertEqual(ecu.name.as_str, "AdpEcu")
        self.assertEqual(ecu.fully_qualified_name, "adp.platform.AdpEcu")
        self.assertIs(ecu.applications[0], application)
        self.assertEqual(ecu.deployment_properties, {"variant": "high"})

    def test_ecu_defaults(self) -> None:
        ecu = Ecu(name="AdpEcu", applications=[self._application()])

        self.assertEqual(ecu.fully_qualified_name, "AdpEcu")
        self.assertEqual(ecu.deployment_properties, {})

    def test_ecu_allows_no_applications(self) -> None:
        ecu = Ecu(name="AdpEcu", applications=[])

        self.assertEqual(ecu.applications, [])

    def test_ecu_is_registered_and_serializable_without_applications(self) -> None:
        ecu = Ecu(name="AdpEcu", applications=[], deployment_properties={"AgingRequiresTestedCycle": True})

        self.assertEqual(ModelRegistry.get_all_ecus(), {ecu.id: ecu})
        serialized = ModelRegistry.serialize()
        ModelRegistry.elements.clear()
        self.assertEqual(ModelRegistry.deserialize(serialized, validate_model=True), 1)

        restored = next(iter(ModelRegistry.get_all_ecus().values()))
        self.assertEqual(restored.fully_qualified_name, ecu.fully_qualified_name)
        self.assertEqual(restored.deployment_properties, ecu.deployment_properties)

    def test_ecu_rejects_duplicate_application_names(self) -> None:
        existing = Ecu(name="AdpEcu", applications=[])
        with self.assertRaises(ValidationError):
            Ecu(name="AdpEcu", applications=[self._application(), self._application()])
        self.assertEqual(ModelRegistry.get_all_ecus(), {existing.id: existing})

    def test_ecu_model_validate_does_not_register_invalid_ecu(self) -> None:
        application = self._application()
        with self.assertRaises(ValidationError):
            Ecu.model_validate({"name": "AdpEcu", "applications": [application, application]})
        self.assertEqual(ModelRegistry.get_all_ecus(), {})

        data = {"name": "AdpEcu", "applications": [application.model_dump(mode="json")] * 2}
        with self.assertRaises(ValidationError):
            Ecu.model_validate_json(json.dumps(data))
        self.assertEqual(ModelRegistry.get_all_ecus(), {})

    def test_model_construct_checks_ecu_invariants_before_registration(self) -> None:
        application = self._application()
        with self.assertRaisesRegex(ValueError, "application names must be unique"):
            Ecu.model_construct(name=Identifier("Invalid"), applications=[application, application])
        self.assertEqual(ModelRegistry.get_all_ecus(), {})

        valid = Ecu.model_construct(name=Identifier("Valid"), applications=[])
        self.assertIs(ModelRegistry.get_all_ecus()[valid.id], valid)

    def test_ecu_still_validates_application_assignment(self) -> None:
        application = self._application()
        ecu = Ecu(name="AdpEcu", applications=[application])

        with self.assertRaises(ValidationError):
            ecu.applications = [application, application]

    def test_ecu_accepts_applications_with_equal_names_in_different_namespaces(self) -> None:
        driving = Application(
            name="DrivingApp",
            namespace=QualifiedName(("adp", "driving")),
            activities=[Activity(name="SpeedLimiter")],
        )
        parking = Application(
            name="DrivingApp",
            namespace=QualifiedName(("adp", "parking")),
            activities=[Activity(name="SlotFinder")],
        )

        ecu = Ecu(name="AdpEcu", applications=[driving, parking])

        self.assertEqual(len(ecu.applications), 2)

    def test_ecu_rejects_blank_deployment_property_names(self) -> None:
        with self.assertRaises(ValidationError):
            Ecu(name="AdpEcu", applications=[self._application()], deployment_properties={"  ": "value"})


class TestEcuChains(unittest.TestCase):
    def setUp(self) -> None:
        ModelRegistry.elements.clear()

    def _chain(self, name: str, application: Application) -> Chain:
        return Chain(
            name=name,
            cycle_time=timedelta(milliseconds=100),
            applications=[application],
            nodes=[ChainNode(activity=activity) for activity in application.activities],
        )

    def test_ecu_defaults_to_no_chains(self) -> None:
        ecu = Ecu(name="AdpEcu", applications=[Application(name="DrivingApp", activities=[Activity(name="A")])])

        self.assertEqual(ecu.chains, [])

    def test_ecu_accepts_one_chain_per_application(self) -> None:
        sensing = Application(name="SensingApp", activities=[Activity(name="Sensor")])
        planning = Application(name="PlanningApp", activities=[Activity(name="Planner")])

        ecu = Ecu(
            name="AdpEcu",
            applications=[sensing, planning],
            chains=[self._chain("FastChain", sensing), self._chain("SlowChain", planning)],
        )

        self.assertEqual(len(ecu.chains), 2)

    def test_ecu_rejects_an_application_in_multiple_chains(self) -> None:
        sensing = Application(name="SensingApp", activities=[Activity(name="Sensor")])

        with self.assertRaises(ValidationError) as context:
            Ecu(
                name="AdpEcu",
                applications=[sensing],
                chains=[self._chain("FastChain", sensing), self._chain("SlowChain", sensing)],
            )
        self.assertIn("is part of multiple chains", str(context.exception))
        self.assertEqual(ModelRegistry.get_all_ecus(), {})

    def test_ecu_rejects_a_chain_referencing_a_foreign_application(self) -> None:
        deployed = Application(name="SensingApp", activities=[Activity(name="Sensor")])
        foreign = Application(name="PlanningApp", activities=[Activity(name="Planner")])

        with self.assertRaises(ValidationError) as context:
            Ecu(name="AdpEcu", applications=[deployed], chains=[self._chain("SlowChain", foreign)])
        self.assertIn("which is not deployed on this ECU", str(context.exception))
        self.assertEqual(ModelRegistry.get_all_ecus(), {})

    def test_ecu_rejects_duplicate_chain_names(self) -> None:
        sensing = Application(name="SensingApp", activities=[Activity(name="Sensor")])
        planning = Application(name="PlanningApp", activities=[Activity(name="Planner")])

        with self.assertRaises(ValidationError) as context:
            Ecu(
                name="AdpEcu",
                applications=[sensing, planning],
                chains=[self._chain("FastChain", sensing), self._chain("FastChain", planning)],
            )
        self.assertIn("chain names must be unique", str(context.exception))
        self.assertEqual(ModelRegistry.get_all_ecus(), {})


if __name__ == "__main__":
    unittest.main()
