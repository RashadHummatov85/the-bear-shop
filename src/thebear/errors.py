class ShopError(Exception):
    """A rule was broken. The message is shown to the user as it is."""


class NotFound(ShopError):
    pass
