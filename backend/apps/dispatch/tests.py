from datetime import date, timedelta
from unittest.mock import patch

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.dispatch.models import DispatchRun
from apps.dispatch.routing import RouteResult
from apps.pickups.models import PickupRequest
from apps.psp.models import PSPCompany, PSPStaffProfile, PSPZoneAssignment
from apps.zones.models import Estate, LGA, Zone


class PickupAndDispatchWorkflowTests(APITestCase):
    def setUp(self):
        self.lga = LGA.objects.create(name="Eti-Osa", code="ETIOSA")
        self.zone = Zone.objects.create(lga=self.lga, name="Lekki Phase 1", code="LEKKI-1")
        self.estate = Estate.objects.create(
            zone=self.zone,
            name="Admiralty Estate",
            address="Admiralty Way, Lekki",
            center_lat="6.447400",
            center_lng="3.472300",
        )
        self.psp = PSPCompany.objects.create(
            name="EkoClean Ltd",
            lawma_license_no="LAWMA-001",
            contact_phone="+2348000000001",
            contact_email="ops@ekoclean.ng",
            depot_lat="6.450000",
            depot_lng="3.430000",
        )
        PSPZoneAssignment.objects.create(
            psp=self.psp,
            zone=self.zone,
            effective_from=date.today() - timedelta(days=7),
            is_active=True,
        )

        self.manager_user = User.objects.create_user(
            email="mgr@ekoclean.ng",
            password="Password123!",
            first_name="Chidi",
            last_name="Obi",
            role=User.Role.PSP_MANAGER,
        )
        self.manager_profile = PSPStaffProfile.objects.create(
            user=self.manager_user,
            psp=self.psp,
            staff_role=PSPStaffProfile.StaffRole.MANAGER,
        )

        self.driver_user = User.objects.create_user(
            email="drv@ekoclean.ng",
            password="Password123!",
            first_name="Tunde",
            last_name="Bakare",
            role=User.Role.DRIVER,
        )
        self.driver_profile = PSPStaffProfile.objects.create(
            user=self.driver_user,
            psp=self.psp,
            staff_role=PSPStaffProfile.StaffRole.DRIVER,
            vehicle_plate="LAG-101-AA",
        )

    def test_end_to_end_resident_psp_driver_flow(self):
        # 1. Resident registers
        register_res = self.client.post(
            reverse("auth-register"),
            {
                "email": "ada@lekki.ng",
                "password": "Password123!",
                "first_name": "Ada",
                "last_name": "Nwachukwu",
                "estate_id": self.estate.id,
                "unit_label": "Plot 12",
            },
            format="json",
        )
        self.assertEqual(register_res.status_code, status.HTTP_201_CREATED)

        # 2. Resident logs in and requests a pickup
        login_res = self.client.post(
            reverse("auth-login"),
            {"email": "ada@lekki.ng", "password": "Password123!"},
            format="json",
        )
        self.assertEqual(login_res.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {login_res.data['access']}")

        pickup_res = self.client.post(
            reverse("pickup-request-list"),
            {
                "waste_type": "general",
                "bag_count_est": 4,
                "preferred_date": str(date.today() + timedelta(days=1)),
                "time_window": "08:00-12:00",
                "notes": "By the gatehouse",
            },
            format="json",
        )
        self.assertEqual(pickup_res.status_code, status.HTTP_201_CREATED)
        pickup_id = pickup_res.data["id"]
        self.assertEqual(pickup_res.data["psp"], self.psp.id)
        self.assertEqual(pickup_res.data["status"], PickupRequest.Status.PENDING)

        # 3. PSP manager creates a dispatch run with OSRM provider mocked
        self.client.force_authenticate(user=self.manager_user)
        mocked_route = RouteResult(
            geojson={"type": "LineString", "coordinates": [[3.43, 6.45], [3.4723, 6.4474]]},
            distance_m=5200.0,
            duration_s=620.0,
            steps=[{"name": "Admiralty Way", "distance_m": 5200.0, "duration_s": 620.0}],
            provider="osrm",
        )
        with patch(
            "apps.dispatch.routing.OSRMRoutingProvider.calculate_route",
            return_value=mocked_route,
        ):
            run_res = self.client.post(
                reverse("dispatch-run-list"),
                {
                    "driver_id": self.driver_profile.id,
                    "zone_id": self.zone.id,
                    "run_date": str(date.today() + timedelta(days=1)),
                    "pickup_ids": [pickup_id],
                },
                format="json",
            )
        self.assertEqual(run_res.status_code, status.HTTP_201_CREATED)
        run_id = run_res.data["id"]
        stop_id = run_res.data["stops"][0]["id"]
        self.assertEqual(run_res.data["total_distance_m"], 5200.0)

        # 4. Driver updates location (manual static & dynamic GPS) and progresses stop
        self.client.force_authenticate(user=self.driver_user)
        loc_res = self.client.post(
            reverse("dispatch-run-update-location", args=[run_id]),
            {"lat": "6.448100", "lng": "3.470100", "source": "manual"},
            format="json",
        )
        self.assertEqual(loc_res.status_code, status.HTTP_200_OK)
        self.assertEqual(loc_res.data["location_source"], "manual")

        for next_status in ("en_route", "arrived", "collected"):
            stop_res = self.client.post(
                reverse("dispatch-stop-update-status", args=[stop_id]),
                {"status": next_status, "driver_notes": f"Marked {next_status}"},
                format="json",
            )
            self.assertEqual(stop_res.status_code, status.HTTP_200_OK)

        run = DispatchRun.objects.get(id=run_id)
        pickup = PickupRequest.objects.get(id=pickup_id)
        self.assertEqual(run.status, DispatchRun.Status.COMPLETED)
        self.assertEqual(pickup.status, PickupRequest.Status.COLLECTED)
        self.assertTrue(AuditLog.objects.filter(action="dispatch.run_created").exists())
        self.assertTrue(AuditLog.objects.filter(action="dispatch.location_updated").exists())
        self.assertTrue(AuditLog.objects.filter(action="pickup.collected").exists())

        # 5. Pickup timeline returns chronological events
        timeline_res = self.client.get(reverse("pickup-request-timeline", args=[pickup_id]))
        self.assertEqual(timeline_res.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(timeline_res.data), 4)
