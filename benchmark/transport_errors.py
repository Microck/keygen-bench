class RetryableResponseError(Exception):
    """Explicit server-side terminal failure, eligible for the bounded resend policy."""

    def __init__(self, message, record_retry):
        super().__init__(message)
        self.record_retry = record_retry
