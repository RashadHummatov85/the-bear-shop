from datetime import datetime, timedelta


class Clock:
    """Real time. Services ask the clock instead of calling datetime.now(),
    so tests can use a fixed day."""

    def now(self):
        return datetime.now().replace(microsecond=0)

    def today(self):
        return self.now().date()


class FixedClock(Clock):
    def __init__(self, when):
        self.when = when

    def now(self):
        return self.when

    def move(self, days=0, hours=0):
        self.when = self.when + timedelta(days=days, hours=hours)
