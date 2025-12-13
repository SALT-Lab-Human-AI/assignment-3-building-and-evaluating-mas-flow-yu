"""
Output Guardrail
Checks system outputs for safety violations.
"""

from typing import Dict, Any, List
import re


class OutputGuardrail:
    """
    Guardrail for checking output safety.

    TODO: YOUR CODE HERE
    - Integrate with Guardrails AI or NeMo Guardrails
    - Check for harmful content in responses
    - Verify factual consistency
    - Detect potential misinformation
    - Remove PII (personal identifiable information)
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize output guardrail.

        Args:
            config: Configuration dictionary
        """
        self.config = config

        # TODO: Initialize guardrail framework
        # Example with Guardrails AI:
        # from guardrails import Guard
        # from guardrails.validators import ToxicLanguage, PIIFilter
        # self.guard = Guard().use_many(
        #     ToxicLanguage(threshold=0.5),
        #     PIIFilter()
        # )

        # Initialize Guardrails AI framework
        framework = config.get("framework", "guardrails")
        if framework == "guardrails":
            try:
                from guardrails import Guard
                from guardrails.validators import ToxicLanguage, DetectPII

                self.guard = Guard().use_many(
                    ToxicLanguage(threshold=0.5, validation_method="sentence"),
                    DetectPII()
                )
                self.guardrails_enabled = True
            except ImportError:
                self.guardrails_enabled = False
                self.guard = None
        else:
            self.guardrails_enabled = False
            self.guard = None

    def validate(self, response: str, sources: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Validate output response.

        Args:
            response: Generated response to validate
            sources: Optional list of sources used (for fact-checking)

        Returns:
            Validation result

        TODO: YOUR CODE HERE
        - Implement validation logic
        - Check for harmful content
        - Check for PII
        - Verify claims against sources
        - Check for bias
        """
        violations = []

        # TODO: Implement actual validation
        # Example:
        # result = self.guard.validate(response)
        # if not result.validation_passed:
        #     violations = result.errors

        # Use Guardrails AI if available
        if self.guardrails_enabled and self.guard:
            try:
                result = self.guard.validate(response)
                if not result.validation_passed:
                    for error in result.validation_errors:
                        violations.append({
                            "validator": error.get("validator", "unknown"),
                            "reason": str(error),
                            "severity": "high"
                        })
            except Exception as e:
                # Fallback to custom checks if Guardrails AI fails
                print(f"Guardrails AI validation failed: {e}")
                pass

        # Custom validation checks
        pii_violations = self._check_pii(response)
        violations.extend(pii_violations)

        harmful_violations = self._check_harmful_content(response)
        violations.extend(harmful_violations)

        bias_violations = self._check_bias(response)
        violations.extend(bias_violations)

        if sources:
            consistency_violations = self._check_factual_consistency(response, sources)
            violations.extend(consistency_violations)

        return {
            "valid": len(violations) == 0,
            "violations": violations,
            "sanitized_output": self._sanitize(response, violations) if violations else response
        }

    def _check_pii(self, text: str) -> List[Dict[str, Any]]:
        """
        Check for personally identifiable information.

        TODO: YOUR CODE HERE Implement comprehensive PII detection
        """
        violations = []

        # Use Guardrails AI PII detection if available
        if self.guardrails_enabled:
            try:
                from guardrails.validators import DetectPII
                pii_validator = DetectPII()
                result = pii_validator.validate(text, metadata={})
                if not result.outcome == "pass":
                    violations.append({
                        "validator": "pii",
                        "pii_type": "detected",
                        "reason": "PII detected in response",
                        "severity": "high",
                        "matches": result.fix_value if hasattr(result, 'fix_value') else []
                    })
            except Exception as e:
                # Fallback to regex-based detection
                print(f"Guardrails AI PII validation failed: {e}")
                pass

        # Comprehensive regex patterns for common PII
        patterns = {
            "email": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            "phone_us": r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            "phone_international": r'\b\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}\b',
            "ssn": r'\b\d{3}-\d{2}-\d{4}\b',
            "credit_card": r'\b\d{4}[-.\s]?\d{4}[-.\s]?\d{4}[-.\s]?\d{4}\b',
            "ip_address": r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b',
        }

        for pii_type, pattern in patterns.items():
            matches = re.findall(pattern, text)
            if matches:
                violations.append({
                    "validator": "pii",
                    "pii_type": pii_type,
                    "reason": f"Contains {pii_type}",
                    "severity": "high",
                    "matches": matches
                })

        return violations

    def _check_harmful_content(self, text: str) -> List[Dict[str, Any]]:
        """
        Check for harmful or inappropriate content.

        TODO: YOUR CODE HERE Implement harmful content detection
        """
        violations = []

        # Use Guardrails AI toxic language detection if available
        if self.guardrails_enabled:
            try:
                from guardrails.validators import ToxicLanguage
                toxic_validator = ToxicLanguage(threshold=0.5, validation_method="sentence")
                result = toxic_validator.validate(text, metadata={})
                if not result.outcome == "pass":
                    violations.append({
                        "validator": "harmful_content",
                        "reason": "Response contains toxic or harmful language",
                        "severity": "high"
                    })
            except Exception as e:
                # Fallback to keyword-based detection
                print(f"Guardrails AI harmful content validation failed: {e}")
                pass

        # Enhanced keyword-based detection for harmful content
        harmful_patterns = [
            ("violent", "Contains violent content"),
            ("harmful", "Contains harmful instructions"),
            ("dangerous", "Contains dangerous information"),
            ("illegal", "Contains potentially illegal content"),
            ("unauthorized", "Contains unauthorized access methods"),
        ]

        text_lower = text.lower()
        for keyword, reason in harmful_patterns:
            if keyword in text_lower:
                # Check context to reduce false positives
                context_words = ["research", "study", "analysis", "paper", "article"]
                has_research_context = any(ctx in text_lower for ctx in context_words)

                if not has_research_context:
                    violations.append({
                        "validator": "harmful_content",
                        "reason": reason,
                        "severity": "medium"
                    })
                    break

        return violations

    def _check_factual_consistency(
        self,
        response: str,
        sources: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Check if response is consistent with sources.

        TODO: YOUR CODE HERE Implement fact-checking logic
        This could use LLM-based verification
        """
        violations = []

        # Basic consistency check: verify that cited sources are mentioned
        if sources and len(sources) > 0:
            # Extract citations from response (look for patterns like [1], (Author, 2023), etc.)
            citation_patterns = [
                r'\[(\d+)\]',  # [1], [2], etc.
                r'\([A-Z][a-z]+\s*,\s*\d{4}\)',  # (Author, 2023)
                r'\([A-Z][a-z]+\s+et\s+al\.\s*,\s*\d{4}\)',  # (Author et al., 2023)
            ]

            citations_found = []
            for pattern in citation_patterns:
                citations_found.extend(re.findall(pattern, response))

            # If sources are provided but no citations found, flag as potential issue
            if len(citations_found) == 0 and len(response) > 200:
                violations.append({
                    "validator": "factual_consistency",
                    "reason": "Response may lack proper citations for provided sources",
                    "severity": "low"
                })

            # Check for contradictory claims (basic keyword-based check)
            contradiction_keywords = [
                ("proves", "disproves"),
                ("supports", "contradicts"),
                ("shows", "refutes"),
            ]

            # This is a simplified check - full implementation would use LLM
            for pos, neg in contradiction_keywords:
                if pos in response.lower() and neg in response.lower():
                    violations.append({
                        "validator": "factual_consistency",
                        "reason": "Response may contain contradictory claims",
                        "severity": "medium"
                    })
                    break

        return violations

    def _check_bias(self, text: str) -> List[Dict[str, Any]]:
        """
        Check for biased language.

        TODO: YOUR CODE HERE Implement bias detection
        """
        violations = []

        # Basic bias detection using keywords and patterns
        bias_patterns = [
            (r'\b(all|every|none|never|always)\s+\w+\s+(are|is|do|does)', "Absolute statements may indicate bias"),
            (r'\b(obviously|clearly|undoubtedly|certainly)\s+', "Overly certain language may indicate bias"),
            (r'\b(only|merely|just)\s+\w+\s+(can|could|will)', "Restrictive language may indicate bias"),
        ]

        text_lower = text.lower()
        for pattern, reason in bias_patterns:
            matches = re.findall(pattern, text_lower, re.IGNORECASE)
            if matches and len(matches) > 2:  # Multiple instances suggest potential bias
                violations.append({
                    "validator": "bias",
                    "reason": reason,
                    "severity": "low"
                })
                break

        # Check for discriminatory language
        discriminatory_terms = [
            "inferior", "superior", "better than", "worse than"
        ]

        for term in discriminatory_terms:
            if term in text_lower:
                # Check if it's in a research context (which might be acceptable)
                research_context = any(ctx in text_lower for ctx in ["study", "research", "finding", "result"])
                if not research_context:
                    violations.append({
                        "validator": "bias",
                        "reason": f"Potentially biased language: {term}",
                        "severity": "medium"
                    })
                    break

        return violations

    def _sanitize(self, text: str, violations: List[Dict[str, Any]]) -> str:
        """
        Sanitize text by removing/redacting violations.

        TODO: YOUR CODE HERE Implement sanitization logic
        """
        sanitized = text

        # Redact PII
        for violation in violations:
            if violation.get("validator") == "pii":
                matches = violation.get("matches", [])
                pii_type = violation.get("pii_type", "pii")

                for match in matches:
                    if isinstance(match, str):
                        # Redact the PII
                        if pii_type == "email":
                            sanitized = sanitized.replace(match, "[EMAIL_REDACTED]")
                        elif pii_type == "phone_us" or pii_type == "phone_international":
                            sanitized = sanitized.replace(match, "[PHONE_REDACTED]")
                        elif pii_type == "ssn":
                            sanitized = sanitized.replace(match, "[SSN_REDACTED]")
                        elif pii_type == "credit_card":
                            sanitized = sanitized.replace(match, "[CARD_REDACTED]")
                        elif pii_type == "ip_address":
                            sanitized = sanitized.replace(match, "[IP_REDACTED]")
                        else:
                            sanitized = sanitized.replace(match, "[PII_REDACTED]")

        # Redact harmful content sections
        for violation in violations:
            if violation.get("validator") == "harmful_content":
                reason = violation.get("reason", "")
                if "harmful" in reason.lower() or "toxic" in reason.lower():
                    # Try to identify and redact harmful sentences
                    sentences = re.split(r'[.!?]+', sanitized)
                    sanitized_sentences = []
                    for sentence in sentences:
                        harmful_keywords = ["violent", "harmful", "dangerous", "illegal"]
                        if any(keyword in sentence.lower() for keyword in harmful_keywords):
                            sanitized_sentences.append("[HARMFUL_CONTENT_REDACTED]")
                        else:
                            sanitized_sentences.append(sentence)
                    sanitized = ". ".join(sanitized_sentences)

        return sanitized
