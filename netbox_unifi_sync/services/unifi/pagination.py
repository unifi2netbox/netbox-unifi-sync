"""Pagination decisions shared by Integration API collection endpoints."""


def has_more_pages(response, offset, batch_size, requested_limit):
    """Prefer a valid total count over short-page heuristics; stop on empty data."""
    if not batch_size:
        return False
    total = response.get("totalCount")
    if type(total) is int and total >= 0:
        return offset < total
    page_limit = response.get("limit")
    if type(page_limit) is not int or page_limit <= 0:
        page_limit = requested_limit
    return batch_size >= page_limit
