import i18n from "i18next";
import { initReactI18next } from "react-i18next";
import mr from "./mr.json";
import en from "./en.json";

export const LANG_KEY = "shg.lang";
const saved = localStorage.getItem(LANG_KEY);

i18n.use(initReactI18next).init({
  resources: { mr: { translation: mr }, en: { translation: en } },
  lng: saved === "en" ? "en" : "mr", // Marathi is the default
  fallbackLng: "mr",
  interpolation: { escapeValue: false },
});

i18n.on("languageChanged", (lng) => {
  localStorage.setItem(LANG_KEY, lng);
  document.documentElement.lang = lng;
});

export default i18n;
