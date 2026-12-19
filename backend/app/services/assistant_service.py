"""Multilingual Gemini AI Farmer Assistant (English, Hindi, Bengali).

Uses the current `google-genai` SDK strictly server-side so GEMINI_API_KEY
is never exposed to clients. Falls back cleanly to a context-aware
multilingual FAQ assistant when GEMINI_API_KEY is missing or unreachable.
"""

from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging_config import logger
from app.models.models import (
    Crop,
    FarmerProfile,
    PricePrediction,
    SpoilageAssessment,
    User,
)
from app.services.market_provider import market_provider


LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi (Devanagari script)",
    "bn": "Bengali (Bangla script)",
}


def _build_farmer_context(db: Session, user: User, selected_crop: Optional[str]) -> Dict[str, Any]:
    profile = db.query(FarmerProfile).filter(FarmerProfile.user_id == user.id).first()
    crops = db.query(Crop).filter(Crop.user_id == user.id).limit(6).all()
    focus_crop = selected_crop or (crops[0].crop_name if crops else "Tomato")

    price_info = market_provider.get_latest_prices(
        db,
        crop_name=focus_crop,
        user_lat=profile.latitude if profile else None,
        user_lng=profile.longitude if profile else None,
        try_live=False,
    )
    top_markets = sorted(
        price_info["records"],
        key=lambda r: r["modal_price"],
        reverse=True,
    )[:4]

    latest_spoilage = (
        db.query(SpoilageAssessment)
        .filter(SpoilageAssessment.user_id == user.id)
        .order_by(SpoilageAssessment.created_at.desc())
        .first()
    )
    latest_pred = (
        db.query(PricePrediction)
        .filter(PricePrediction.user_id == user.id)
        .order_by(PricePrediction.created_at.desc())
        .first()
    )

    return {
        "farmer_name": user.full_name,
        "location": f"{profile.village + ', ' if profile and profile.village else ''}{profile.district if profile else 'Unknown'}, {profile.state if profile else 'India'}",
        "registered_crops": [f"{c.crop_name} ({c.quantity_quintals} qtl, {c.status})" for c in crops],
        "focus_crop": focus_crop,
        "market_data_source": price_info["data_source"],
        "top_markets": [
            {
                "market": m["market_name"],
                "state": m["state"],
                "modal_price_inr_qtl": m["modal_price"],
                "distance_km": m.get("distance_km"),
            }
            for m in top_markets
        ],
        "latest_spoilage": (
            {
                "crop": latest_spoilage.crop_name,
                "risk_category": latest_spoilage.risk_category,
                "risk_score": latest_spoilage.risk_score,
            }
            if latest_spoilage
            else None
        ),
        "latest_prediction": (
            {
                "crop": latest_pred.crop_name,
                "market": latest_pred.market_name,
                "current": latest_pred.current_modal_price,
                "predicted": latest_pred.predicted_modal_price,
                "trend": latest_pred.trend_direction,
                "confidence": latest_pred.confidence_level,
            }
            if latest_pred
            else None
        ),
    }


