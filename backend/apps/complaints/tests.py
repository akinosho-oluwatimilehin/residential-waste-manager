from datetime import date, timedelta

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import ResidentProfile, User
from apps.audit.models import AuditLog
from apps.complaints.models import Complaint
from apps.pickups.models import PickupRequest
from apps.psp.models import PSPCompany, PSPStaffProfile, PSPZoneAssignment
from apps.zones.models import Estate, LGA, Zone


class ZoneOverlapAndComplaintsTests(APITestCase):
    def setUp(self):
        self.lga = LGA.objects.create(name="Surulere", code="SURU")
        self.zone = Zone.objects.create(lga=self.lga, name="Bode Thomas", code="SURU-BT")
        self.other_zone = Zone.objects.create(lga=self.lga, name="Aguda", code="SURU-AG")
        self.estate = Estate.objects.create(
            zone=self.zone,
            name="Bode Thomas Estate",
            address="Bode Thomas St",
            center_lat="6.497200",
            center_lng="3.356900",
        )
        self.psp1 = PSPCompany.objects.create(
            name="CleanLagos PSP",
            lawma_license_no="LAWMA-100",
            contact_phone="+2348011111111",
            contact_email="psp1@lagos.ng",
        )
        self.psp2 = PSPCompany.objects.create(
            name="GreenCity PSP",
            lawma_license_no="LAWMA-200",
            contact_phone="+2348022222222",
            contact_email="psp2@lagos.ng",
        )
        PSPZoneAssignment.objects.create(
            psp=self.psp1,
            zone=self.zone,
            effective_from=date.today() - timedelta(days=5),
            is_active=True,
        )
        PSPZoneAssignment.objects.create(
            psp=self.psp2,
            zone=self.other_zone,
            effective_from=date.today() - timedelta(days=5),
            is_active=True,
        )

        self.admin = User.objects.create_superuser(
            email="admin@test.ng",
            password="Password123!",
            first_name="Admin",
            last_name="User",
        )
        self.manager = User.objects.create_user(
            email="mgr@psp1.ng",
            password="Password123!",
            first_name="Mgr",
            last_name="One",
            role=User.Role.PSP_MANAGER,
        )
        PSPStaffProfile.objects.create(
            user=self.manager,
            psp=self.psp1,
            staff_role=PSPStaffProfile.StaffRole.MANAGER,
        )
        self.resident_user = User.objects.create_user(
            email="res@suru.ng",
            password="Password123!",
            first_name="Kemi",
            last_name="Ojo",
            role=User.Role.RESIDENT,
        )
        self.resident = ResidentProfile.objects.create(
            user=self.resident_user,
            estate=self.estate,
            unit_label="Flat 3",
        )

    def test_zone_assignment_blocks_territorial_overlap(self):
        self.client.force_authenticate(user=self.admin)
        res = self.client.post(
            reverse("psp-zone-assignment-list"),
            {
                "psp": self.psp2.id,
                "zone": self.zone.id,
                "effective_from": str(date.today()),
                "is_active": True,
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pickup_rejects_psp_outside_resident_zone(self):
        self.client.force_authenticate(user=self.resident_user)
        res = self.client.post(
            reverse("pickup-request-list"),
            {
                "psp": self.psp2.id,
                "waste_type": "general",
                "bag_count_est": 2,
                "preferred_date": str(date.today() + timedelta(days=1)),
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_complaint_workflow_and_monitoring_report(self):
        pickup = PickupRequest.objects.create(
            resident=self.resident,
            estate=self.estate,
            zone=self.zone,
            psp=self.psp1,
            preferred_date=date.today(),
            pickup_lat="6.497200",
            pickup_lng="3.356900",
            status=PickupRequest.Status.COLLECTED,
        )

        # Resident submits complaint
        self.client.force_authenticate(user=self.resident_user)
        c_res = self.client.post(
            reverse("complaint-list"),
            {
                "pickup_request": pickup.id,
                "category": "missed_pickup",
                "subject": "Bin left behind",
                "description": "One bag was left outside the gate.",
            },
            format="json",
        )
        self.assertEqual(c_res.status_code, status.HTTP_201_CREATED)
        cid = c_res.data["id"]
        self.assertEqual(c_res.data["psp"], self.psp1.id)

        # PSP manager resolves, cannot close directly
        self.client.force_authenticate(user=self.manager)
        forbidden_close = self.client.post(
            reverse("complaint-respond", args=[cid]),
            {"status": "closed", "resolution_notes": "Closing"},
            format="json",
        )
        self.assertEqual(forbidden_close.status_code, status.HTTP_403_FORBIDDEN)

        resolve_res = self.client.post(
            reverse("complaint-respond", args=[cid]),
            {"status": "resolved", "resolution_notes": "Dispatched sweep team."},
            format="json",
        )
        self.assertEqual(resolve_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Complaint.objects.get(id=cid).status, Complaint.Status.RESOLVED)

        # Admin closes complaint and views report + CSV export
        self.client.force_authenticate(user=self.admin)
        close_res = self.client.post(
            reverse("complaint-respond", args=[cid]),
            {"status": "closed", "resolution_notes": "Verified with resident."},
            format="json",
        )
        self.assertEqual(close_res.status_code, status.HTTP_200_OK)

        report_res = self.client.get(reverse("monitoring-report"))
        self.assertEqual(report_res.status_code, status.HTTP_200_OK)
        self.assertEqual(report_res.data["total_pickups"], 1)
        self.assertEqual(report_res.data["completion_rate_pct"], 100.0)
        self.assertEqual(report_res.data["complaints_total"], 1)

        csv_res = self.client.get(reverse("monitoring-report-export"))
        self.assertEqual(csv_res.status_code, status.HTTP_200_OK)
        self.assertIn("text/csv", csv_res["Content-Type"])
        self.assertTrue(AuditLog.objects.filter(action="complaint.closed").exists())
