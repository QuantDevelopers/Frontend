import re

ARABIC_TO_PERSIAN_MAP = {
    'ي': 'ی', 'ى': 'ی', 'ك': 'ک', 'ة': 'ه', 'ؤ': 'و',
    'إ': 'ا', 'أ': 'ا', 'آ': 'آ',
    '١': '۱', '٢': '۲', '٣': '۳', '٤': '۴', '٥': '۵',
    '٦': '۶', '٧': '۷', '٨': '۸', '٩': '۹', '٠': '۰',
}

def normalize_persian(text: str) -> str:
    if not text:
        return ""
    result = text
    for ar, fa in ARABIC_TO_PERSIAN_MAP.items():
        result = result.replace(ar, fa)
    return re.sub(r'\s+', ' ', result).strip()
