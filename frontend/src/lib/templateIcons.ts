import {
  Beef, Citrus, Cookie, Factory, Flame, HandPlatter, LayoutGrid, Leaf, Milk, PawPrint, Scissors,
  Soup, Sparkles, Sprout, type LucideIcon,
} from "lucide-react";
import type { Difficulty, TemplateCategory } from "@/api/types";

export const CATEGORY_ICON: Record<TemplateCategory | "all", LucideIcon> = {
  all: LayoutGrid,
  food_processing: Cookie,
  livestock: Beef,
  agri_allied: Sprout,
  manufacturing: Factory,
  textiles: Scissors,
  services: HandPlatter,
};

/** Per-business icons for the 10 seeded templates; others fall back to the category icon. */
export const TEMPLATE_ICON: Record<string, LucideIcon> = {
  papad: Cookie, masala: Flame, pickles: Citrus, dairy_2cows: Milk, goat_10_1: PawPrint,
  tailoring: Scissors, incense: Sparkles, vermicompost: Sprout, mushroom: Leaf, tiffin: Soup,
};

export const CATEGORIES: TemplateCategory[] = [
  "food_processing", "livestock", "agri_allied", "manufacturing", "textiles", "services",
];

export const DIFFICULTY_STYLE: Record<Difficulty, string> = {
  easy: "bg-brand-50 text-brand-800 ring-brand-200",
  medium: "bg-marigold-50 text-marigold-800 ring-marigold-200",
  hard: "bg-red-50 text-red-800 ring-red-200",
};