def _fallback_answer(message: str, language: str, ctx: Dict[str, Any]) -> str:
    q = message.lower()
    top = ctx["top_markets"]
    crop = ctx["focus_crop"]
    best_market_text = ""
    if top:
        best = top[0]
        dist_str = f" (~{best['distance_km']} km)" if best.get("distance_km") is not None else ""
        best_market_text = f"{best['market']} ({best['state']}){dist_str}: ₹{best['modal_price_inr_qtl']:.0f}/qtl [{ctx['market_data_source']}]"

    is_price = any(k in q for k in ["price", "mandi", "market", "sell", "rate", "दाम", "भाव", "मंडी", "বেচ", "দাম", "বাজার", "বিক্রি", "কোথায়"])
    is_spoilage = any(k in q for k in ["store", "storage", "spoil", "rot", "fresh", "temperature", "खराब", "स्टोर", "भंडारण", "সংরক্ষণ", "নষ্ট", "পচন"])
    is_transport = any(k in q for k in ["transport", "truck", "van", "logistics", "route", "परिवहन", "गाड़ी", "ট্রাক", "পরিবহন"])

    if language == "hi":
        if is_spoilage:
            sp = ctx.get("latest_spoilage")
            sp_note = f"\n\nआपके नवीनतम जोखिम आकलन ({sp['crop']}) के अनुसार जोखिम स्तर **{sp['risk_category']} ({sp['risk_score']}/100)** है।" if sp else ""
            return (
                f"**{crop} के भंडारण और खराब होने से बचाव के सुझाव** *(FAQ Fallback Mode)*:\n"
                f"1. कटाई के तुरंत बाद फसल को सीधी धूप से दूर छायादार व हवादार स्थान पर रखें।\n"
                f"2. टमाटर/सब्जियों के लिए हवादार प्लास्टिक क्रेट का उपयोग करें; ज़मीन पर ढेर न लगाएं।\n"
                f"3. दाग वाली या अधिक पकी उपज को अलग कर लें ताकि बाकी फसल सुरक्षित रहे।\n"
                f"4. सुबह जल्दी या शाम के समय परिवहन करें ताकि गर्मी से नुकसान कम हो।{sp_note}\n\n"
                f"*सुझाव: सटीक जोखिम स्कोर के लिए बाएं मेनू में 'Spoilage Risk' मॉड्यूल देखें।*"
            )
        if is_transport:
            return (
                f"**परिवहन मार्गदर्शन ({ctx['location']})** *(FAQ Fallback Mode)*:\n"
                f"1. 'Smart Logistics' पेज पर जाकर अपनी फसल की मात्रा (क्विंटल) के अनुसार उपलब्ध मिनी ट्रक या रेफ्रिजरेटेड वैन देखें।\n"
                f"2. कम खराब होने वाली फसलों (आलू/प्याज/धान) के लिए सामान्य ढका हुआ वाहन और टमाटर/आम जैसी फसलों के लिए कोल्ड-चेन वाहन बेहतर है।\n"
                f"3. केवल उच्च मंडी भाव न देखें — अनुमानित भाड़ा (₹) घटाकर शुद्ध लाभ की तुलना करें।"
            )
        if is_price and best_market_text:
            others = "\n".join([f"- {m['market']}: ₹{m['modal_price_inr_qtl']:.0f}/qtl" for m in top[:3]])
            return (
                f"**{crop} के लिए उपलब्ध मंडी तुलना** *({ctx['market_data_source']} — Demo FAQ Fallback)*:\n"
                f"सबसे ऊँचा उपलब्ध मॉडल भाव: **{best_market_text}**\n\n"
                f"शीर्ष उपलब्ध मंडियाँ:\n{others}\n\n"
                f"⚠️ नोट: यह डेमो डेटा पर आधारित जानकारी है। अंतिम निर्णय लेने से पहले 'Market Intelligence' और 'Smart Logistics' में परिवहन लागत जोड़कर शुद्ध लाभ देखें।"
            )
        return (
            f"नमस्ते {ctx['farmer_name']}! मैं AgroChain AI सहायक हूँ *(FAQ Fallback Mode — लाइव Gemini API कुंजी सेट नहीं है)*।\n"
            f"आप मुझसे **मंडी भाव**, **फसल भंडारण**, **खराब होने के जोखिम**, या **परिवहन विकल्पों** के बारे में पूछ सकते हैं।\n"
            f"वर्तमान फोकस फसल: **{crop}** | स्थान: **{ctx['location']}**।"
        )

    if language == "bn":
        if is_spoilage:
            sp = ctx.get("latest_spoilage")
            sp_note = f"\n\nআপনার সর্বশেষ মূল্যায়ন ({sp['crop']}) অনুযায়ী নষ্ট হওয়ার ঝুঁকি **{sp['risk_category']} ({sp['risk_score']}/100)**।" if sp else ""
            return (
                f"**{crop} সংরক্ষণ ও নষ্ট হওয়া রোধের পরামর্শ** *(FAQ Fallback Mode)*:\n"
                f"1. ফসল তোলার পর সরাসরি রোদ থেকে দূরে ছায়াযুক্ত ও বাতাস চলাচল করে এমন জায়গায় রাখুন।\n"
                f"2. বাতাস চলাচলকারী প্লাস্টিক ক্রেট ব্যবহার করুন; মাটিতে সরাসরি স্তূপ করবেন না।\n"
                f"3. আঘাতপ্রাপ্ত বা অতিরিক্ত পাকা ফসল আলাদা করে নিন।\n"
                f"4. ভোরবেলা বা সন্ধ্যায় পরিবহন করুন যাতে গরমে ক্ষতি কম হয়।{sp_note}\n\n"
                f"*আরও বিস্তারিত স্কোরের জন্য বাম মেনু থেকে 'Spoilage Risk' খুলুন।*"
            )
        if is_transport:
            return (
                f"**পরিবহন পরামর্শ ({ctx['location']})** *(FAQ Fallback Mode)*:\n"
                f"1. 'Smart Logistics' পেজে গিয়ে ফসলের পরিমাণ অনুযায়ী মিনি ট্রাক বা রেফ্রিজারেটেড ভ্যান খুঁজুন।\n"
                f"2. টমেটো বা আমের মতো পচনশীল ফসলের জন্য কোল্ড-চেইন ভ্যান বেছে নিন।\n"
                f"3. শুধু বাজারদর নয়, আনুমানিক পরিবহন খরচ বাদ দিয়ে প্রকৃত লাভ তুলনা করুন।"
            )
        if is_price and best_market_text:
            others = "\n".join([f"- {m['market']}: ₹{m['modal_price_inr_qtl']:.0f}/qtl" for m in top[:3]])
            return (
                f"**{crop}-এর জন্য উপলব্ধ বাজার তুলনা** *({ctx['market_data_source']} — Demo FAQ Fallback)*:\n"
                f"সর্বোচ্চ উপলব্ধ মডেল দাম: **{best_market_text}**\n\n"
                f"শীর্ষ বাজারসমূহ:\n{others}\n\n"
                f"⚠️ দ্রষ্টব্য: এটি ডেমো ডেটার উপর ভিত্তি করে তৈরি। বিক্রির আগে 'Smart Logistics' থেকে পরিবহন খরচ হিসাব করে নিন।"
            )
        return (
            f"নমস্কার {ctx['farmer_name']}! আমি AgroChain AI সহায়ক *(FAQ Fallback Mode — Gemini API কী কনফিগার করা হয়নি)*।\n"
            f"আপনি আমাকে **বাজারদর**, **ফসল সংরক্ষণ**, **নষ্ট হওয়ার ঝুঁকি**, বা **পরিবহন ব্যবস্থা** সম্পর্কে প্রশ্ন করতে পারেন।\n"
            f"ফোকাস ফসল: **{crop}** | অবস্থান: **{ctx['location']}**।"
        )

    # English fallback
    if is_spoilage:
        sp = ctx.get("latest_spoilage")
        sp_note = f"\n\nYour latest spoilage check ({sp['crop']}) shows **{sp['risk_category']} risk ({sp['risk_score']}/100)**." if sp else ""
        return (
            f"**Post-Harvest Storage Guidance for {crop}** *(FAQ Fallback Mode)*:\n"
            f"1. Move harvested produce out of direct sunlight immediately into shaded, ventilated space.\n"
            f"2. Use breathable crates rather than deep sacks or warm floor heaps to prevent bruising.\n"
            f"3. Sort out damaged, wet, or overripe items early so spoilage does not spread across the lot.\n"
            f"4. Dispatch during cooler early-morning or evening hours when ambient heat is lower.{sp_note}\n\n"
            f"*Open the **Spoilage Risk** module to run a crop-specific temperature/humidity score.*"
        )
    if is_transport:
        return (
            f"**Smart Logistics Guidance from {ctx['location']}** *(FAQ Fallback Mode)*:\n"
            f"1. Open **Smart Logistics** to match available demo transport vehicles by distance, load capacity, and refrigeration.\n"
            f"2. For perishable crops like Tomato, Mango, or Banana, refrigerated or ventilated early-morning dispatch lowers transit loss.\n"
            f"3. Always compare **net realization** (expected modal revenue minus estimated freight cost) before picking a distant mandi."
        )
    if is_price and best_market_text:
        others = "\n".join([f"- **{m['market']}** ({m['state']}): ₹{m['modal_price_inr_qtl']:.0f}/qtl" for m in top[:4]])
        pred = ctx.get("latest_prediction")
        pred_line = (
            f"\n\nLatest ML forecast ({pred['crop']} at {pred['market']}): ₹{pred['predicted']:.0f}/qtl (**{pred['trend']}**, confidence: {pred['confidence']})."
            if pred
            else ""
        )
        return (
            f"**Market Comparison for {crop}** *({ctx['market_data_source']} — FAQ Fallback Mode)*:\n"
            f"Highest available modal price right now: **{best_market_text}**\n\n"
            f"Top available records:\n{others}{pred_line}\n\n"
            f"ℹ️ *Note: These figures come from clearly labeled {ctx['market_data_source']}. Check the **Farm-to-Market Decision Engine** on the Overview dashboard to factor in freight cost and spoilage risk.*"
        )
    return (
        f"Hello {ctx['farmer_name']}! I'm your **AgroChain AI Assistant** *(FAQ Fallback Mode — configure `GEMINI_API_KEY` on the backend to enable live Gemini responses)*.\n\n"
        f"Based on your profile in **{ctx['location']}** (focus crop: **{crop}**), I can help with:\n"
        f"- Comparing available mandi prices across markets\n"
        f"- Post-harvest storage & spoilage risk reduction\n"
        f"- Planning logistics & estimating net realization\n"
        f"- Navigating AgroChain AI modules\n\n"
        f"Try asking: *\"Which nearby mandi has a better tomato price?\"* or *\"How should I store harvested potatoes?\"*"
    )


