from uuid import uuid4


def new_id(model, prefix):
    max_length = model._meta.pk.max_length
    for _ in range(10):
        candidate = f"{prefix}{uuid4().hex[:max_length - len(prefix)].upper()}"
        if not model.objects.filter(pk=candidate).exists():
            return candidate
    raise RuntimeError("Không thể tạo mã dữ liệu. Vui lòng thử lại.")


def text(data, key, *, current="", required=False, limit=None):
    value = data.get(key, current)
    if value is None:
        value = ""
    value = str(value).strip()
    if required and not value:
        raise ValueError(f"Vui lòng nhập {key}.")
    if limit is not None and len(value) > limit:
        raise ValueError(f"{key} vượt quá {limit} ký tự.")
    return value


def active(data, *, current=1):
    value = data.get("active", current)
    if isinstance(value, bool):
        return int(value)
    try:
        value = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError("Trạng thái phải là đang hoạt động hoặc tạm khóa.") from error
    if value not in (0, 1):
        raise ValueError("Trạng thái phải là đang hoạt động hoặc tạm khóa.")
    return value


def paginated(request, queryset, serializer, page_size=50):
    try:
        page = max(1, int(request.query_params.get("page", 1)))
        page_size = min(100, max(1, int(request.query_params.get("pageSize", page_size))))
    except (TypeError, ValueError):
        page, page_size = 1, page_size
    count = queryset.count()
    start = (page - 1) * page_size
    return {
        "items": [serializer(item) for item in queryset[start:start + page_size]],
        "count": count,
        "page": page,
        "pageSize": page_size,
    }