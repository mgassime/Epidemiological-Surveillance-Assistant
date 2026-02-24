# i18n.py
from app_state import get_language

UI = {
    "en": {
        "status": "Status",
        "refresh": "Refresh",
        "delete": "Delete",
    },
    "ar": {
        "status": "الحالة",
        "refresh": "تحديث",
        "delete": "حذف",
    }
}

def t(text: str) -> str:
    """
    Minimal-impact translator:
    - Uses English text as key
    - Falls back safely
    """
    lang = get_language()
    return UI.get(lang, {}).get(text, text)
UI["ar"].update({
    "Language": "اللغة",
    "Epidemiological Surveillance Assistant": "مساعد الترصد الوبائي",
    "Decision support platform for disease surveillance. All outputs must be reviewed by the surveillance focal point.":
        "منصة دعم القرار لترصد الأمراض. يجب مراجعة جميع المخرجات من قبل نقطة الاتصال للترصد.",
    "Case Definition Screening": "تحري تعريف الحالة",
    "Alert & Outbreak Checker": "فحص الإنذار والتفشي",
    "Confirm Diagnosis": "تأكيد التشخيص",
    "Investigation Support": "دعم التحقيق",
    "Data": "البيانات",
    "Data Dashboard": "لوحة البيانات",
    "Control & Prevention Measures": "إجراءات الوقاية والمكافحة",
    "Develop Hypotheses": "تطوير الفرضيات",
    "Descriptive Epidemiology": "الوبائيات الوصفية",
    "History": "السجل",
})
