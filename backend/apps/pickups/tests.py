from datetime import date, timedelta

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import ResidentProfile, User
from apps.pickups.models import PickupRequest
from apps.zones.models import Estate, LGA, Zone


class PickupStateTests(APITestCase):
    def setUp(self):
        self.lga = LGA.objects.create(name="Ikeja", code="IKEJA")
        self.zone = Zone.objects.create(lga=self.lga, name="Ikeja GRA", code="IKEJA-GRA")
        self.estate = Estate.objects.create(
            zone=self.zone,
            name="GRA Court",
            address="Joel Ogunnaike St",
            center_lat="6.586700",
            center_lng="3.356600",
        )
        self.resident_user = User.objects.create_user(
            email="res@ikeja.ng",
            password="Password123!",
            first_name="Bola",
            last_name="Tinubu-Test",
            role=User.Role.RESIDENT,
        )
        self.resident = ResidentProfile.objects.create(
            user=self.resident_user, estate=self.estate, unit_label="Plot 5"
        )

    def test_resident_can_cancel_pending_pickup(self):
        self.client.force_authenticate(user=self.resident_user)
        create_res = self.client.post(
            reverse("pickup-request-list"),
            {
                "waste_type": "recyclable",
                "bag_count_est": 2,
                "preferred_date": str(date.today() + timedelta(days=1)),
            },
            format="json",
        )
        self.assertEqual(create_res.status_code, status.HTTP_201_CREATED)
        pickup_id = create_res.data["id"]

        cancel_res = self.client.post(
            reverse("pickup-request-cancel", args=[pickup_id]),
            {"reason": "Travelled"},
            format="json",
        )
        self.assertEqual(cancel_res.status_code, status.HTTP_200_OK)
        self.assertEqual(PickupRequest.objects.get(id=pickup_id).status, PickupRequest.Status.CANCELLED)
