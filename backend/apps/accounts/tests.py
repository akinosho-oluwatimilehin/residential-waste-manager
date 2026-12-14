from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import ResidentProfile, User
from apps.zones.models import Estate, LGA, Zone


class ResidentProfileUpdateTests(APITestCase):
    def setUp(self):
        self.lga = LGA.objects.create(name="Eti-Osa", code="ETIOSA")
        self.zone = Zone.objects.create(lga=self.lga, name="Lekki", code="LEKKI")
        self.estate1 = Estate.objects.create(
            zone=self.zone,
            name="Estate One",
            address="1 Admiralty Way",
            center_lat="6.447400",
            center_lng="3.472300",
        )
        self.estate2 = Estate.objects.create(
            zone=self.zone,
            name="Estate Two",
            address="2 Freedom Way",
            center_lat="6.449000",
            center_lng="3.480000",
        )
        self.user = User.objects.create_user(
            email="resident@test.ng",
            password="Password123!",
            first_name="Tobi",
            last_name="Adebayo",
            phone="+2348010000000",
            role=User.Role.RESIDENT,
        )
        ResidentProfile.objects.create(
            user=self.user, estate=self.estate1, unit_label="Plot 1"
        )
        User.objects.create_user(
            email="taken@test.ng",
            password="Password123!",
            first_name="Other",
            last_name="User",
            role=User.Role.RESIDENT,
        )

    def test_resident_can_update_contact_and_address(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.patch(
            reverse("auth-me"),
            {
                "email": "tobi.new@test.ng",
                "phone": "+2348099998888",
                "estate_id": self.estate2.id,
                "unit_label": "Block C, Flat 9",
                "lat": "6.449100",
                "lng": "3.480200",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data["email"], "tobi.new@test.ng")
        self.assertEqual(res.data["phone"], "+2348099998888")
        self.assertEqual(res.data["estate_id"], self.estate2.id)
        self.assertEqual(res.data["unit_label"], "Block C, Flat 9")

    def test_resident_cannot_take_existing_email(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.patch(
            reverse("auth-me"),
            {"email": "taken@test.ng"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
