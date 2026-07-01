from typing import Dict, List

from backend.escalation import check_escalation
from backend.lightrag_client import lightrag_client
from backend.rag_service import classify_question, confidence_from_retrieval, detect_language, retrieve


class AirportHelpdeskAgent:
    """
    Controlled, task specific workflow for the airport helpdesk prototype.

    Default retrieval uses LightRAG when available. Local RAG-lite remains the
    emergency fallback so the demo keeps working without paid LLM calls.
    """

    def run(self, question: str, preferred_language: str = "auto") -> Dict:
        trace: List[str] = []

        language = detect_language(question, preferred_language)
        trace.append(f"detect_language -> {language}")

        category = classify_question(question, language=language)
        trace.append(f"classify_question -> {category}")

        escalate, reason = check_escalation(question, confidence=1.0)
        trace.append("escalation_guard -> escalate" if escalate else "escalation_guard -> continue retrieval")

        if escalate:
            retrieved = retrieve(question, language=language, top_k=3)
            confidence = confidence_from_retrieval(retrieved)
            answer = self._compose_answer(
                language=language,
                category=category,
                retrieved=retrieved,
                escalate=True,
                reason=reason,
            )
            trace.append("retrieve_airport_knowledge -> skipped LightRAG for escalation case")
            trace.append("compose_answer -> completed")
            return self._result(
                answer=answer,
                language=language,
                category=category,
                confidence=confidence,
                escalate=True,
                reason=reason,
                retrieval_source="none",
                retrieved=retrieved,
                trace=trace,
            )

        lightrag_result = lightrag_client.query(question, language)
        if lightrag_result:
            retrieved = lightrag_result.get("retrieved_context", [])
            answer = self._compose_lightrag_answer(
                language=language,
                lightrag_answer=lightrag_result.get("answer", ""),
                retrieved=retrieved,
            )
            trace.append("retrieve_airport_knowledge -> LightRAG success")
            trace.append("estimate_confidence -> 0.78")
            trace.append("compose_answer -> completed")
            return self._result(
                answer=answer,
                language=language,
                category=category,
                confidence=0.78,
                escalate=False,
                reason=None,
                retrieval_source="lightrag",
                retrieved=retrieved,
                trace=trace,
            )

        if lightrag_client.is_enabled():
            trace.append("retrieve_airport_knowledge -> LightRAG empty result, fallback to local RAG")
        else:
            trace.append("retrieve_airport_knowledge -> LightRAG disabled, using local RAG")
        retrieved = retrieve(question, language=language, top_k=3)
        if retrieved:
            category = retrieved[0]["category"]
        confidence = confidence_from_retrieval(retrieved)
        low_conf_escalate, low_conf_reason = check_escalation(question, confidence)
        trace.append(f"estimate_confidence -> {confidence:.2f}")
        if low_conf_escalate:
            trace.append("escalation_guard -> escalate after local fallback confidence check")
        answer = self._compose_answer(
            language=language,
            category=category,
            retrieved=retrieved,
            escalate=low_conf_escalate,
            reason=low_conf_reason,
        )
        trace.append("compose_answer -> completed")
        return self._result(
            answer=answer,
            language=language,
            category=category,
            confidence=confidence,
            escalate=low_conf_escalate,
            reason=low_conf_reason,
            retrieval_source="local_rag_fallback" if lightrag_client.is_enabled() else "local_rag",
            retrieved=retrieved,
            trace=trace,
        )

    def _result(
        self,
        answer: str,
        language: str,
        category: str,
        confidence: float,
        escalate: bool,
        reason: str | None,
        retrieval_source: str,
        retrieved: List[Dict],
        trace: List[str],
    ) -> Dict:
        return {
            "answer": answer,
            "language": language,
            "category": category,
            "confidence": confidence,
            "escalate": escalate,
            "escalation_reason": reason,
            "retrieval_source": retrieval_source,
            "retrieved_context": retrieved,
            "agent_trace": trace,
        }

    def _compose_lightrag_answer(self, language: str, lightrag_answer: str, retrieved: List[Dict]) -> str:
        context = retrieved[0]["content"] if retrieved else ""
        if language == "zh":
            if lightrag_answer:
                return (
                    f"\u6839\u636e LightRAG \u68c0\u7d22\u7ed3\u679c\uff1a{lightrag_answer}\n\n"
                    "\u5982\u679c\u4f60\u4ecd\u4e0d\u786e\u5b9a\uff0c\u8bf7\u524d\u5f80\u6700\u8fd1\u7684\u673a\u573a\u54a8\u8be2\u67dc\u53f0\uff0c"
                    "\u6216\u8bf7\u6c42\u89c6\u9891\u5ba2\u670d\u534f\u52a9\u3002"
                )
            return (
                f"\u6839\u636e LightRAG \u68c0\u7d22\u5230\u7684\u673a\u573a\u4fe1\u606f\uff1a{context}\n\n"
                "\u5982\u679c\u4f60\u4ecd\u4e0d\u786e\u5b9a\uff0c\u8bf7\u8054\u7cfb\u673a\u573a\u5de5\u4f5c\u4eba\u5458\u3002"
            )
        if lightrag_answer:
            return (
                f"Based on LightRAG retrieval: {lightrag_answer}\n\n"
                "If you are still unsure, please go to the nearest airport information counter "
                "or request video concierge support."
            )
        return (
            f"Based on LightRAG retrieval: {context}\n\n"
            "If you are still unsure, please contact airport staff."
        )

    def _compose_answer(
        self,
        language: str,
        category: str,
        retrieved: List[Dict],
        escalate: bool,
        reason: str | None,
    ) -> str:
        context = retrieved[0]["content"] if retrieved else ""

        if language == "zh":
            if escalate:
                reason_text = reason or "\u9700\u8981\u8fdb\u4e00\u6b65\u786e\u8ba4"
                return (
                    "\u8fd9\u4e2a\u95ee\u9898\u9700\u8981\u4eba\u5de5\u6216\u89c6\u9891\u5ba2\u670d\u534f\u52a9\u3002"
                    f"\u539f\u56e0\uff1a{reason_text}\u3002\n\n"
                    "\u8bf7\u8054\u7cfb\u673a\u573a\u5de5\u4f5c\u4eba\u5458\u3001\u54a8\u8be2\u67dc\u53f0\u6216\u89c6\u9891\u5ba2\u670d\u5904\u7406\u3002"
                    "\u672c\u52a9\u624b\u53ef\u4ee5\u63d0\u4f9b\u76f8\u5173\u673a\u573a\u4fe1\u606f\uff0c"
                    "\u4f46\u4e0d\u66ff\u4ee3\u4eba\u5de5\u5904\u7406\u9ad8\u98ce\u9669\u6216\u654f\u611f\u573a\u666f\u3002\n\n"
                    f"\u76f8\u5173\u673a\u573a\u4fe1\u606f\uff1a{context}"
                )
            if category == "flight_info":
                return (
                    "\u8bf7\u67e5\u770b\u673a\u573a\u5b98\u65b9\u822a\u73ed\u663e\u793a\u5c4f\u6216\u822a\u7a7a\u516c\u53f8\u901a\u77e5\u3002"
                    "\u672c\u539f\u578b\u4e0d\u8fde\u63a5\u5b9e\u65f6\u822a\u73ed\u7cfb\u7edf\uff0c"
                    "\u4e0d\u4f1a\u7f16\u9020\u767b\u673a\u53e3\u6216\u5ef6\u8bef\u4fe1\u606f\u3002\n\n"
                    f"\u76f8\u5173\u4fe1\u606f\uff1a{context}"
                )
            return (
                f"\u6839\u636e\u672c\u5730\u673a\u573a\u77e5\u8bc6\u5e93\uff1a{context}\n\n"
                "\u5982\u679c\u4f60\u4ecd\u4e0d\u786e\u5b9a\uff0c\u8bf7\u524d\u5f80\u6700\u8fd1\u7684\u673a\u573a\u54a8\u8be2\u67dc\u53f0\uff0c"
                "\u6216\u8bf7\u6c42\u89c6\u9891\u5ba2\u670d\u534f\u52a9\u3002"
            )

        if escalate:
            return (
                f"This case needs human or video concierge assistance. Reason: "
                f"{reason or 'further confirmation is needed'}.\n\n"
                "Please contact airport staff, an information counter, airline staff, "
                "or use video concierge support if available. This assistant can provide "
                "related airport information, but it should not replace human handling "
                "for sensitive or high-risk cases.\n\n"
                f"Relevant airport information: {context}"
            )
        if category == "flight_info":
            return (
                "Please check the official flight information display screens, airline notifications, "
                "or the airport's official flight information channel for real-time status. "
                "This prototype does not connect to live flight systems, so it will not invent flight delays, "
                "gate changes, or boarding information.\n\n"
                f"Relevant information: {context}"
            )
        return (
            f"Based on the local airport knowledge base: {context}\n\n"
            "If you are still unsure, please go to the nearest airport information counter "
            "or request video concierge support."
        )


agent = AirportHelpdeskAgent()
