
def get_expected_page_count(
        total: int,
        page: int = 1,
        page_size: int = 20,
) -> int:
    offset = (page - 1) * page_size
    return max(0, min(page_size, total - offset))