from datetime import date, timedelta
from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import ResidentProfile, User
from apps.pickups.models import PickupRequest
from apps.psp.models import PSPCompany, PSPStaffProfile, PSPZoneAssignment
from apps.zones.models import Estate, LGA, Zone


class Command(BaseCommand):
    help = "Seed realistic Lagos State LGAs, zones, estates, PSPs, and demo users."

    @transaction.atomic
    def handle(self, *args, **options):
        eti_osa, _ = LGA.objects.get_or_create(code="ETIOSA", defaults={"name": "Eti-Osa"})
        ikeja, _ = LGA.objects.get_or_create(code="IKEJA", defaults={"name": "Ikeja"})
        surulere, _ = LGA.objects.get_or_create(code="SURULERE", defaults={"name": "Surulere"})

        lekki_zone, _ = Zone.objects.get_or_create(
            code="ETIOSA-LEKKI1",
            defaults={"lga": eti_osa, "name": "Lekki Phase 1 & Chevron"},
        )
        ikeja_zone, _ = Zone.objects.get_or_create(
            code="IKEJA-GRA",
            defaults={"lga": ikeja, "name": "Ikeja GRA & Allen"},
        )
        surulere_zone, _ = Zone.objects.get_or_create(
            code="SURULERE-BT",
            defaults={"lga": surulere, "name": "Bode Thomas & Adeniran"},
        )

        estates_data = [
            (lekki_zone, "Lekki Phase 1 Estate", "Admiralty Way, Lekki Phase 1, Lagos", 6.4474, 3.4723, True),
            (lekki_zone, "Chevron Drive Estate", "Chevron Drive, Lekki, Lagos", 6.4412, 3.5335, True),
            (ikeja_zone, "Ikeja GRA Residential", "Joel Ogunnaike St, Ikeja GRA, Lagos", 6.5867, 3.3566, True),
            (surulere_zone, "Bode Thomas Estate", "Bode Thomas St, Surulere, Lagos", 6.4972, 3.3569, False),
        ]
        created_estates = []
        for zone, name, address, lat, lng, is_gated in estates_data:
            est, _ = Estate.objects.get_or_create(
                zone=zone,
                name=name,
                defaults={
                    "address": address,
                    "center_lat": lat,
                    "center_lng": lng,
                    "is_gated": is_gated,
                    "access_notes": "Verify security pass at main gate." if is_gated else "",
                },
            )
            created_estates.append(est)

        psp, _ = PSPCompany.objects.get_or_create(
            lawma_license_no="LAWMA-PSP-2026-014",
            defaults={
                "name": "EkoClean Environmental Services Ltd",
                "contact_phone": "+2348030001122",
                "contact_email": "ops@ekoclean.ng",
                "depot_lat": 6.4531,
                "depot_lng": 3.4285,
            },
        )

        for zone in (lekki_zone, ikeja_zone):
            PSPZoneAssignment.objects.get_or_create(
                psp=psp,
                zone=zone,
                is_active=True,
                defaults={"effective_from": date.today() - timedelta(days=30)},
            )

        # Demo Admin
        if not User.objects.filter(email="admin@lagoswaste.ng").exists():
            User.objects.create_superuser(
                email="admin@lagoswaste.ng",
                password="Password123!",
                first_name="Adebayo",
                last_name="Olawale",
                phone="+2348020000001",
            )

        # Demo PSP Manager
        manager_user, created = User.objects.get_or_create(
            email="manager@ekoclean.ng",
            defaults={
                "username": "manager@ekoclean.ng",
                "first_name": "Chidinma",
                "last_name": "Okafor",
                "phone": "+2348030000002",
                "role": User.Role.PSP_MANAGER,
            },
        )
        if created:
            manager_user.set_password("Password123!")
            manager_user.save()
        PSPStaffProfile.objects.get_or_create(
            user=manager_user,
            defaults={"psp": psp, "staff_role": PSPStaffProfile.StaffRole.MANAGER},
        )

        # Demo Driver
        driver_user, created = User.objects.get_or_create(
            email="driver@ekoclean.ng",
            defaults={
                "username": "driver@ekoclean.ng",
                "first_name": "Tunde",
                "last_name": "Bakare",
                "phone": "+2348050000003",
                "role": User.Role.DRIVER,
            },
        )
        if created:
            driver_user.set_password("Password123!")
            driver_user.save()
        PSPStaffProfile.objects.get_or_create(
            user=driver_user,
            defaults={
                "psp": psp,
                "staff_role": PSPStaffProfile.StaffRole.DRIVER,
                "vehicle_plate": "LAG-482-XK",
                "driver_license_no": "LAG-DRV-99210",
            },
        )

        # Demo Resident
        resident_user, created = User.objects.get_or_create(
            email="resident@lekki.ng",
            defaults={
                "username": "resident@lekki.ng",
                "first_name": "Funke",
                "last_name": "Adeyemi",
                "phone": "+2348090000004",
                "role": User.Role.RESIDENT,
            },
        )
        if created:
            resident_user.set_password("Password123!")
            resident_user.save()
        resident_profile, _ = ResidentProfile.objects.get_or_create(
            user=resident_user,
            defaults={
                "estate": created_estates[0],
                "unit_label": "Block 4, Flat 2",
                "lat": 6.4479,
                "lng": 3.4731,
            },
        )

        if not PickupRequest.objects.exists():
            PickupRequest.objects.create(
                resident=resident_profile,
                estate=created_estates[0],
                zone=lekki_zone,
                psp=psp,
                waste_type=PickupRequest.WasteType.GENERAL,
                bag_count_est=3,
                preferred_date=date.today() + timedelta(days=1),
                time_window="08:00-12:00",
                pickup_lat=6.4479,
                pickup_lng=3.4731,
                notes="Placed beside security post.",
            )
            PickupRequest.objects.create(
                resident=resident_profile,
                estate=created_estates[1],
                zone=lekki_zone,
                psp=psp,
                waste_type=PickupRequest.WasteType.RECYCLABLE,
                bag_count_est=2,
                preferred_date=date.today() + timedelta(days=1),
                time_window="12:00-16:00",
                pickup_lat=6.4412,
                pickup_lng=3.5335,
                notes="Sorted PET bottles and cartons.",
            )

        self.stdout.write(self.style.SUCCESS("Seeded Lagos waste management demo data successfully."))
