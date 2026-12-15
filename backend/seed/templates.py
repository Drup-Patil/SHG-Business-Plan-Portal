"""The 10 demo business templates (FR-5.4).

Rates are ESTIMATES for the demo and must be checked against current Baramati market rates
before the exhibition (BRD seed data). All money below is written in rupees and stored as paise.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BusinessTemplate
from app.schemas.template import TemplateIn

P = 100  # paise per rupee

FIXED_NAMES = {
    "electricity": ("वीज बिल", "Electricity"),
    "rent": ("जागेचे भाडे", "Rent"),
    "wages": ("मजुरी", "Wages"),
    "transport": ("वाहतूक", "Transport"),
    "maintenance": ("देखभाल व दुरुस्ती", "Maintenance"),
}


def cap(mr, en, kind, qty, rs):
    return {"name_mr": mr, "name_en": en, "kind": kind, "qty": qty, "rate": round(rs * P)}


def raw(mr, en, unit_mr, unit_en, qty, rs):
    return {"name_mr": mr, "name_en": en, "unit_mr": unit_mr, "unit_en": unit_en,
            "qty_per_unit": qty, "rate": round(rs * P)}


def fixed(key, rs, mr=None, en=None):
    dmr, den = FIXED_NAMES.get(key, (mr, en))
    return {"key": key, "name_mr": mr or dmr, "name_en": en or den, "monthly": round(rs * P)}


def lic(mr, en, authority, rs):
    return {"name_mr": mr, "name_en": en, "authority": authority, "cost": round(rs * P)}


def risk(rmr, ren, smr, sen):
    return {"risk_mr": rmr, "risk_en": ren, "solution_mr": smr, "solution_en": sen}


FSSAI = lic("FSSAI नोंदणी (अन्न परवाना)", "FSSAI registration", "FSSAI", 100)
UDYAM = lic("उद्यम नोंदणी", "Udyam registration", "MSME", 0)
GP_LIC = lic("ग्रामपंचायत व्यवसाय परवाना", "Gram Panchayat trade licence", "Gram Panchayat", 500)
FLAT = [1.0] * 12
KG = {"unit_mr": "किलो", "unit_en": "kg"}

TEMPLATES = [
    dict(
        code="papad", category="food_processing", difficulty="easy",
        name_mr="पापड उद्योग", name_en="Papad making",
        description_mr="उडीद पापड तयार करून पॅकिंग करून स्थानिक दुकाने व आठवडी बाजारात विक्री.",
        description_en="Make urad papad, pack and sell to local shops and weekly markets.",
        defaults=dict(
            **KG,
            capital_items=[
                cap("पापड लाटणी यंत्र", "Papad pressing machine", "machinery", 1, 25000),
                cap("वजन काटा", "Weighing scale", "machinery", 1, 3000),
                cap("पॅकिंग सीलिंग मशीन", "Pouch sealing machine", "machinery", 1, 3000),
                cap("सुकवण्याच्या जाळ्या व चटया", "Drying racks and mats", "setup", 1, 8000),
                cap("भांडी व साहित्य", "Utensils", "other", 1, 5000),
                cap("जागा दुरुस्ती", "Work-shed repair", "setup", 1, 10000),
            ],
            raw_materials=[
                raw("उडीद पीठ", "Urad flour", "किलो", "kg", 0.8, 120),
                raw("मसाले व मीठ", "Spices and salt", "किलो", "kg", 0.05, 400),
                raw("तेल", "Oil", "लिटर", "litre", 0.02, 150),
            ],
            packaging_per_unit=8 * P,
            fixed_costs=[fixed("electricity", 800), fixed("transport", 1500),
                         fixed("maintenance", 300)],
            units_per_day=20, working_days=25, market_price=260 * P, target_margin=0.2,
            seasonal_factors=[1, 1, 1.2, 1.2, 1.2, 0.7, 0.7, 0.7, 0.7, 1, 1.1, 1],
            working_capital_months=1,
        ),
        licences=[FSSAI, UDYAM, GP_LIC],
        risks=[
            risk("पावसाळ्यात पापड नीट सुकत नाहीत", "Papad do not dry well in monsoon",
                 "पावसाळ्यापूर्वी जास्त उत्पादन करा, बंद खोलीत सुकवा",
                 "Produce more before monsoon; dry indoors"),
            risk("मोठ्या ब्रँडशी स्पर्धा", "Competition from big brands",
                 "घरगुती चव व ताजेपणा यावर भर द्या", "Sell on home taste and freshness"),
        ],
        market_tips_mr="आठवडी बाजार, किराणा दुकाने, हॉटेल व लग्नसमारंभ हे मुख्य ग्राहक.",
        market_tips_en="Weekly markets, grocery shops, hotels and wedding caterers.",
    ),
    dict(
        code="masala", category="food_processing", difficulty="medium",
        name_mr="मसाले उद्योग", name_en="Spice (masala) making",
        description_mr="लाल तिखट, गोडा मसाला, काळा मसाला दळून पॅकिंग करून विक्री.",
        description_en="Grind and pack chilli powder and Maharashtrian masalas.",
        defaults=dict(
            **KG,
            capital_items=[
                cap("पल्व्हरायझर (दळण यंत्र)", "Pulverizer", "machinery", 1, 45000),
                cap("भाजणी यंत्र", "Roaster", "machinery", 1, 15000),
                cap("वजन काटा", "Weighing scale", "machinery", 1, 3000),
                cap("पॅकिंग सीलिंग मशीन", "Pouch sealing machine", "machinery", 1, 3000),
                cap("वीज जोडणी व जागा तयारी", "Power connection and shed setup", "setup", 1, 15000),
            ],
            raw_materials=[
                raw("मिरची, धणे व खडे मसाले", "Chilli, coriander and whole spices",
                    "किलो", "kg", 1.05, 220),
            ],
            packaging_per_unit=10 * P,
            fixed_costs=[fixed("electricity", 2000), fixed("rent", 1000),
                         fixed("transport", 1500), fixed("maintenance", 500)],
            units_per_day=25, working_days=25, market_price=350 * P, target_margin=0.2,
            seasonal_factors=[1, 1, 1.3, 1.3, 1.3, 1, 0.8, 0.8, 0.9, 1.1, 1.1, 1],
            working_capital_months=2,
        ),
        licences=[FSSAI, UDYAM, GP_LIC],
        risks=[
            risk("कच्च्या मालाचे भाव बदलतात", "Raw material prices change",
                 "हंगामात मिरची खरेदी करून साठवा", "Buy chilli in season and store"),
            risk("भेसळीचा संशय", "Doubts about adulteration",
                 "FSSAI नोंदणी व स्वच्छ पॅकिंग ठेवा", "Keep FSSAI registration and clean packing"),
        ],
        market_tips_mr="मार्च-मे मध्ये वर्षभराचा मसाला घेतला जातो; गावोगावी ऑर्डर घ्या.",
        market_tips_en="Families buy the year's masala in March–May; take village orders.",
    ),
    dict(
        code="pickles", category="food_processing", difficulty="easy",
        name_mr="लोणचे उद्योग", name_en="Pickle making",
        description_mr="आंबा, लिंबू, मिरची लोणचे तयार करून बरणी/पाऊचमध्ये विक्री.",
        description_en="Mango, lemon and chilli pickles sold in jars and pouches.",
        defaults=dict(
            **KG,
            capital_items=[
                cap("कापणी साहित्य व मोठी भांडी", "Cutting tools and vessels", "other", 1, 12000),
                cap("साठवण बरण्या व ड्रम", "Storage jars and drums", "other", 1, 8000),
                cap("पॅकिंग सीलिंग मशीन", "Sealing machine", "machinery", 1, 3000),
                cap("वजन काटा", "Weighing scale", "machinery", 1, 3000),
                cap("जागा तयारी", "Work area setup", "setup", 1, 8000),
            ],
            raw_materials=[
                raw("कैरी / लिंबू", "Raw mango / lemon", "किलो", "kg", 0.7, 60),
                raw("तेल", "Oil", "लिटर", "litre", 0.15, 150),
                raw("मसाले", "Spices", "किलो", "kg", 0.08, 300),
                raw("मीठ", "Salt", "किलो", "kg", 0.05, 20),
            ],
            packaging_per_unit=15 * P,
            fixed_costs=[fixed("electricity", 300), fixed("transport", 1200),
                         fixed("maintenance", 200)],
            units_per_day=15, working_days=25, market_price=200 * P, target_margin=0.2,
            seasonal_factors=[0.9, 0.9, 0.9, 1.3, 1.3, 1.3, 0.9, 0.9, 0.9, 0.9, 0.9, 0.9],
            working_capital_months=2,
        ),
        licences=[FSSAI, UDYAM],
        risks=[
            risk("लोणचे खराब होणे (बुरशी)", "Spoilage (fungus)",
                 "कोरडी भांडी, पुरेसे तेल व मीठ वापरा", "Use dry jars, enough oil and salt"),
            risk("कैरीचा हंगाम कमी काळ", "Short mango season",
                 "लिंबू व मिरची लोणचे वर्षभर करा", "Make lemon and chilli pickle all year"),
        ],
        market_tips_mr="हॉटेल, खानावळी, किराणा दुकाने व शहरातील नातेवाईकांमार्फत विक्री.",
        market_tips_en="Hotels, messes, grocery shops and relatives in cities.",
    ),
    dict(
        code="dairy_2cows", category="livestock", difficulty="medium",
        name_mr="दुग्ध व्यवसाय (२ गायी)", name_en="Dairy (2 cows)",
        description_mr="दोन संकरित गायींचे दूध दूध संकलन केंद्राला विक्री.",
        description_en="Two crossbred cows; milk sold to the village collection centre.",
        defaults=dict(
            unit_mr="लिटर", unit_en="litre",
            capital_items=[
                cap("संकरित गाय", "Crossbred cow", "other", 2, 60000),
                cap("गोठा बांधकाम", "Cattle shed", "setup", 1, 40000),
                cap("कडबा कुट्टी यंत्र", "Chaff cutter", "machinery", 1, 15000),
                cap("दुधाची कॅन व साहित्य", "Milk cans and equipment", "machinery", 1, 8000),
            ],
            raw_materials=[
                raw("पशुखाद्य", "Cattle feed", "किलो", "kg", 0.4, 30),
                raw("चारा", "Green / dry fodder", "किलो", "kg", 2, 4),
            ],
            packaging_per_unit=1 * P,
            fixed_costs=[fixed("other", 500, "पशुवैद्यकीय खर्च", "Veterinary care"),
                         fixed("other", 600, "जनावर विमा", "Cattle insurance"),
                         fixed("electricity", 300), fixed("transport", 500)],
            units_per_day=20, working_days=30, market_price=38 * P, target_margin=0.15,
            seasonal_factors=[1.1, 1.1, 1, 0.9, 0.8, 0.8, 0.9, 1, 1, 1.1, 1.1, 1.1],
            working_capital_months=1,
        ),
        licences=[UDYAM],
        risks=[
            risk("जनावर आजारी पडणे / मरण", "Animal illness or death",
                 "विमा काढा, वेळेवर लसीकरण करा", "Insure animals; vaccinate on time"),
            risk("उन्हाळ्यात दूध कमी", "Less milk in summer",
                 "मुरघास व पाणी व्यवस्था करा", "Store silage; arrange water"),
        ],
        market_tips_mr="दूध संकलन केंद्र रोज पैसे देते; फॅट वाढवल्यास भाव वाढतो.",
        market_tips_en="Collection centres pay regularly; higher fat gets a better rate.",
    ),
    dict(
        code="goat_10_1", category="livestock", difficulty="medium",
        name_mr="शेळीपालन (१०+१)", name_en="Goat rearing (10+1)",
        description_mr="१० शेळ्या व १ बोकड; पिल्ले वाढवून विक्री.",
        description_en="10 does and 1 buck; raise and sell kids.",
        defaults=dict(
            unit_mr="शेळी (विक्री)", unit_en="goat sold",
            capital_items=[
                cap("शेळी", "Doe", "other", 10, 8000),
                cap("बोकड", "Buck", "other", 1, 12000),
                cap("शेळी निवारा", "Goat shed", "setup", 1, 30000),
                cap("खाद्य व पाण्याची भांडी", "Feeders and waterers", "other", 1, 5000),
            ],
            raw_materials=[
                raw("खाद्य व औषध (प्रति विक्री शेळी)", "Feed and medicine per goat sold",
                    "नग", "unit", 1, 1500),
            ],
            packaging_per_unit=0,
            fixed_costs=[fixed("other", 2500, "कळपाचा चारा", "Fodder for the herd"),
                         fixed("other", 400, "पशुवैद्यकीय खर्च", "Veterinary care")],
            units_per_day=0.08, working_days=30, market_price=7000 * P, target_margin=0.2,
            seasonal_factors=[1, 1, 1, 1, 1, 1.4, 1.2, 1, 1, 1, 1, 1],
            working_capital_months=2,
        ),
        licences=[UDYAM],
        risks=[
            risk("शेळ्यांचे आजार", "Goat diseases",
                 "PPR व आंत्रविषार लसीकरण वेळेवर", "Timely PPR and enterotoxaemia vaccination"),
            risk("दलालांकडून कमी भाव", "Low prices from middlemen",
                 "बकरी ईद व सणांच्या वेळी थेट विक्री", "Sell directly around festivals"),
        ],
        market_tips_mr="बकरी ईद व सणांच्या आधी भाव जास्त मिळतो; वजनावर विक्री करा.",
        market_tips_en="Prices peak before Bakri Eid and festivals; sell by weight.",
    ),
    dict(
        code="tailoring", category="textiles", difficulty="easy",
        name_mr="शिवणकाम केंद्र", name_en="Tailoring unit",
        description_mr="ब्लाउज, ड्रेस, शाळेचे गणवेश शिवणे.",
        description_en="Stitching blouses, dresses and school uniforms.",
        defaults=dict(
            unit_mr="कपडा (शिलाई)", unit_en="garment stitched",
            capital_items=[
                cap("मोटर असलेले शिलाई मशीन", "Motorised sewing machine", "machinery", 3, 12000),
                cap("ओव्हरलॉक मशीन", "Overlock machine", "machinery", 1, 15000),
                cap("कटिंग टेबल", "Cutting table", "other", 1, 5000),
                cap("इस्त्री", "Iron", "machinery", 1, 2000),
                cap("दुकान तयारी", "Shop setup", "setup", 1, 8000),
            ],
            raw_materials=[
                raw("दोरा, बटणे, अस्तर", "Thread, buttons, lining", "नग", "unit", 1, 10),
            ],
            packaging_per_unit=3 * P,
            fixed_costs=[fixed("electricity", 800), fixed("rent", 1500),
                         fixed("maintenance", 300)],
            units_per_day=15, working_days=25, market_price=150 * P, target_margin=0.2,
            seasonal_factors=[1, 1, 0.9, 1, 1.3, 1.5, 1, 1, 1, 1.4, 1.2, 1],
            working_capital_months=1,
        ),
        licences=[UDYAM, GP_LIC],
        risks=[
            risk("सणांनंतर कमी काम", "Less work after festivals",
                 "शाळा गणवेश व दुकानांच्या ऑर्डर घ्या", "Take school-uniform and shop orders"),
            risk("मशीन बिघाड", "Machine breakdown",
                 "नियमित तेल-पाणी, स्थानिक मेकॅनिक संपर्क", "Regular servicing; local mechanic"),
        ],
        market_tips_mr="शाळा सुरू होताना (जून) व दिवाळीत जास्त काम.",
        market_tips_en="Most work at school opening (June) and Diwali.",
    ),
    dict(
        code="incense", category="manufacturing", difficulty="easy",
        name_mr="अगरबत्ती उद्योग", name_en="Incense sticks (agarbatti)",
        description_mr="पेडल/हाताच्या यंत्राने अगरबत्ती तयार करून सुगंध लावून पॅकिंग.",
        description_en="Make agarbatti on pedal machines, perfume and pack.",
        defaults=dict(
            **KG,
            capital_items=[
                cap("पेडल अगरबत्ती यंत्र", "Pedal agarbatti machine", "machinery", 2, 15000),
                cap("मिक्सर यंत्र", "Dough mixer", "machinery", 1, 10000),
                cap("सुकवणी रॅक", "Drying racks", "setup", 1, 5000),
                cap("जागा तयारी", "Shed setup", "setup", 1, 8000),
            ],
            raw_materials=[
                raw("बांबू काड्या", "Bamboo sticks", "किलो", "kg", 0.3, 120),
                raw("प्रिमिक्स पावडर", "Premix powder", "किलो", "kg", 0.7, 60),
                raw("सुगंधी तेल", "Perfume", "लिटर", "litre", 0.02, 1200),
            ],
            packaging_per_unit=15 * P,
            fixed_costs=[fixed("electricity", 600), fixed("rent", 1000),
                         fixed("transport", 1000)],
            units_per_day=30, working_days=25, market_price=180 * P, target_margin=0.2,
            seasonal_factors=[1, 1, 1, 1, 1, 1, 1, 1.2, 1.3, 1.4, 1.2, 1],
            working_capital_months=1,
        ),
        licences=[UDYAM, GP_LIC],
        risks=[
            risk("ओलसरपणामुळे अगरबत्ती खराब", "Damp spoils sticks",
                 "हवाबंद पॅकिंग करा", "Use airtight packing"),
            risk("स्वस्त मालाची स्पर्धा", "Competition from cheap products",
                 "मंदिरे व दुकानांशी थेट करार", "Direct tie-ups with temples and shops"),
        ],
        market_tips_mr="श्रावण, गणपती, नवरात्र, दिवाळीत मागणी जास्त.",
        market_tips_en="Demand peaks in Shravan, Ganpati, Navratri and Diwali.",
    ),
    dict(
        code="vermicompost", category="agri_allied", difficulty="easy",
        name_mr="गांडूळ खत", name_en="Vermicompost",
        description_mr="शेण व शेतातील कचऱ्यापासून गांडूळ खत तयार करून शेतकऱ्यांना विक्री.",
        description_en="Turn dung and farm waste into vermicompost for farmers.",
        defaults=dict(
            **KG,
            capital_items=[
                cap("HDPE गांडूळ बेड", "HDPE vermi-beds", "setup", 4, 6000),
                cap("सावली शेड", "Shade shed", "setup", 1, 25000),
                cap("चाळणी व साहित्य", "Sieves and tools", "other", 1, 5000),
                cap("सुरुवातीचे गांडूळ", "Starter earthworms (kg)", "other", 20, 300),
            ],
            raw_materials=[
                raw("शेण", "Cow dung", "किलो", "kg", 1.5, 1),
                raw("गांडूळ भर", "Worm top-up", "किलो", "kg", 0.002, 300),
            ],
            packaging_per_unit=80,  # 80 paise bag share per kg
            fixed_costs=[fixed("electricity", 300, "पाणी व वीज", "Water and electricity"),
                         fixed("transport", 1500)],
            units_per_day=100, working_days=30, market_price=8 * P, target_margin=0.2,
            seasonal_factors=[1, 1, 0.9, 0.8, 1.2, 1.4, 1.2, 1, 1, 1.2, 1.1, 1],
            working_capital_months=1,
        ),
        licences=[UDYAM],
        risks=[
            risk("उन्हामुळे गांडूळ मरतात", "Heat kills worms",
                 "सावली व रोज ओलावा ठेवा", "Keep shade and moisture daily"),
            risk("मुंग्या/उंदीर", "Ants and rats",
                 "बेडभोवती पाणी चर व स्वच्छता", "Water channel around beds; keep clean"),
        ],
        market_tips_mr="खरीप व रब्बी पेरणीपूर्वी शेतकरी व रोपवाटिकांकडून मागणी.",
        market_tips_en="Farmers and nurseries buy before kharif and rabi sowing.",
    ),
    dict(
        code="mushroom", category="agri_allied", difficulty="medium",
        name_mr="अळिंबी (मशरूम) उत्पादन", name_en="Oyster mushroom",
        description_mr="गव्हाच्या काडावर धिंगरी अळिंबी उत्पादन व ताजी विक्री.",
        description_en="Grow oyster mushroom on wheat straw; sell fresh.",
        defaults=dict(
            **KG,
            capital_items=[
                cap("उत्पादन खोली तयारी", "Growing room setup", "setup", 1, 30000),
                cap("रॅक", "Racks", "other", 1, 10000),
                cap("ह्युमिडिफायर / फवारणी पंप", "Humidifier / sprayer", "machinery", 1, 8000),
                cap("निर्जंतुकीकरण ड्रम", "Sterilisation drum", "machinery", 1, 6000),
            ],
            raw_materials=[
                raw("गव्हाचे काड", "Wheat straw", "किलो", "kg", 1.2, 6),
                raw("स्पॉन (बीज)", "Spawn", "किलो", "kg", 0.1, 150),
                raw("पॉलिथिन पिशव्या", "Poly bags", "किलो", "kg", 0.02, 200),
            ],
            packaging_per_unit=5 * P,
            fixed_costs=[fixed("electricity", 1000), fixed("transport", 1500),
                         fixed("maintenance", 300)],
            units_per_day=8, working_days=30, market_price=160 * P, target_margin=0.25,
            seasonal_factors=[1.1, 1.1, 0.9, 0.7, 0.7, 1, 1.1, 1.1, 1.1, 1.1, 1.1, 1.1],
            working_capital_months=1,
        ),
        licences=[FSSAI, UDYAM],
        risks=[
            risk("उन्हाळ्यात उत्पादन घटते", "Low yield in summer",
                 "खोलीत ओलावा व थंडावा ठेवा", "Keep room humid and cool"),
            risk("ताजी अळिंबी लवकर खराब", "Fresh mushroom spoils fast",
                 "रोज विक्री; उरलेली सुकवा", "Sell daily; dry the surplus"),
        ],
        market_tips_mr="बारामती शहरातील हॉटेल, भाजी विक्रेते व सुपरमार्केट.",
        market_tips_en="Hotels, vegetable vendors and supermarkets in Baramati town.",
    ),
    dict(
        code="tiffin", category="services", difficulty="easy",
        name_mr="डबा (टिफिन) सेवा", name_en="Tiffin service",
        description_mr="कामगार, विद्यार्थी व कार्यालयांना घरगुती जेवणाचे डबे.",
        description_en="Home-cooked meal boxes for workers, students and offices.",
        defaults=dict(
            unit_mr="डबा", unit_en="tiffin",
            capital_items=[
                cap("व्यावसायिक शेगडी व सिलेंडर", "Commercial stove and cylinders",
                    "machinery", 1, 12000),
                cap("फ्रिज", "Refrigerator", "machinery", 1, 18000),
                cap("मोठी भांडी", "Large utensils", "other", 1, 15000),
                cap("डबे", "Tiffin boxes", "other", 50, 300),
                cap("स्वयंपाकघर तयारी", "Kitchen setup", "setup", 1, 5000),
            ],
            raw_materials=[
                raw("धान्य, डाळ, भाजी, तेल", "Grain, dal, vegetables, oil", "डबा", "tiffin",
                    1, 40),
                raw("गॅस", "Cooking gas", "किलो", "kg", 0.05, 100),
            ],
            packaging_per_unit=2 * P,
            fixed_costs=[fixed("transport", 2000, "डबा पोहोच (वाहतूक)", "Delivery"),
                         fixed("electricity", 500)],
            units_per_day=40, working_days=26, market_price=80 * P, target_margin=0.2,
            seasonal_factors=FLAT,
            working_capital_months=1,
        ),
        licences=[FSSAI, UDYAM, GP_LIC],
        risks=[
            risk("ग्राहक अचानक बंद करतात", "Customers stop suddenly",
                 "महिन्याचे आगाऊ पैसे घ्या", "Take monthly advance payment"),
            risk("अन्न स्वच्छतेची तक्रार", "Food hygiene complaints",
                 "स्वच्छता, ताजे अन्न, FSSAI नोंदणी", "Hygiene, fresh food, FSSAI registration"),
        ],
        market_tips_mr="MIDC कामगार, महाविद्यालय विद्यार्थी व कार्यालयांशी मासिक करार.",
        market_tips_en="Monthly contracts with MIDC workers, college students and offices.",
    ),
]


def seed_templates(db: Session) -> dict[str, BusinessTemplate]:
    out: dict[str, BusinessTemplate] = {}
    for data in TEMPLATES:
        t = db.scalar(select(BusinessTemplate).where(BusinessTemplate.code == data["code"]))
        if not t:
            t = BusinessTemplate(**TemplateIn(**data).model_dump(mode="json"))  # validates
            db.add(t)
            db.flush()
        out[t.code] = t
    return out
