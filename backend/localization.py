import re


TRANSLATIONS = {

    "Your delivery has been rescheduled.": {
        "hi": "आपकी डिलीवरी का समय बदल दिया गया है।",
        "hinglish": "Aapki delivery reschedule kar di gayi hai.",
        "ta": "உங்கள் டெலிவரி மறுதிட்டமிடப்பட்டது."
    },

    "Your corrected address has been updated.": {
        "hi": "आपका सही पता अपडेट कर दिया गया है।",
        "hinglish": "Aapka corrected address update kar diya gaya hai.",
        "ta": "உங்கள் திருத்தப்பட்ட முகவரி புதுப்பிக்கப்பட்டது."
    },

    "Your request to switch to prepaid has been recorded. Payment is pending.": {
        "hi": "प्रीपेड भुगतान का अनुरोध दर्ज हो गया है। भुगतान अभी बाकी है।",
        "hinglish": "Prepaid payment request record ho gayi hai. Payment abhi pending hai.",
        "ta": "முன்பணம் செலுத்தும் கோரிக்கை பதிவு செய்யப்பட்டது. பணம் செலுத்துவது நிலுவையில் உள்ளது."
    },

    "Your return request has been recorded.": {
        "hi": "आपका पार्सल वापस करने का अनुरोध दर्ज हो गया है।",
        "hinglish": "Aapki parcel return request record ho gayi hai.",
        "ta": "உங்கள் பார்சலைத் திருப்பி அனுப்பும் கோரிக்கை பதிவு செய்யப்பட்டது."
    },

    "Your opt-out request has been recorded.": {
        "hi": "आपका संदेश बंद करने का अनुरोध दर्ज हो गया है।",
        "hinglish": "Aapki messages band karne ki request record ho gayi hai.",
        "ta": "செய்திகளை நிறுத்தும் உங்கள் கோரிக்கை பதிவு செய்யப்பட்டது."
    },

    "Human assistance is required.": {
        "hi": "आपके अनुरोध के लिए मानव सहायता की आवश्यकता है।",
        "hinglish": "Aapki request ke liye human agent ki zaroorat hai.",
        "ta": "உங்கள் கோரிக்கைக்கு மனித உதவி தேவைப்படுகிறது."
    },

    "Please complete the secure address form.": {
        "hi": "कृपया सुरक्षित फॉर्म में अपना सही पता भरें।",
        "hinglish": "Please secure address form mein apna sahi address bharein.",
        "ta": "பாதுகாப்பான முகவரி படிவத்தை நிரப்பவும்."
    },

    "Please review your corrected address in the form. Reply YES to confirm or NO to cancel.": {
        "hi": "कृपया अपना सही पता जांचें। पुष्टि के लिए YES और रद्द करने के लिए NO लिखें।",
        "hinglish": "Apna corrected address check karein. Confirm karne ke liye YES aur cancel karne ke liye NO likhein.",
        "ta": "திருத்தப்பட்ட முகவரியைச் சரிபார்க்கவும். உறுதிப்படுத்த YES அல்லது ரத்து செய்ய NO என பதிலளிக்கவும்."
    },

    "Would you like to switch to prepaid? Reply YES or NO.": {
        "hi": "क्या आप प्रीपेड भुगतान करना चाहते हैं? YES या NO लिखें।",
        "hinglish": "Kya aap prepaid payment karna chahte hain? YES ya NO likhein.",
        "ta": "முன்பணம் செலுத்த விரும்புகிறீர்களா? YES அல்லது NO என பதிலளிக்கவும்."
    },

    "Please confirm that you no longer want this shipment. Reply YES or NO.": {
        "hi": "कृपया पुष्टि करें कि आपको यह पार्सल नहीं चाहिए। YES या NO लिखें।",
        "hinglish": "Please confirm karein ki aapko parcel nahi chahiye. YES ya NO likhein.",
        "ta": "இந்த பார்சல் வேண்டாம் என்பதை உறுதிப்படுத்தவும். YES அல்லது NO என பதிலளிக்கவும்."
    },

    "Select a date within the next 3 days.": {
        "hi": "कृपया अगले 3 दिनों के अंदर की तारीख चुनें।",
        "hinglish": "Please agle 3 din ke andar ki date select karein.",
        "ta": "அடுத்த 3 நாட்களுக்குள் ஒரு தேதியைத் தேர்ந்தெடுக்கவும்."
    },

    "This pincode is not serviceable. Please provide a serviceable delivery address.": {
        "hi": "इस पिनकोड पर डिलीवरी उपलब्ध नहीं है। कृपया दूसरा पता दें।",
        "hinglish": "Is pincode par delivery available nahi hai. Please doosra address dein.",
        "ta": "இந்த அஞ்சல் குறியீட்டில் டெலிவரி கிடைக்கவில்லை. வேறு முகவரியை வழங்கவும்."
    },

    "Your request has been recorded, but the TMS update could not yet be confirmed.": {
        "hi": "आपका अनुरोध दर्ज हो गया है, लेकिन अपडेट की पुष्टि अभी नहीं हुई है।",
        "hinglish": "Aapki request record ho gayi hai, lekin TMS update abhi confirm nahi hua hai.",
        "ta": "உங்கள் கோரிக்கை பதிவு செய்யப்பட்டது. ஆனால் புதுப்பிப்பு இன்னும் உறுதிப்படுத்தப்படவில்லை."
    }
}


SLOTS = {
    "morning": {
        "hi": "सुबह",
        "hinglish": "subah",
        "ta": "காலை"
    },
    "afternoon": {
        "hi": "दोपहर",
        "hinglish": "dopahar",
        "ta": "மதியம்"
    },
    "evening": {
        "hi": "शाम",
        "hinglish": "shaam",
        "ta": "மாலை"
    }
}


def localize_reply(reply, language):

    if not reply or language == "en":
        return reply

    # Translate fixed response templates.

    translations = TRANSLATIONS.get(reply)

    if translations:
        return translations.get(language, reply)

    # Translate dynamic reschedule confirmation.

    match = re.fullmatch(
        r"Confirm delivery on (\d{4}-\d{2}-\d{2}) "
        r"during the (morning|afternoon|evening) slot\. "
        r"Reply YES or NO\.",
        reply
    )

    if match:

        date, slot = match.groups()

        local_slot = SLOTS[slot].get(
            language,
            slot
        )

        if language == "hi":
            return (
                f"क्या आप {date} को {local_slot} "
                "डिलीवरी चाहते हैं? YES या NO लिखें।"
            )

        if language == "hinglish":
            return (
                f"Kya aap {date} ko {local_slot} "
                "delivery chahte hain? YES ya NO likhein."
            )

        if language == "ta":
            return (
                f"{date} அன்று {local_slot} டெலிவரியை "
                "உறுதிப்படுத்த YES அல்லது NO என பதிலளிக்கவும்."
            )

    # Preserve the original response if no
    # translation is available.

    return reply
