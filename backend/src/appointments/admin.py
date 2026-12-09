from django.contrib import admin


from .models import KhungGio, LichHen, LichLamViec


@admin.register(LichHen)
class LichHenAdmin(admin.ModelAdmin):
    list_display = (
        "MaLichHen",
        "MaBenhNhan",
        "MaKhungGio",
        "NgayKham",
        "ThoiGianKham",
        "ThoiGianDat",
        "TrangThai",
    )
    list_filter = ("TrangThai", "ThoiGianKham")
    search_fields = ("MaLichHen", "MaBenhNhan__HoTen")
    readonly_fields = ("ThoiGianDat",)


@admin.register(LichLamViec)
class LichLamViecAdmin(admin.ModelAdmin):
    list_display = (
        "MaLichLamViec",
        "MaBacSi",
        "Thu",
        "GioBatDau",
        "GioKetThuc",
        "TrangThai",
    )
    list_filter = ("TrangThai", "Thu")
    search_fields = ("MaLichLamViec", "MaBacSi__HoTen")


@admin.register(KhungGio)
class KhungGioAdmin(admin.ModelAdmin):
    list_display = (
        "MaKhungGio",
        "MaBacSi",
        "NgayKham",
        "GioBatDau",
        "GioKetThuc",
        "SoLuotDaDat",
        "SoLuotToiDa",
        "TrangThai",
    )
    list_filter = ("TrangThai", "NgayKham", "MaBacSi")
    search_fields = ("MaKhungGio", "MaBacSi__HoTen")
    readonly_fields = (
        "MaKhungGio",
        "MaBacSi",
        "NgayKham",
        "GioBatDau",
        "GioKetThuc",
        "SoLuotDaDat",
        "SoLuotToiDa",
    )

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