def generate_assistant_reply(
    db: Session,
    user: User,
    message: str,
    language: str = "en",
    selected_crop: Optional[str] = None,
    history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """Generate a response using Gemini API when configured, else multilingual FAQ fallback."""
    ctx = _build_farmer_context(db, user, selected_crop)
    lang_label = LANGUAGE_NAMES.get(language, "English")

    if settings.GEMINI_API_KEY:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            system_instruction = (
                f"You are AgroChain AI, a practical, trustworthy agricultural supply-chain assistant "
                f"helping Indian farmers move produce from farm to market.\n"
                f"Always reply strictly in {lang_label}.\n"
                f"Never invent real-time market prices. Clearly state when figures below are DEMO DATA.\n"
                f"Explain trade-offs between higher market prices, transport costs, and post-harvest spoilage risk.\n"
                f"Keep answers concise, farmer-friendly, structured with bullet points where helpful.\n\n"
                f"Farmer Context Snapshot:\n{ctx}"
            )

            contents = []
            if history:
                for item in history[-6:]:
                    role_tag = "Farmer" if item["role"] == "user" else "AgroChain AI"
                    contents.append(f"{role_tag}: {item['content']}")
            contents.append(f"Farmer: {message}")

            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents="\n".join(contents),
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.4,
                    max_output_tokens=650,
                ),
            )
            text = (getattr(response, "text", None) or "").strip()
            if text:
                return {
                    "content": text,
                    "source_mode": "GEMINI LIVE",
                    "context_used": ctx,
                }
        except Exception as exc:
            logger.warning("Gemini API call failed (%s); falling back to FAQ assistant.", exc)

    return {
        "content": _fallback_answer(message, language, ctx),
        "source_mode": "FAQ FALLBACK",
        "context_used": ctx,
    }
