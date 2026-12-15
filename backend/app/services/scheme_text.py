"""Plain-language text for scheme matching reasons and notes (Marathi + English)."""

from app.core.i18n import format_inr

CATEGORY = {
    "food_processing": ("Food processing", "अन्न प्रक्रिया"),
    "livestock": ("Livestock", "पशुपालन"),
    "agri_allied": ("Agri-allied", "शेतीपूरक"),
    "manufacturing": ("Manufacturing", "उत्पादन"),
    "textiles": ("Textiles", "वस्त्र"),
    "services": ("Services", "सेवा"),
}
APPLICANT = {"shg": ("SHG", "बचत गट"), "individual_woman": ("individual woman", "वैयक्तिक महिला"),
             "group": ("group of women", "महिलांचा गट")}

TEXT = {
    "category_unknown": ("Business type is not known — choose a template to check.",
                         "व्यवसायाचा प्रकार माहीत नाही — तपासण्यासाठी नमुना निवडा."),
    "category_check": ("{category} businesses are checked case by case.",
                       "{category} व्यवसाय प्रत्येक प्रकरणात तपासले जातात."),
    "category_not_allowed": ("This scheme does not cover {category} businesses.",
                             "ही योजना {category} व्यवसायांसाठी नाही."),
    "cost_below_min": ("Project cost must be at least {min}.", "प्रकल्प खर्च किमान {min} असावा."),
    "cost_above_max": ("Project cost must not be more than {max}.", "प्रकल्प खर्च {max} पेक्षा जास्त नसावा."),
    "applicant_not_allowed": ("Only for: {types}.", "फक्त यांच्यासाठी: {types}."),
    "new_unit_only": ("Only for new businesses, not existing ones.", "फक्त नवीन व्यवसायासाठी, चालू व्यवसायासाठी नाही."),
    "shg_age_unknown": ("SHG formation date is missing.", "बचत गट स्थापनेची तारीख नोंदलेली नाही."),
    "shg_too_young": ("The SHG must be at least {months} months old.", "बचत गट किमान {months} महिने जुना असावा."),
    "repayment_check": ("Loan repayment is irregular — the bank will check.", "कर्जफेड अनियमित आहे — बँक तपासेल."),
    "repayment_bad": ("Old loans must be repaid on time first.", "आधी जुनी कर्जे वेळेवर फेडलेली असावीत."),
    "loan_above_max": ("Bank loan must not be more than {max}.", "बँक कर्ज {max} पेक्षा जास्त नसावे."),
    "shg_loan_above_max": ("SHG loan must not be more than {max}.", "गट कर्ज {max} पेक्षा जास्त नसावे."),
    "own_share_low": ("Own share must be at least {pct}% ({amount}).", "स्वतःचा वाटा किमान {pct}% ({amount}) असावा."),
    "tier": ("Loan category: {tier} (up to {max}).", "कर्ज प्रकार: {tier} ({max} पर्यंत)."),
    "subsidy": ("Subsidy / grant: {amount}.", "अनुदान: {amount}."),
}
TIER = {"shishu": ("Shishu", "शिशु"), "kishore": ("Kishore", "किशोर"), "tarun": ("Tarun", "तरुण"),
        "tarun_plus": ("Tarun Plus", "तरुण प्लस")}
MONEY = {"min", "max", "amount"}


def _params(params: dict, lang: int) -> dict:
    out = {}
    for k, v in params.items():
        if k in MONEY:
            out[k] = format_inr(v)
        elif k == "category":
            out[k] = CATEGORY.get(v, (v, v))[lang]
        elif k == "types":
            out[k] = ", ".join(APPLICANT.get(x, (x, x))[lang] for x in v)
        elif k == "tier":
            out[k] = TIER.get(v, (v, v))[lang]
        elif k == "pct":
            out[k] = f"{v:g}"
        else:
            out[k] = v
    return out


def with_text(items: list[dict]) -> list[dict]:
    return [{**x, "message_en": TEXT[x["code"]][0].format(**_params(x["params"], 0)),
             "message_mr": TEXT[x["code"]][1].format(**_params(x["params"], 1))} for x in items]
