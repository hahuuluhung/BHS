from importlib import import_module
from types import SimpleNamespace

from django.apps import apps
from django.contrib.auth.hashers import check_password
from django.db import connection
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIClient

from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu
from src.organization.models import TiepTan, VaiTro
from src.patients.models import BenhNhan


class SessionAuthenticationTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        patient_account = TaiKhoanBenhNhan.objects.create(
            MaTaiKhoan="BN001",
            TenDangNhap="patient",
            MatKhau="patient-password",
            TrangThai=1,
        )
        BenhNhan.objects.create(
            MaBenhNhan="BN001",
            MaTaiKhoan=patient_account,
            HoTen="Test Patient",
            NgaySinh="1990-01-01",
            GioiTinh=0,
            CCCD="012345678901",
            SoDienThoai="0900000000",
            DiaChi="Test address",
            Email="patient@example.test",
        )
        receptionist_role = VaiTro.objects.create(
            MaVaiTro="TT",
            TenVaiTro="Tiếp tân",
        )
        staff_account = TaiKhoanNhanSu.objects.create(
            MaTaiKhoan="NS001",
            TenDangNhap="reception",
            MatKhau="staff-password",
            MaVaiTro=receptionist_role,
            TrangThai=1,
        )
        TiepTan.objects.create(
            MaTiepTan="TT001",
            MaTaiKhoan=staff_account,
            HoTen="Test Receptionist",
            Email="reception@example.test",
            SoDienThoai="0900000001",
        )

    def post_with_csrf(self, path, body):
        token = self.client.get("/api/auth/csrf/").data["csrfToken"]
        return self.client.post(
            path,
            body,
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def request_with_csrf(self, method, path, body):
        token = self.client.get("/api/auth/csrf/").data["csrfToken"]
        return getattr(self.client, method.lower())(
            path,
            body,
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )

    def test_mobile_patient_login_uses_session_and_can_access_patient_data(self):
        response = self.post_with_csrf(
            "/api/mobile/auth/login/",
            {"username": "patient", "password": "patient-password"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("access", response.data)
        account = TaiKhoanBenhNhan.objects.get(TenDangNhap="patient")
        self.assertTrue(check_password("patient-password", account.MatKhau))
        self.assertIn("sessionid", self.client.cookies)

        session_response = self.client.get("/api/auth/session/")
        self.assertEqual(session_response.status_code, status.HTTP_200_OK)
        self.assertEqual(session_response.data["userType"], "patient")

        overview_response = self.client.get("/api/mobile/patient/overview/")
        self.assertEqual(overview_response.status_code, status.HTTP_200_OK)

    def test_legacy_patient_account_viewset_is_not_exposed(self):
        self.assertEqual(self.client.get("/api/accounts/accounts/").status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(self.client.get("/accounts/accounts/").status_code, status.HTTP_404_NOT_FOUND)

    def test_web_patient_login_uses_the_same_session_account(self):
        response = self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/login/",
            {"TenDangNhap": "patient", "MatKhau": "patient-password"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["item"]["benhnhan"]["MaBenhNhan"], "BN001")
        self.assertNotIn("MatKhau", response.data["item"])
        self.assertIn("sessionid", self.client.cookies)
        self.assertEqual(
            self.client.get("/api/auth/session/").data["userType"],
            "patient",
        )

    def test_patient_can_update_only_their_own_profile(self):
        self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/login/",
            {"TenDangNhap": "patient", "MatKhau": "patient-password"},
        )

        response = self.request_with_csrf(
            "patch",
            "/api/auth/profile/",
            {
                "HoTen": "Updated Patient",
                "NgaySinh": "1991-02-03",
                "GioiTinh": 1,
                "CCCD": "112345678901",
                "SoDienThoai": "0900000002",
                "DiaChi": "Updated address",
                "Email": "updated@example.test",
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["benhnhan"]["HoTen"], "Updated Patient")
        self.assertEqual(response.data["benhnhan"]["Email"], "updated@example.test")
        self.assertEqual(self.client.get("/api/auth/session/").data["item"], response.data)
        self.assertEqual(TaiKhoanBenhNhan.objects.get(TenDangNhap="patient").TenDangNhap, "patient")

    def test_patient_profile_update_rejects_duplicate_identity_and_invalid_data(self):
        BenhNhan.objects.create(
            MaBenhNhan="BN002",
            MaTaiKhoan=None,
            HoTen="Other Patient",
            NgaySinh="1988-02-03",
            GioiTinh=1,
            CCCD="112345678902",
            SoDienThoai="0900000002",
            DiaChi="Other address",
            Email="other@example.test",
        )
        self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/login/",
            {"TenDangNhap": "patient", "MatKhau": "patient-password"},
        )

        duplicate_cccd = self.request_with_csrf(
            "patch",
            "/api/auth/profile/",
            {
                "HoTen": "Test Patient",
                "NgaySinh": "1990-01-01",
                "GioiTinh": 0,
                "CCCD": "112345678902",
                "SoDienThoai": "0900000000",
                "DiaChi": "Test address",
                "Email": "patient@example.test",
            },
        )

        self.assertEqual(duplicate_cccd.status_code, status.HTTP_400_BAD_REQUEST)

    def test_staff_can_view_but_not_edit_their_own_profile(self):
        self.post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "reception", "MatKhau": "staff-password"},
        )

        profile_response = self.client.get("/api/auth/profile/")
        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_response.data["tieptan"]["HoTen"], "Test Receptionist")
        self.assertNotIn("MatKhau", profile_response.data)

        update_response = self.request_with_csrf(
            "patch",
            "/api/auth/profile/",
            {"tieptan": {"HoTen": "Changed Name"}},
        )
        self.assertEqual(update_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(TiepTan.objects.get(MaTiepTan="TT001").HoTen, "Test Receptionist")

    def test_patient_and_staff_can_change_password_after_verification(self):
        for login_path, username, old_password in (
            ("/api/TaiKhoanBenhNhan/login/", "patient", "patient-password"),
            ("/api/TaiKhoanNhanSu/login/", "reception", "staff-password"),
        ):
            self.post_with_csrf("/api/auth/logout/", {})
            self.post_with_csrf(
                login_path,
                {"TenDangNhap": username, "MatKhau": old_password},
            )

            wrong_password = self.request_with_csrf(
                "post",
                "/api/auth/change-password/",
                {
                    "currentPassword": "incorrect-password",
                    "newPassword": "Changed@123",
                    "confirmPassword": "Changed@123",
                },
            )
            self.assertEqual(wrong_password.status_code, status.HTTP_400_BAD_REQUEST)

            response = self.request_with_csrf(
                "post",
                "/api/auth/change-password/",
                {
                    "currentPassword": old_password,
                    "newPassword": "Changed@123",
                    "confirmPassword": "Changed@123",
                },
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK)
            account_model = TaiKhoanBenhNhan if "BenhNhan" in login_path else TaiKhoanNhanSu
            account = account_model.objects.get(TenDangNhap=username)
            self.assertTrue(check_password("Changed@123", account.MatKhau))
            self.assertEqual(self.client.get("/api/auth/session/").status_code, status.HTTP_200_OK)

    def test_password_change_accepts_only_passwords_from_8_to_20_characters(self):
        self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/login/",
            {"TenDangNhap": "patient", "MatKhau": "patient-password"},
        )
        current_password = "patient-password"
        for invalid_password in ("x" * 7, "x" * 21):
            response = self.request_with_csrf(
                "post",
                "/api/auth/change-password/",
                {
                    "currentPassword": current_password,
                    "newPassword": invalid_password,
                    "confirmPassword": invalid_password,
                },
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        for new_password in ("x" * 8, "x" * 20):
            response = self.request_with_csrf(
                "post",
                "/api/auth/change-password/",
                {
                    "currentPassword": current_password,
                    "newPassword": new_password,
                    "confirmPassword": new_password,
                },
            )
            self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
            current_password = new_password

        account = TaiKhoanBenhNhan.objects.get(TenDangNhap="patient")
        self.assertTrue(check_password("x" * 20, account.MatKhau))

    def test_registration_accepts_only_passwords_from_8_to_20_characters(self):
        patient_data = {
            "HoTen": "Password Boundary",
            "NgaySinh": "2000-06-07",
            "GioiTinh": 0,
            "Email": "password-boundary@example.test",
            "DiaChi": "Test address",
        }
        for username, password, cccd in (
            ("too-short", "x" * 7, "412345678901"),
            ("too-long", "x" * 21, "512345678901"),
        ):
            response = self.post_with_csrf(
                "/api/TaiKhoanBenhNhan/register/",
                {
                    "username": username,
                    "password": password,
                    "patient": {**patient_data, "CCCD": cccd},
                },
            )
            self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
            self.assertFalse(TaiKhoanBenhNhan.objects.filter(TenDangNhap=username).exists())

        for username, password, cccd in (
            ("min-password", "x" * 8, "612345678901"),
            ("max-password", "x" * 20, "712345678901"),
        ):
            response = self.post_with_csrf(
                "/api/TaiKhoanBenhNhan/register/",
                {
                    "username": username,
                    "password": password,
                    "patient": {**patient_data, "CCCD": cccd},
                },
            )
            self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
            account = TaiKhoanBenhNhan.objects.get(TenDangNhap=username)
            self.assertTrue(check_password(password, account.MatKhau))

    def test_registration_links_existing_unclaimed_patient_profile_and_starts_session(self):
        patient = BenhNhan.objects.create(
            MaBenhNhan="BN002",
            MaTaiKhoan=None,
            HoTen="Existing Patient",
            NgaySinh="1988-02-03",
            GioiTinh=1,
            CCCD="112345678901",
            SoDienThoai="0900000002",
            DiaChi="Existing address",
            Email="existing@example.test",
        )

        response = self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/register/",
            {
                "username": "new-patient",
                "password": "new-password-123",
                "patient": {
                    "HoTen": "New form name",
                    "NgaySinh": "1990-01-01",
                    "GioiTinh": 0,
                    "CCCD": "112345678901",
                    "SoDienThoai": "0900000002",
                    "DiaChi": "Form address",
                    "Email": "form@example.test",
                },
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data["linkedExistingProfile"])
        patient.refresh_from_db()
        account = TaiKhoanBenhNhan.objects.get(TenDangNhap="new-patient")
        self.assertEqual(patient.MaTaiKhoan, account)
        self.assertEqual(patient.HoTen, "Existing Patient")
        self.assertTrue(check_password("new-password-123", account.MatKhau))
        self.assertEqual(response.data["item"]["benhnhan"]["MaBenhNhan"], patient.pk)
        self.assertEqual(self.client.get("/api/auth/session/").data["userType"], "patient")

    def test_registration_creates_profile_when_cccd_is_not_yet_registered(self):
        response = self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/register/",
            {
                "username": "first-visit",
                "password": "new-password-123",
                "patient": {
                    "HoTen": "First Visit",
                    "NgaySinh": "2000-06-07",
                    "GioiTinh": 2,
                    "CCCD": "212345678901",
                    "DiaChi": "New address",
                    "Email": "first@example.test",
                },
            },
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response.data["linkedExistingProfile"])
        account = TaiKhoanBenhNhan.objects.get(TenDangNhap="first-visit")
        patient = BenhNhan.objects.get(CCCD="212345678901")
        self.assertEqual(patient.MaTaiKhoan, account)
        self.assertEqual(patient.HoTen, "First Visit")
        self.assertEqual(patient.SoDienThoai, "")
        self.assertTrue(check_password("new-password-123", account.MatKhau))

        second_response = self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/register/",
            {
                "username": "second-child",
                "password": "new-password-456",
                "patient": {
                    "HoTen": "Second Child",
                    "NgaySinh": "2018-06-07",
                    "GioiTinh": 2,
                    "CCCD": "312345678901",
                    "Email": "child@example.test",
                    "DiaChi": "Child address",
                },
            },
        )

        self.assertEqual(second_response.status_code, status.HTTP_201_CREATED)
        second_patient = BenhNhan.objects.get(CCCD="312345678901")
        self.assertEqual(second_patient.SoDienThoai, "")

    def test_registration_requires_email_and_address(self):
        cases = [
            ("missing-email", "212345678902", "Email", None),
            ("blank-email", "212345678903", "Email", ""),
            ("missing-address", "212345678904", "DiaChi", None),
            ("blank-address", "212345678905", "DiaChi", "   "),
        ]

        for username, cccd, field, value in cases:
            with self.subTest(field=field, value=value):
                patient_data = {
                    "HoTen": "Required Contact",
                    "NgaySinh": "2000-06-07",
                    "GioiTinh": 0,
                    "CCCD": cccd,
                    "Email": "patient@example.test",
                    "DiaChi": "Patient address",
                }
                if value is None:
                    patient_data.pop(field)
                else:
                    patient_data[field] = value

                response = self.post_with_csrf(
                    "/api/TaiKhoanBenhNhan/register/",
                    {
                        "username": username,
                        "password": "new-password-123",
                        "patient": patient_data,
                    },
                )

                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertFalse(TaiKhoanBenhNhan.objects.filter(TenDangNhap=username).exists())

    def test_registration_rejects_cccd_already_linked_to_an_account(self):
        response = self.post_with_csrf(
            "/api/TaiKhoanBenhNhan/register/",
            {
                "username": "duplicate-cccd",
                "password": "new-password-123",
                "patient": {
                    "HoTen": "Another Name",
                    "NgaySinh": "1990-01-01",
                    "GioiTinh": 0,
                    "CCCD": "012345678901",
                    "SoDienThoai": "0999999999",
                    "DiaChi": "Duplicate address",
                    "Email": "duplicate@example.test",
                },
            },
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(TaiKhoanBenhNhan.objects.filter(TenDangNhap="duplicate-cccd").exists())

    def test_staff_login_uses_session_and_logout_requires_login_again(self):
        response = self.post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "reception", "MatKhau": "staff-password"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["item"]["MaVaiTro"], "TT")
        self.assertNotIn("MatKhau", response.data["item"])
        self.assertIn("sessionid", self.client.cookies)

        session_response = self.client.get("/api/auth/session/")
        self.assertEqual(session_response.status_code, status.HTTP_200_OK)
        self.assertEqual(session_response.data["userType"], "staff")
        self.assertEqual(
            self.client.get("/api/mobile/patient/overview/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        account = TaiKhoanNhanSu.objects.get(TenDangNhap="reception")
        self.assertTrue(check_password("staff-password", account.MatKhau))

        logout_response = self.post_with_csrf("/api/auth/logout/", {})
        self.assertEqual(logout_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.get("/api/auth/session/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_login_rejects_missing_csrf_token(self):
        response = self.client.post(
            "/api/mobile/auth/login/",
            {"username": "patient", "password": "patient-password"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        registration_response = self.client.post(
            "/api/TaiKhoanBenhNhan/register/",
            {
                "username": "csrf-patient",
                "password": "new-password-123",
                "patient": {
                    "HoTen": "CSRF Patient",
                    "NgaySinh": "1990-01-01",
                    "GioiTinh": 0,
                    "CCCD": "312345678901",
                    "SoDienThoai": "0922222222",
                },
            },
            format="json",
        )
        self.assertEqual(registration_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(TaiKhoanBenhNhan.objects.filter(TenDangNhap="csrf-patient").exists())

    def test_staff_directory_is_authenticated_and_never_returns_passwords(self):
        self.assertEqual(
            self.client.get("/api/TaiKhoanNhanSu/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

        self.post_with_csrf(
            "/api/TaiKhoanNhanSu/login/",
            {"TenDangNhap": "reception", "MatKhau": "staff-password"},
        )
        response = self.client.get("/api/TaiKhoanNhanSu/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["MaTaiKhoan"], "NS001")
        self.assertEqual(response.data[0]["tieptan"]["HoTen"], "Test Receptionist")
        self.assertNotIn("MatKhau", response.data[0])

    def test_password_migration_hashes_existing_patient_and_staff_rows(self):
        migration = import_module("src.accounts.migrations.0008_hash_legacy_passwords")

        migration.hash_legacy_passwords(apps, SimpleNamespace(connection=connection))

        patient = TaiKhoanBenhNhan.objects.get(TenDangNhap="patient")
        staff = TaiKhoanNhanSu.objects.get(TenDangNhap="reception")
        self.assertTrue(check_password("patient-password", patient.MatKhau))
        self.assertTrue(check_password("staff-password", staff.MatKhau))

    def test_seed_data_has_unique_full_name_staff_accounts(self):
        import seed_data

        rows = dict(seed_data.DATA)
        staff_by_id = {row["MaTaiKhoan"]: row for row in rows["TaiKhoanNhanSu"]}
        doctors = rows["BacSi"]
        profiles = [
            ("bs", doctor["HoTen"], doctor["MaTaiKhoan"])
            for doctor in doctors
        ] + [
            ("dd", nurse["HoTen"], nurse["MaTaiKhoan"])
            for nurse in rows["DieuDuong"]
        ] + [
            ("tt", receptionist["HoTen"], receptionist["MaTaiKhoan"])
            for receptionist in rows["TiepTan"]
        ]
        usernames = [staff_by_id[account_id]["TenDangNhap"] for _, _, account_id in profiles]

        self.assertEqual(len(doctors), 40)
        self.assertEqual(len(usernames), 45)
        self.assertEqual(len(usernames), len(set(usernames)))
        for prefix, full_name, account_id in profiles:
            username = staff_by_id[account_id]["TenDangNhap"]
            full_name_username = f"{prefix}_{''.join(seed_data.username_name_parts(full_name))}"
            self.assertEqual(username, full_name_username)
            self.assertLessEqual(len(username), 20)
        self.assertEqual(staff_by_id["NS001"]["TenDangNhap"], "bs_nguyenminhtuan")
        self.assertEqual(staff_by_id["NS006"]["TenDangNhap"], "dd_nguyenthihoa")
        self.assertEqual(staff_by_id["NS009"]["TenDangNhap"], "tt_dinhvankhoa")
        self.assertEqual(staff_by_id["NS011"]["TenDangNhap"], "bs_nguyenhoangphuc")
        self.assertEqual(staff_by_id["NS046"]["TenDangNhap"], "bs_lamhoangphuc")
