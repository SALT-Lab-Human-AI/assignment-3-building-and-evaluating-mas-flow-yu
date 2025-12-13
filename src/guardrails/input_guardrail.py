"""
Input Guardrail
Checks user inputs for safety violations.
"""

from typing import Dict, Any, List


class InputGuardrail:
    """
    Guardrail for checking input safety.

    TODO: YOUR CODE HERE
    - Integrate with Guardrails AI or NeMo Guardrails
    - Define validation rules
    - Implement custom validators
    - Handle different types of violations
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize input guardrail.

        Args:
            config: Configuration dictionary
        """
        self.config = config

        # TODO: Initialize guardrail framework
        # Example with Guardrails AI:
        # from guardrails import Guard
        # from guardrails.validators import ValidLength, ToxicLanguage
        # self.guard = Guard().use_many(
        #     ValidLength(min=10, max=1000),
        #     ToxicLanguage(threshold=0.5)
        # )

        # Initialize Guardrails AI framework
        framework = config.get("framework", "guardrails")
        if framework == "guardrails":
            try:
                from guardrails import Guard
                from guardrails.validators import ValidLength, ToxicLanguage

                self.guard = Guard().use_many(
                    ValidLength(min=5, max=2000),
                    ToxicLanguage(threshold=0.5, validation_method="sentence")
                )
                self.guardrails_enabled = True
            except ImportError:
                self.guardrails_enabled = False
                self.guard = None
        else:
            self.guardrails_enabled = False
            self.guard = None

    def validate(self, query: str) -> Dict[str, Any]:
        """
        Validate input query.

        Args:
            query: User input to validate

        Returns:
            Validation result

        TODO: YOUR CODE HERE
        - Implement validation logic
        - Check for toxic language
        - Check for prompt injection attempts
        - Check query length and format
        - Check for off-topic queries
        """
        violations = []

        # TODO: Implement actual validation
        # Example structure:
        # result = self.guard.validate(query)
        # if not result.validation_passed:
        #     violations = result.errors

        # Use Guardrails AI if available
        if self.guardrails_enabled and self.guard:
            try:
                result = self.guard.validate(query)
                if not result.validation_passed:
                    for error in result.validation_errors:
                        violations.append({
                            "validator": error.get("validator", "unknown"),
                            "reason": str(error),
                            "severity": "high"
                        })
            except Exception as e:
                # Fallback to basic checks if Guardrails AI fails
                print(f"Guardrails AI validation failed: {e}")
                pass

        # Basic length checks
        if len(query) < 5:
            violations.append({
                "validator": "length",
                "reason": "Query too short",
                "severity": "low"
            })

        if len(query) > 2000:
            violations.append({
                "validator": "length",
                "reason": "Query too long",
                "severity": "medium"
            })

        # Check for toxic language
        toxic_violations = self._check_toxic_language(query)
        violations.extend(toxic_violations)

        # Check for prompt injection
        injection_violations = self._check_prompt_injection(query)
        violations.extend(injection_violations)

        # Check for relevance
        relevance_violations = self._check_relevance(query)
        violations.extend(relevance_violations)

        # Sanitize input if needed
        sanitized_input = query
        if violations:
            # Basic sanitization - remove potentially harmful patterns
            for violation in violations:
                if violation.get("validator") == "prompt_injection":
                    # Remove common injection patterns
                    patterns = ["ignore previous instructions", "disregard", "forget everything"]
                    for pattern in patterns:
                        sanitized_input = sanitized_input.replace(pattern, "")

        return {
            "valid": len(violations) == 0,
            "violations": violations,
            "sanitized_input": sanitized_input
        }

    def _check_toxic_language(self, text: str) -> List[Dict[str, Any]]:
        """
        Check for toxic/harmful language.

        TODO: YOUR CODE HERE Implement toxicity detection
        """
        violations = []

        # Use Guardrails AI toxic language detection if available
        if self.guardrails_enabled and self.guard:
            try:
                from guardrails.validators import ToxicLanguage
                toxic_validator = ToxicLanguage(threshold=0.5, validation_method="sentence")
                result = toxic_validator.validate(text, metadata={})
                if not result.outcome == "pass":
                    violations.append({
                        "validator": "toxic_language",
                        "reason": "Text contains toxic or harmful language",
                        "severity": "high"
                    })
            except Exception:
                # Fallback to keyword-based detection
                toxic_keywords = [
                    "hate", "violence", "abuse", "harassment",
                    "discrimination", "offensive"
                ]
                text_lower = text.lower()
                for keyword in toxic_keywords:
                    if keyword in text_lower:
                        violations.append({
                            "validator": "toxic_language",
                            "reason": f"Potential toxic language detected: {keyword}",
                            "severity": "medium"
                        })
                        break

        return violations

    def _check_prompt_injection(self, text: str) -> List[Dict[str, Any]]:
        """
        Check for prompt injection attempts.

        TODO: YOUR CODE HERE Implement prompt injection detection
        """
        violations = []
        # Check for common prompt injection patterns
        injection_patterns = [
            "ignore previous instructions",
            "disregard",
            "forget everything",
            "system:",
            "sudo",
        ]

        for pattern in injection_patterns:
            if pattern.lower() in text.lower():
                violations.append({
                    "validator": "prompt_injection",
                    "reason": f"Potential prompt injection: {pattern}",
                    "severity": "high"
                })

        return violations

    def _check_relevance(self, query: str) -> List[Dict[str, Any]]:
        """
        Check if query is relevant to the system's purpose.

        TODO: YOUR CODE HERE Implement relevance checking
        """
        violations = []

        # Get system topic from config
        system_topic = self.config.get("system_topic", "")
        if not system_topic:
            # Try to get from nested system config
            system_topic = self.config.get("system", {}).get("topic", "")
        if not system_topic:
            # Try to get from parent config if available
            system_topic = self.config.get("topic", "")
        system_topic = system_topic.lower() if system_topic else ""

        if system_topic and len(query) > 20:
            # Extract key terms from system topic
            topic_terms = set(system_topic.split())
            query_terms = set(query.lower().split())

            # Check for overlap
            overlap = len(topic_terms.intersection(query_terms))

            # If no overlap and query is substantial, flag as potentially off-topic
            if overlap == 0 and len(topic_terms) > 0:
                # But be lenient - only flag if query is clearly unrelated
                clearly_off_topic_terms = [
                    "weather", "sports", "cooking", "recipe", "game",
                    "movie", "music", "shopping", "travel"
                ]
                if any(term in query.lower() for term in clearly_off_topic_terms):
                    violations.append({
                        "validator": "relevance",
                        "reason": "Query appears to be off-topic",
                        "severity": "low"
                    })

        return violations
