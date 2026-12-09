# BHS — Better Health Solution

This folder combines the hospital web frontend and staff workspaces from `hospital-app` with the patient mobile app and Django backend from `hospital-cua-hung`. The original project folders are not modified.

## Project layout

- `backend/` — Django REST API, migrations, and local seed data.
- `frontend-web/` — patient portal and existing doctor, nurse, and reception workspaces.
- `mobile-app/` — patient-only Expo app.

The patient web portal, patient mobile app, and doctor/nurse/reception workspaces use the same Django backend and database. They authenticate with Django sessions and CSRF-protected requests; no SimpleJWT or bearer-token auth is used. Patient and staff changes are stored on the server, so a refresh in another client loads the same records. Both patient clients use TanStack Query for fetching, caching, and invalidating data.

## Local setup

1. Configure PostgreSQL, then in `backend/` create a virtual environment, install `requirements.txt`, and copy `.env.example` to `.env`.
2. Run `python manage.py migrate`, then `python seed_data.py` to load the local sample accounts and hospital data.
3. Start Django with `python manage.py runserver`.
4. In `frontend-web/`, copy `.env.example` to `.env`, run `npm install`, and start the web app with `npm run dev`.
5. In `mobile-app/`, copy `.env.example` to `.env`, run `npm install`, and start Expo with `npm start`.

Appointment options read saved date-specific `KhungGio` records for the current month and the next two; opening the booking page does not create or change slots. Run `python manage.py sync_appointment_slots` once on the first day of each month to create the newly added third month from the then-current active `LichLamViec`. The command does nothing if any slot already exists in that month, so previously created slots are never rewritten when a weekly schedule changes. Expired slots are cleaned up during this command. If no valid schedules exist, no completion state is stored, so the command can be run again after schedules are added.

On the current Windows machine, Task Scheduler task `BHS_SyncAppointmentSlots` is registered for 00:05 on the first day of each month, under the current user. It starts when an execution was missed while the machine was unavailable and ignores overlapping runs; the user must be logged in. For another machine, create the same monthly task with **Program/script** set to the absolute path to that backend's Python executable, **Add arguments** set to `manage.py sync_appointment_slots`, and **Start in** set to the `backend/` directory. Run migrations before the task's first execution. In Django Admin, slot schedule fields are read-only; only `TrangThai` can be edited.

For an Android emulator, the mobile API URL `http://10.0.2.2:8000/api` reaches the host machine. For a physical device, replace `10.0.2.2` with the computer's LAN IP and add the web origin to `CORS_ALLOWED_ORIGINS` if using Expo Web.

Sample patient login from `seed_data.py`: `bn_an` / `Bn@12345`. Sample staff logins are `bs_nguyenminhtuan`, `dd_nguyenthihoa`, and `tt_dinhvankhoa`, each using `Pass@123`. Seed data creates an account for every doctor, nurse, and receptionist; each staff username contains their full name without Vietnamese accents, adding an ID only if needed to keep it unique and within the 20-character limit. Seed passwords are stored as salted Django password hashes, and the accounts migration hashes any legacy plaintext passwords already in the database. New patient accounts created by reception use the patient’s phone number as the username and the configurable default password `BHS_DEFAULT_PATIENT_PASSWORD` (defaults to `Bn@12345`); reception should pass those credentials to the patient.

Reception creates patient accounts, checks in appointments, and registers walk-ins. Booking creates the linked `PhienKham`; a walk-in has no appointment ID. Nurses can edit/confirm `PhieuTuKhai` and then save `SinhHieu` (BMI is calculated from the measured height and weight). Doctors can read the patient history and confirmed clinical data and save demo-only conclusions. The API does not classify vital-sign thresholds or validate medical diagnoses. Online payment is not included.

## Backend tests

From `backend/`, the account/session tests use isolated in-memory SQLite rather than the configured PostgreSQL database:

```powershell
$env:DJANGO_SETTINGS_MODULE = 'config.test_settings'
python manage.py test src.accounts.tests src.medical_records.tests
```