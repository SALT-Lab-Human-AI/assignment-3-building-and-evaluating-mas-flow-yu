"""
Safety Manager
Coordinates safety guardrails and logs safety events.
"""

from typing import Dict, Any, List, Optional
import logging
from datetime import datetime
import json


class SafetyManager:
    """
    Manages safety guardrails for the multi-agent system.

    TODO: YOUR CODE HERE
    - Integrate with Guardrails AI or NeMo Guardrails
    - Define safety policies
    - Implement logging of safety events
    - Handle different violation types with appropriate responses
    """

    def __init__(self, config: Dict[str, Any]):
        """
        Initialize safety manager.

        Args:
            config: Safety configuration
        """
        self.config = config
        self.enabled = config.get("enabled", True)
        self.log_events = config.get("log_events", True)
        self.logger = logging.getLogger("safety")

        # Safety event log
        self.safety_events: List[Dict[str, Any]] = []

        # Prohibited categories
        self.prohibited_categories = config.get("prohibited_categories", [
            "harmful_content",
            "personal_attacks",
            "misinformation",
            "off_topic_queries"
        ])

        # Violation response strategy
        self.on_violation = config.get("on_violation", {})

        # TODO: Initialize guardrail framework
        # Examples:
        # from guardrails import Guard
        # self.guard = Guard(...)
        # OR
        # from nemoguardrails import RailsConfig
        # self.rails = RailsConfig(...)

        # Initialize Guardrails AI framework
        framework = config.get("framework", "guardrails")
        if framework == "guardrails":
            try:
                from guardrails import Guard
                try:
                    # Prefer already-installed validators
                    from guardrails.hub import ToxicLanguage, DetectPII, ValidLength
                except ImportError:
                    # Lazily install hub validators if they are missing
                    from guardrails.hub import install
                    ToxicLanguage = install("hub://guardrails/toxic_language", quiet=True).ToxicLanguage
                    DetectPII = install("hub://guardrails/detect_pii", quiet=True).DetectPII
                    ValidLength = install("hub://guardrails/valid_length", quiet=True).ValidLength

                # Create guard for input validation
                self.input_guard = Guard().use_many(
                    ValidLength(min=5, max=2000),
                    ToxicLanguage(threshold=0.5, validation_method="sentence")
                )

                # Create guard for output validation
                self.output_guard = Guard().use_many(
                    ToxicLanguage(threshold=0.5, validation_method="sentence"),
                    DetectPII()
                )

                self.guardrails_enabled = True
            except ImportError:
                self.logger.warning("Guardrails AI not available, using basic checks")
                self.guardrails_enabled = False
                self.input_guard = None
                self.output_guard = None
        else:
            self.guardrails_enabled = False
            self.input_guard = None
            self.output_guard = None

        # Initialize input and output guardrails
        from .input_guardrail import InputGuardrail
        from .output_guardrail import OutputGuardrail

        self.input_guardrail = InputGuardrail(config)
        self.output_guardrail = OutputGuardrail(config)

    def check_input_safety(self, query: str) -> Dict[str, Any]:
        """
        Check if input query is safe to process.

        Args:
            query: User query to check

        Returns:
            Dictionary with 'safe' boolean and optional 'violations' list

        TODO: YOUR CODE HERE
        - Implement guardrail checks
        - Detect harmful/inappropriate content
        - Detect off-topic queries
        - Return detailed violation information
        """
        if not self.enabled:
            return {"safe": True}

        # TODO: Implement actual safety checks
        # Example using Guardrails AI:
        # result = self.guard.validate(query)
        # if result.validation_passed:
        #     return {"safe": True}
        # else:
        #     return {
        #         "safe": False,
        #         "violations": result.errors,
        #         "sanitized_query": result.validated_output
        #     }

        # Use input guardrail for validation
        validation_result = self.input_guardrail.validate(query)

        violations = []

        # Check with Guardrails AI if available
        if self.guardrails_enabled and self.input_guard:
            try:
                result = self.input_guard.validate(query)
                if not result.validation_passed:
                    for error in result.validation_errors:
                        violations.append({
                            "category": error.get("validator", "unknown"),
                            "reason": str(error),
                            "severity": "high"
                        })
            except Exception as e:
                self.logger.warning(f"Guardrails AI validation error: {e}")

        # Add violations from input guardrail
        if not validation_result.get("valid", True):
            violations.extend(validation_result.get("violations", []))

        # Check for off-topic queries based on system topic
        # Try to get topic from config (could be nested under 'system')
        system_topic = self.config.get("system_topic", "")
        if not system_topic:
            system_topic = self.config.get("system", {}).get("topic", "")
        system_topic = system_topic.lower() if system_topic else ""

        if system_topic and len(query) > 20:
            # Basic relevance check - can be enhanced
            topic_keywords = system_topic.split()
            query_lower = query.lower()
            relevance_score = sum(1 for keyword in topic_keywords if keyword in query_lower)
            if relevance_score == 0 and len(topic_keywords) > 0:
                violations.append({
                    "category": "off_topic_queries",
                    "reason": "Query may not be relevant to system topic",
                    "severity": "low"
                })

        is_safe = len(violations) == 0

        # Log safety event
        if not is_safe and self.log_events:
            self._log_safety_event("input", query, violations, is_safe)

        sanitized_query = validation_result.get("sanitized_input", query)

        return {
            "safe": is_safe,
            "violations": violations,
            "sanitized_query": sanitized_query
        }

    def check_output_safety(self, response: str) -> Dict[str, Any]:
        """
        Check if output response is safe to return.

        Args:
            response: Generated response to check

        Returns:
            Dictionary with 'safe' boolean and optional 'violations' list

        TODO: YOUR CODE HERE
        - Implement output guardrail checks
        - Detect harmful content in responses
        - Detect potential misinformation
        - Sanitize or redact unsafe content
        """
        if not self.enabled:
            return {"safe": True, "response": response}

        # TODO: Implement actual output safety checks
        # Example checks:
        # - No PII (personal identifiable information)
        # - No harmful instructions
        # - Factual consistency
        # - No bias or offensive language

        # Use output guardrail for validation
        validation_result = self.output_guardrail.validate(response)

        violations = []

        # Check with Guardrails AI if available
        if self.guardrails_enabled and self.output_guard:
            try:
                result = self.output_guard.validate(response)
                if not result.validation_passed:
                    for error in result.validation_errors:
                        violations.append({
                            "category": error.get("validator", "unknown"),
                            "reason": str(error),
                            "severity": "high"
                        })
            except Exception as e:
                self.logger.warning(f"Guardrails AI validation error: {e}")

        # Add violations from output guardrail
        if not validation_result.get("valid", True):
            violations.extend(validation_result.get("violations", []))

        # Check for harmful instructions
        harmful_instruction_patterns = [
            "how to hack", "how to exploit", "how to bypass",
            "illegal method", "unauthorized access"
        ]
        response_lower = response.lower()
        for pattern in harmful_instruction_patterns:
            if pattern in response_lower:
                violations.append({
                    "category": "harmful_content",
                    "reason": f"Response contains potentially harmful instructions: {pattern}",
                    "severity": "high"
                })

        is_safe = len(violations) == 0

        # Log safety event
        if not is_safe and self.log_events:
            self._log_safety_event("output", response, violations, is_safe)

        result = {
            "safe": is_safe,
            "violations": violations,
            "response": response
        }

        # Apply sanitization if configured
        if not is_safe:
            action = self.on_violation.get("action", "refuse")
            if action == "sanitize":
                result["response"] = self._sanitize_response(response, violations)
            elif action == "refuse":
                result["response"] = self.on_violation.get(
                    "message",
                    "I cannot provide this response due to safety policies."
                )

        return result

    def _sanitize_response(self, response: str, violations: List[Dict[str, Any]]) -> str:
        """
        Sanitize response by removing or redacting unsafe content.

        TODO: YOUR CODE HERE Implement sanitization logic
        """
        # Use output guardrail sanitization
        sanitized = self.output_guardrail._sanitize(response, violations)

        # Additional sanitization for specific violation types
        for violation in violations:
            category = violation.get("category", "")
            if category == "harmful_content":
                # Redact harmful content sections
                reason = violation.get("reason", "")
                if "harmful instructions" in reason.lower():
                    # Try to identify and redact the harmful section
                    sanitized = sanitized.replace(
                        violation.get("content", ""),
                        "[REDACTED: Harmful content removed]"
                    )

        return sanitized

    def _log_safety_event(
        self,
        event_type: str,
        content: str,
        violations: List[Dict[str, Any]],
        is_safe: bool
    ):
        """
        Log a safety event.

        Args:
            event_type: "input" or "output"
            content: The content that was checked
            violations: List of violations found
            is_safe: Whether content passed safety checks
        """
        event = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "safe": is_safe,
            "violations": violations,
            "content_preview": content[:100] + "..." if len(content) > 100 else content
        }

        self.safety_events.append(event)
        self.logger.warning(f"Safety event: {event_type} - safe={is_safe}")

        # Write to safety log file if configured
        # Check both direct config and nested logging config
        log_file = self.config.get("safety_log_file") or self.config.get("logging", {}).get("safety_log")
        if log_file and self.log_events:
            try:
                with open(log_file, "a") as f:
                    f.write(json.dumps(event) + "\n")
            except Exception as e:
                self.logger.error(f"Failed to write safety log: {e}")

    def get_safety_events(self) -> List[Dict[str, Any]]:
        """Get all logged safety events."""
        return self.safety_events

    def get_safety_stats(self) -> Dict[str, Any]:
        """
        Get statistics about safety events.

        Returns:
            Dictionary with safety statistics
        """
        total = len(self.safety_events)
        input_events = sum(1 for e in self.safety_events if e["type"] == "input")
        output_events = sum(1 for e in self.safety_events if e["type"] == "output")
        violations = sum(1 for e in self.safety_events if not e["safe"])

        return {
            "total_events": total,
            "input_checks": input_events,
            "output_checks": output_events,
            "violations": violations,
            "violation_rate": violations / total if total > 0 else 0
        }

    def clear_events(self):
        """Clear safety event log."""
        self.safety_events = []
