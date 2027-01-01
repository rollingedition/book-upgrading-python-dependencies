"""The planner's helper that lists one year's public holidays for a region, without a cache.

It is a script and a module: run it, or import it from another module, and the decorator below runs either way.
Its decorator is the one this chapter is about: cached(cache=None) asked for no cache. cachetools 7.3.3 warns that
the form is deprecated; cachetools 8.0.0 stops with a TypeError when the module is imported.
"""
import holidays
from cachetools import cached


@cached(cache=None)
def holidays_uncached(country: str, subdiv: str, year: int) -> frozenset:
    """Every public holiday of a region in one year, computed on each call."""
    return frozenset(holidays.country_holidays(country, subdiv=subdiv or None, years=year))


if __name__ == "__main__":
    print(len(holidays_uncached("IN", "MH", 2027)), "public holidays in 2027, Maharashtra")
