import logging


def configure_logging(level: str = "INFO") -> None:
    """Our own logs at `level`; noisy libraries only when something is wrong."""
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logging.getLogger("docassist").setLevel(level.upper())
    # Presidio warns about every non-English recognizer it skips.
    logging.getLogger("presidio-analyzer").setLevel(logging.ERROR)
