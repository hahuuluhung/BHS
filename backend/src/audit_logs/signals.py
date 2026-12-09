import json

from django.db.models.signals import post_delete, post_save, pre_save
from django.dispatch import receiver

from src.accounts.models import TaiKhoanBenhNhan, TaiKhoanNhanSu, TaiKhoanQuanTri
from src.appointments.models import KhungGio, LichHen, LichLamViec
from src.audit_logs.context import current_audit_actor
from src.audit_logs.services import record_audit_event
from src.medical_records.models import KetQuaKham, PhienKham, PhieuTuKhai, SinhHieu
from src.organization.models import BacSi, DieuDuong, KhoaChuyenKhoa, TiepTan, VaiTro
from src.patients.models import BenhNhan
from src.payment.models import HoaDon
from src.notifications.models import ThongBao


AUDITED_MODELS = (
    TaiKhoanBenhNhan,
    TaiKhoanNhanSu,
    TaiKhoanQuanTri,
    BenhNhan,
    BacSi,
    DieuDuong,
    TiepTan,
    KhoaChuyenKhoa,
    LichLamViec,
    KhungGio,
    LichHen,
    PhienKham,
    PhieuTuKhai,
    SinhHieu,
    KetQuaKham,
    HoaDon,
    ThongBao,
    VaiTro,
)

MODEL_ACTIONS = {
    TaiKhoanBenhNhan: "PATIENT_ACCOUNT",
    TaiKhoanNhanSu: "STAFF_ACCOUNT",
    TaiKhoanQuanTri: "ADMIN_ACCOUNT",
    BenhNhan: "PATIENT_PROFILE",
    BacSi: "DOCTOR_PROFILE",
    DieuDuong: "NURSE_PROFILE",
    TiepTan: "RECEPTION_PROFILE",
    KhoaChuyenKhoa: "DEPARTMENT",
    LichLamViec: "WORK_SCHEDULE",
    KhungGio: "APPOINTMENT_SLOT",
    LichHen: "APPOINTMENT",
    PhienKham: "CLINICAL_SESSION",
    PhieuTuKhai: "PATIENT_INTAKE",
    SinhHieu: "VITALS",
    KetQuaKham: "EXAM_CONCLUSION",
    HoaDon: "INVOICE",
    ThongBao: "ANNOUNCEMENT",
    VaiTro: "STAFF_ROLE",
}


@receiver(pre_save)
def remember_appointment_status(sender, instance, using, **kwargs):
    if sender is LichHen and not instance._state.adding:
        instance._audit_previous_status = (
            LichHen.objects.using(using).filter(pk=instance.pk).values_list("TrangThai", flat=True).first()
        )


def _audit_action(sender, instance, operation):
    reference = instance.pk
    if sender is LichHen:
        if operation == "CREATE":
            action = "CREATE_APPOINTMENT"
        elif operation == "UPDATE":
            previous = getattr(instance, "_audit_previous_status", None)
            if instance.TrangThai == 2 and previous != 2:
                action = "CANCEL_APPOINTMENT"
            elif instance.TrangThai == 1 and previous != 1:
                action = "CHECK_IN_APPOINTMENT"
            else:
                action = "UPDATE_APPOINTMENT"
        else:
            action = "DELETE_APPOINTMENT"
    elif sender is PhienKham and operation == "CREATE" and instance.MaLichHen is None:
        action = "CREATE_WALK_IN_SESSION"
    elif sender is PhieuTuKhai:
        action = f"{operation}_INTAKE"
    elif sender is SinhHieu:
        action = f"{operation}_VITALS"
        reference = instance.MaPhienKham_id
    elif sender is KetQuaKham:
        action = f"{operation}_CONCLUSION"
        reference = instance.MaPhienKham_id
    elif sender is ThongBao:
        action = f"{operation}_ANNOUNCEMENT"
        details = json.dumps(
            {"title": instance.TieuDe, "message": instance.NoiDung, "type": instance.LoaiThongBao},
            ensure_ascii=False,
            separators=(",", ":"),
        )
        actor = current_audit_actor.get()
        actor_type = (actor.account_type if actor else "system").upper()
        return f"{actor_type}:{action}:{reference}:{details}"
    else:
        action = f"{operation}_{MODEL_ACTIONS[sender]}"

    actor = current_audit_actor.get()
    actor_type = (actor.account_type if actor else "system").upper()
    return f"{actor_type}:{action}:{reference}"


@receiver(post_save)
def audit_model_save(sender, instance, created, raw=False, using="default", **kwargs):
    if raw or sender not in AUDITED_MODELS:
        return
    actor = current_audit_actor.get()
    if actor is None:
        return
    operation = "CREATE" if created else "UPDATE"
    record_audit_event(actor.account_id, _audit_action(sender, instance, operation), using=using)


@receiver(post_delete)
def audit_model_delete(sender, instance, using="default", **kwargs):
    if sender not in AUDITED_MODELS:
        return
    actor = current_audit_actor.get()
    if actor is None:
        return
    record_audit_event(actor.account_id, _audit_action(sender, instance, "DELETE"), using=using)