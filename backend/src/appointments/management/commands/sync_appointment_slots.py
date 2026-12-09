from django.core.management.base import BaseCommand
from django.utils import timezone

from src.appointments.booking_config import sync_next_slot_month
from src.audit_logs.services import cleanup_old_audit_logs


class Command(BaseCommand):
    help = "Generate slots once for the new third month in the rolling booking window."

    def handle(self, *args, **options):
        today = timezone.localdate()
        month_start, created, generated = sync_next_slot_month(today)
        deleted_logs = cleanup_old_audit_logs(today)
        if generated and created:
            message = f"Đã tạo {created} khung giờ cho tháng {month_start:%m/%Y}."
        elif generated:
            message = (
                f"Không tìm thấy lịch làm việc hợp lệ để tạo khung giờ cho tháng "
                f"{month_start:%m/%Y}; có thể chạy lại sau khi cập nhật lịch."
            )
        else:
            message = f"Tháng {month_start:%m/%Y} đã có khung giờ; giữ nguyên dữ liệu hiện có."
        self.stdout.write(self.style.SUCCESS(f"{message} Đã xóa {deleted_logs} nhật ký quá hạn."))