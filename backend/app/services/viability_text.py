"""Plain-language Marathi / English text for viability reasons and suggestions."""

from app.core.i18n import format_inr

REASONS = {
    "loss_after_month": ("The business makes a loss in month {month} (after month {after}).",
                         "महिना {month} मध्ये तोटा होतो ({after} महिन्यांनंतरही)."),
    "loss_early": ("The business makes a loss in month {month}.",
                   "महिना {month} मध्ये तोटा होतो."),
    "dscr_low": ("Profit is too low to repay the loan comfortably (DSCR {dscr}, needs {min}).",
                 "कर्ज फेडण्याइतका नफा पुरेसा नाही (DSCR {dscr}, किमान {min} हवा)."),
    "dscr_moderate": ("Loan repayment is tight (DSCR {dscr}; {min} or more is safe).",
                      "कर्ज फेड थोडी अवघड आहे (DSCR {dscr}; {min} किंवा जास्त सुरक्षित)."),
    "no_profit": ("The business does not make a profit on average.",
                  "व्यवसायात सरासरी नफा होत नाही."),
    "payback_long": ("Money comes back only after {months} months (more than {max}).",
                     "गुंतवलेले पैसे {months} महिन्यांनी परत येतात ({max} पेक्षा जास्त)."),
    "payback_moderate": ("Money comes back in {months} months (good is {max} or less).",
                         "गुंतवलेले पैसे {months} महिन्यांनी परत येतात (चांगले: {max} किंवा कमी)."),
    "price_below_cost": ("Selling price {price} is below the cost of {cost} per unit.",
                         "विक्री किंमत {price} ही खर्चापेक्षा ({cost} प्रति नग) कमी आहे."),
    "price_far_above_market": ("Price is {pct}% above the market price {market}.",
                               "किंमत बाजारभावापेक्षा ({market}) {pct}% जास्त आहे."),
    "price_above_market": ("Price is {pct}% above the market price {market}.",
                           "किंमत बाजारभावापेक्षा ({market}) {pct}% जास्त आहे."),
}

SUGGESTIONS = {
    "raise_price": ("Raise the price to at least {min_price} per unit.",
                    "किंमत किमान {min_price} प्रति नग करा."),
    "raise_price_or_cut_cost": ("Raise the price or cut raw material and running costs.",
                                "किंमत वाढवा किंवा कच्चा माल व चालू खर्च कमी करा."),
    "raise_sales_or_cut_cost": ("Plan to sell more each month, or cut monthly costs.",
                                "दर महिन्याची विक्री वाढवा किंवा मासिक खर्च कमी करा."),
    "smaller_loan_longer_tenure": ("Take a smaller loan or a longer tenure.",
                                   "कमी कर्ज घ्या किंवा परतफेडीचा कालावधी वाढवा."),
    "reduce_investment": ("Start with fewer or second-hand machines to cut the investment.",
                          "कमी किंवा जुनी यंत्रे घेऊन सुरुवातीची गुंतवणूक कमी करा."),
    "lower_price": ("Bring the price closer to the market price {market}.",
                    "किंमत बाजारभावाच्या ({market}) जवळ आणा."),
}

_MONEY = {"price", "cost", "market", "min_price"}


def _fmt(params: dict) -> dict:
    return {k: format_inr(v) if k in _MONEY else v for k, v in params.items()}


def with_text(viability: dict) -> dict:
    """Adds message_en / message_mr to every reason and suggestion."""
    def render(items, table):
        out = []
        for x in items:
            en, mr = table[x["code"]]
            p = _fmt(x["params"])
            out.append({**x, "message_en": en.format(**p), "message_mr": mr.format(**p)})
        return out

    return {"level": viability["level"],
            "reasons": render(viability["reasons"], REASONS),
            "suggestions": render(viability["suggestions"], SUGGESTIONS)}
