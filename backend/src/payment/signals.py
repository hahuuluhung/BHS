from uuid import uuid4

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import HoaDon


@receiver(post_save, sender="medical_records.PhienKham")
def create_bill_after_completed_session(sender, instance, **kwargs):
    """
    Create one bill after a clinical session reaches status 2 (completed).
    The department fee is snapshotted when the completed session is billed.
    Repeated saves do not create duplicate bills because MaPhienKham is one-to-one.
    """
    if instance.TrangThai != 2:
        return

    HoaDon.objects.get_or_create(
        MaPhienKham=instance,
        defaults={
            "MaHoaDon": f"HD{uuid4().hex[:8].upper()}",
            "TongTien": instance.MaBacSi.MaKhoa.GiaDichVu,
            "TrangThai": HoaDon.CAN_THANH_TOAN,
        },
    )
