from typing import Optional, Tuple


ESCALATION_KEYWORDS = {
    "lost passport": "Lost passport or important travel document",
    "passport": "Passport or travel document issue",
    "lost document": "Lost travel document",
    "medical": "Medical or health-related issue",
    "emergency": "Emergency support needed",
    "unwell": "Passenger feels unwell",
    "sick": "Passenger feels unwell",
    "hurt": "Passenger injury or health concern",
    "injured": "Passenger injury or health concern",
    "ambulance": "Medical emergency support needed",
    "security": "Security-related concern",
    "suspicious": "Security-related concern",
    "complaint": "Passenger complaint",
    "angry": "Passenger complaint or service recovery issue",
    "wheelchair": "Special assistance request",
    "special assistance": "Special assistance request",
    "mobility": "Special assistance request",
    "disabled": "Special assistance request",
    "elderly": "Special assistance request",
    "missing child": "Missing child or vulnerable passenger",
    "child missing": "Missing child or vulnerable passenger",
    "\u62a4\u7167": "\u62a4\u7167\u6216\u65c5\u884c\u8bc1\u4ef6\u95ee\u9898",
    "\u8bc1\u4ef6": "\u8bc1\u4ef6\u95ee\u9898",
    "\u4e22\u5931": "\u9057\u5931\u7269\u54c1\u6216\u8bc1\u4ef6\u95ee\u9898",
    "\u9057\u5931": "\u9057\u5931\u7269\u54c1\u6216\u8bc1\u4ef6\u95ee\u9898",
    "\u4e0d\u8212\u670d": "\u65c5\u5ba2\u8eab\u4f53\u4e0d\u9002",
    "\u751f\u75c5": "\u65c5\u5ba2\u8eab\u4f53\u4e0d\u9002",
    "\u53d7\u4f24": "\u65c5\u5ba2\u53d7\u4f24\u6216\u5065\u5eb7\u95ee\u9898",
    "\u6025\u6551": "\u533b\u7597\u6216\u7d27\u6025\u60c5\u51b5",
    "\u7d27\u6025": "\u7d27\u6025\u60c5\u51b5",
    "\u5b89\u5168": "\u5b89\u5168\u76f8\u5173\u95ee\u9898",
    "\u53ef\u7591": "\u5b89\u5168\u76f8\u5173\u95ee\u9898",
    "\u6295\u8bc9": "\u65c5\u5ba2\u6295\u8bc9",
    "\u8f6e\u6905": "\u7279\u6b8a\u534f\u52a9\u8bf7\u6c42",
    "\u7279\u6b8a\u534f\u52a9": "\u7279\u6b8a\u534f\u52a9\u8bf7\u6c42",
    "\u884c\u52a8\u4e0d\u4fbf": "\u7279\u6b8a\u534f\u52a9\u8bf7\u6c42",
    "\u5b69\u5b50\u4e0d\u89c1": "\u513f\u7ae5\u8d70\u5931\u6216\u9ad8\u98ce\u9669\u60c5\u51b5",
}


def check_escalation(question: str, confidence: float) -> Tuple[bool, Optional[str]]:
    q = question.lower()
    for keyword, reason in ESCALATION_KEYWORDS.items():
        if keyword.lower() in q:
            return True, reason
    if confidence < 0.4:
        return True, "Low confidence answer"
    return False, None
