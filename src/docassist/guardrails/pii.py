import logging
from functools import lru_cache

from presidio_analyzer import AnalyzerEngine
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine

log = logging.getLogger("docassist.security")

SPACY_MODEL = "en_core_web_sm"
MIN_SCORE = 0.4

# Masked in questions before they reach the LLM.
QUESTION_ENTITIES = [
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "CREDIT_CARD",
    "IBAN_CODE",
    "IP_ADDRESS",
]
# Masked in answers before the user sees them.
ANSWER_ENTITIES = ["CREDIT_CARD", "IBAN_CODE"]


@lru_cache
def _engines() -> tuple[AnalyzerEngine, AnonymizerEngine]:
    """Load the language model once; it takes a few seconds."""
    provider = NlpEngineProvider(
        nlp_configuration={
            "nlp_engine_name": "spacy",
            "models": [{"lang_code": "en", "model_name": SPACY_MODEL}],
        }
    )
    analyzer = AnalyzerEngine(
        nlp_engine=provider.create_engine(), supported_languages=["en"]
    )
    return analyzer, AnonymizerEngine()


def find_pii(text: str, entities: list[str]) -> list[str]:
    """The kinds of PII found in the text, for checks and logs."""
    analyzer, _ = _engines()
    results = analyzer.analyze(
        text=text, language="en", entities=entities, score_threshold=MIN_SCORE
    )
    return sorted({r.entity_type for r in results})


def mask_pii(text: str, entities: list[str]) -> str:
    """Replace each piece of PII with its type, e.g. <EMAIL_ADDRESS>."""
    analyzer, anonymizer = _engines()
    results = analyzer.analyze(
        text=text, language="en", entities=entities, score_threshold=MIN_SCORE
    )
    if not results:
        return text
    # Log the kinds of PII, never the values.
    log.info("masked PII: %s", ", ".join(sorted({r.entity_type for r in results})))
    return anonymizer.anonymize(text=text, analyzer_results=results).text
