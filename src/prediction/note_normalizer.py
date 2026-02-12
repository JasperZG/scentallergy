"""Note normalization for consistent matching.

Maps various note names, synonyms, and variations to canonical forms
for reliable rule-based matching.
"""

import re
from typing import Dict, List, Optional, Set, Tuple


class NoteNormalizer:
    """
    Normalizes scent note names to canonical forms.

    Handles:
    - Case variations
    - Spelling variations (US/UK)
    - Common synonyms
    - Abbreviated forms
    - Compound notes
    """

    # Canonical note mappings (variations -> canonical)
    NOTE_MAPPINGS: Dict[str, str] = {
        # Citrus notes
        "bergamot": "bergamot",
        "bergamotte": "bergamot",
        "bergamot orange": "bergamot",
        "italian bergamot": "bergamot",
        "calabrian bergamot": "bergamot",
        "lemon": "lemon",
        "citron": "lemon",
        "sicilian lemon": "lemon",
        "amalfi lemon": "lemon",
        "lemon zest": "lemon",
        "lemon peel": "lemon",
        "orange": "orange",
        "sweet orange": "orange",
        "blood orange": "blood orange",
        "bitter orange": "bitter orange",
        "orange blossom": "orange blossom",
        "neroli": "neroli",
        "orange flower": "neroli",
        "fleur d'oranger": "neroli",
        "grapefruit": "grapefruit",
        "pink grapefruit": "grapefruit",
        "pamplemousse": "grapefruit",
        "mandarin": "mandarin",
        "mandarin orange": "mandarin",
        "tangerine": "mandarin",
        "clementine": "mandarin",
        "lime": "lime",
        "green lime": "lime",
        "yuzu": "yuzu",
        "pomelo": "pomelo",
        "cedrat": "citron",
        "petitgrain": "petitgrain",

        # Floral notes
        "rose": "rose",
        "rosa": "rose",
        "bulgarian rose": "rose",
        "turkish rose": "rose",
        "damascus rose": "rose",
        "damask rose": "rose",
        "rose absolute": "rose",
        "rose de mai": "rose",
        "centifolia rose": "rose",
        "jasmine": "jasmine",
        "jasminum": "jasmine",
        "sambac jasmine": "jasmine",
        "jasmine sambac": "jasmine",
        "indian jasmine": "jasmine",
        "jasmin": "jasmine",
        "tuberose": "tuberose",
        "tubereuse": "tuberose",
        "ylang ylang": "ylang ylang",
        "ylang-ylang": "ylang ylang",
        "cananga": "ylang ylang",
        "gardenia": "gardenia",
        "lily": "lily",
        "lily of the valley": "lily of the valley",
        "muguet": "lily of the valley",
        "lilac": "lilac",
        "violet": "violet",
        "violette": "violet",
        "parma violet": "violet",
        "iris": "iris",
        "orris": "iris",
        "orris root": "iris",
        "iris pallida": "iris",
        "iris germanica": "iris",
        "peony": "peony",
        "pivoine": "peony",
        "magnolia": "magnolia",
        "frangipani": "frangipani",
        "plumeria": "frangipani",
        "carnation": "carnation",
        "clove pink": "carnation",
        "oeillet": "carnation",
        "freesia": "freesia",
        "heliotrope": "heliotrope",
        "cherry blossom": "cherry blossom",
        "sakura": "cherry blossom",
        "geranium": "geranium",
        "rose geranium": "geranium",
        "pelargonium": "geranium",
        "mimosa": "mimosa",
        "acacia": "mimosa",
        "osmanthus": "osmanthus",
        "honeysuckle": "honeysuckle",
        "chevrefeuille": "honeysuckle",

        # Woody notes
        "sandalwood": "sandalwood",
        "santal": "sandalwood",
        "mysore sandalwood": "sandalwood",
        "australian sandalwood": "sandalwood",
        "cedar": "cedar",
        "cedarwood": "cedar",
        "virginia cedar": "cedar",
        "atlas cedar": "cedar",
        "cedre": "cedar",
        "vetiver": "vetiver",
        "vetyver": "vetiver",
        "haitian vetiver": "vetiver",
        "java vetiver": "vetiver",
        "patchouli": "patchouli",
        "patchouly": "patchouli",
        "indonesian patchouli": "patchouli",
        "oud": "oud",
        "agarwood": "oud",
        "agar": "oud",
        "oudh": "oud",
        "aoud": "oud",
        "guaiac": "guaiacwood",
        "guaiac wood": "guaiacwood",
        "guaiacwood": "guaiacwood",
        "palo santo": "guaiacwood",
        "birch": "birch",
        "birch tar": "birch",
        "oak": "oak",
        "oak wood": "oak",
        "oakwood": "oak",
        "cypress": "cypress",
        "cypress oil": "cypress",
        "pine": "pine",
        "pine needle": "pine",
        "scotch pine": "pine",
        "fir": "fir",
        "fir balsam": "fir",
        "balsam fir": "fir",
        "ebony": "ebony",
        "teak": "teak",
        "teakwood": "teak",
        "driftwood": "driftwood",

        # Spicy notes
        "cinnamon": "cinnamon",
        "cassia": "cinnamon",
        "ceylon cinnamon": "cinnamon",
        "cannelle": "cinnamon",
        "clove": "clove",
        "cloves": "clove",
        "clove bud": "clove",
        "girofle": "clove",
        "pepper": "pepper",
        "black pepper": "pepper",
        "pink pepper": "pink pepper",
        "white pepper": "pepper",
        "szechuan pepper": "sichuan pepper",
        "sichuan pepper": "sichuan pepper",
        "cardamom": "cardamom",
        "cardamome": "cardamom",
        "green cardamom": "cardamom",
        "ginger": "ginger",
        "gingembre": "ginger",
        "nutmeg": "nutmeg",
        "noix de muscade": "nutmeg",
        "saffron": "saffron",
        "safran": "saffron",
        "cumin": "cumin",
        "star anise": "anise",
        "anise": "anise",
        "anis": "anise",

        # Aromatic/herbal notes
        "lavender": "lavender",
        "lavande": "lavender",
        "french lavender": "lavender",
        "lavandin": "lavender",
        "rosemary": "rosemary",
        "romarin": "rosemary",
        "thyme": "thyme",
        "thym": "thyme",
        "basil": "basil",
        "basilic": "basil",
        "sweet basil": "basil",
        "mint": "mint",
        "menthe": "mint",
        "peppermint": "mint",
        "spearmint": "mint",
        "sage": "sage",
        "clary sage": "clary sage",
        "sauge": "sage",
        "oregano": "oregano",
        "tarragon": "tarragon",
        "estragon": "tarragon",
        "artemisia": "artemisia",
        "wormwood": "artemisia",
        "absinthe": "artemisia",

        # Balsamic/resinous notes
        "vanilla": "vanilla",
        "vanille": "vanilla",
        "madagascar vanilla": "vanilla",
        "bourbon vanilla": "vanilla",
        "vanilla bean": "vanilla",
        "tonka": "tonka bean",
        "tonka bean": "tonka bean",
        "feve tonka": "tonka bean",
        "benzoin": "benzoin",
        "styrax": "benzoin",
        "frankincense": "frankincense",
        "olibanum": "frankincense",
        "encens": "frankincense",
        "myrrh": "myrrh",
        "myrrhe": "myrrh",
        "labdanum": "labdanum",
        "cistus": "labdanum",
        "rockrose": "labdanum",
        "amber": "amber",
        "ambre": "amber",
        "ambergris": "ambergris",
        "grey amber": "ambergris",
        "copal": "copal",
        "elemi": "elemi",
        "opoponax": "opoponax",

        # Mossy notes
        "oakmoss": "oakmoss",
        "oak moss": "oakmoss",
        "mousse de chene": "oakmoss",
        "evernia prunastri": "oakmoss",
        "treemoss": "treemoss",
        "tree moss": "treemoss",
        "evernia furfuracea": "treemoss",

        # Musk notes
        "musk": "musk",
        "musc": "musk",
        "white musk": "white musk",
        "clean musk": "white musk",

        # Fruity notes
        "apple": "apple",
        "pomme": "apple",
        "green apple": "green apple",
        "red apple": "apple",
        "peach": "peach",
        "peche": "peach",
        "apricot": "apricot",
        "abricot": "apricot",
        "pear": "pear",
        "poire": "pear",
        "plum": "plum",
        "prune": "plum",
        "blackcurrant": "blackcurrant",
        "cassis": "blackcurrant",
        "black currant": "blackcurrant",
        "raspberry": "raspberry",
        "framboise": "raspberry",
        "strawberry": "strawberry",
        "fraise": "strawberry",
        "cherry": "cherry",
        "cerise": "cherry",
        "black cherry": "cherry",
        "fig": "fig",
        "figue": "fig",
        "coconut": "coconut",
        "coco": "coconut",
        "pineapple": "pineapple",
        "ananas": "pineapple",
        "mango": "mango",
        "mangue": "mango",
        "melon": "melon",
        "watermelon": "watermelon",
        "lychee": "lychee",
        "litchi": "lychee",
        "passion fruit": "passion fruit",
        "passionfruit": "passion fruit",
        "fruit de la passion": "passion fruit",
        "banana": "banana",
        "banane": "banana",
        "grape": "grape",
        "raisin": "grape",

        # Green notes
        "green notes": "green",
        "galbanum": "galbanum",
        "violet leaf": "violet leaf",
        "fig leaf": "fig leaf",
        "grass": "grass",
        "fresh grass": "grass",
        "green grass": "grass",
        "bamboo": "bamboo",
        "tea": "tea",
        "green tea": "green tea",
        "black tea": "black tea",
        "mate": "mate",
        "yerba mate": "mate",

        # Aquatic notes
        "marine": "marine",
        "sea notes": "marine",
        "oceanic": "marine",
        "sea salt": "sea salt",
        "salt": "sea salt",
        "water": "water",
        "rain": "rain",
        "ozone": "ozone",
        "ozonic": "ozone",
        "calone": "calone",
        "watermelon": "watermelon",
        "seaweed": "seaweed",
        "algae": "seaweed",

        # Gourmand notes
        "chocolate": "chocolate",
        "cocoa": "chocolate",
        "cacao": "chocolate",
        "coffee": "coffee",
        "cafe": "coffee",
        "espresso": "coffee",
        "caramel": "caramel",
        "toffee": "caramel",
        "honey": "honey",
        "miel": "honey",
        "almond": "almond",
        "amande": "almond",
        "bitter almond": "almond",
        "praline": "praline",
        "hazelnut": "hazelnut",
        "noisette": "hazelnut",
        "cotton candy": "cotton candy",
        "candy": "candy",

        # Leather notes
        "leather": "leather",
        "cuir": "leather",
        "suede": "suede",
        "daim": "suede",

        # Tobacco notes
        "tobacco": "tobacco",
        "tabac": "tobacco",
        "tobacco leaf": "tobacco",

        # Animalic notes
        "castoreum": "castoreum",
        "civet": "civet",
        "hyraceum": "hyraceum",
    }

    # Note categories for grouping
    NOTE_CATEGORIES: Dict[str, List[str]] = {
        "citrus": [
            "bergamot", "lemon", "orange", "blood orange", "bitter orange",
            "grapefruit", "mandarin", "lime", "yuzu", "pomelo", "citron",
        ],
        "floral": [
            "rose", "jasmine", "tuberose", "ylang ylang", "gardenia", "lily",
            "lily of the valley", "lilac", "violet", "iris", "peony",
            "magnolia", "frangipani", "carnation", "freesia", "heliotrope",
            "cherry blossom", "geranium", "mimosa", "osmanthus", "honeysuckle",
            "neroli", "orange blossom", "petitgrain",
        ],
        "woody": [
            "sandalwood", "cedar", "vetiver", "patchouli", "oud", "guaiacwood",
            "birch", "oak", "cypress", "pine", "fir", "ebony", "teak", "driftwood",
        ],
        "spicy": [
            "cinnamon", "clove", "pepper", "pink pepper", "sichuan pepper",
            "cardamom", "ginger", "nutmeg", "saffron", "cumin", "anise",
        ],
        "aromatic": [
            "lavender", "rosemary", "thyme", "basil", "mint", "sage",
            "clary sage", "oregano", "tarragon", "artemisia",
        ],
        "balsamic": [
            "vanilla", "tonka bean", "benzoin", "frankincense", "myrrh",
            "labdanum", "amber", "ambergris", "copal", "elemi", "opoponax",
        ],
        "mossy": [
            "oakmoss", "treemoss",
        ],
        "musk": [
            "musk", "white musk",
        ],
        "fruity": [
            "apple", "green apple", "peach", "apricot", "pear", "plum",
            "blackcurrant", "raspberry", "strawberry", "cherry", "fig",
            "coconut", "pineapple", "mango", "melon", "lychee",
            "passion fruit", "banana", "grape",
        ],
        "green": [
            "galbanum", "violet leaf", "fig leaf", "grass", "bamboo",
            "tea", "green tea", "black tea", "mate",
        ],
        "aquatic": [
            "marine", "sea salt", "water", "rain", "ozone", "calone", "seaweed",
        ],
        "gourmand": [
            "chocolate", "coffee", "caramel", "honey", "almond", "praline",
            "hazelnut", "cotton candy", "candy",
        ],
        "leather": [
            "leather", "suede",
        ],
        "tobacco": [
            "tobacco",
        ],
        "animalic": [
            "castoreum", "civet", "hyraceum", "ambergris",
        ],
    }

    def __init__(self):
        """Initialize normalizer with compiled patterns."""
        self._build_reverse_mappings()

    def _build_reverse_mappings(self) -> None:
        """Build reverse lookup structures."""
        # Canonical to all variations
        self._canonical_to_variations: Dict[str, Set[str]] = {}
        for variation, canonical in self.NOTE_MAPPINGS.items():
            if canonical not in self._canonical_to_variations:
                self._canonical_to_variations[canonical] = set()
            self._canonical_to_variations[canonical].add(variation)

        # Note to category
        self._note_to_category: Dict[str, str] = {}
        for category, notes in self.NOTE_CATEGORIES.items():
            for note in notes:
                self._note_to_category[note] = category

    def normalize(self, note: str) -> str:
        """
        Normalize a note name to its canonical form.

        Args:
            note: Raw note name

        Returns:
            Canonical note name
        """
        # Clean input
        note_clean = note.lower().strip()

        # Remove common prefixes/suffixes
        note_clean = re.sub(r"\b(absolute|essential oil|oil|extract|accord)\b", "", note_clean)
        note_clean = re.sub(r"\s+", " ", note_clean).strip()

        # Check direct mapping
        if note_clean in self.NOTE_MAPPINGS:
            return self.NOTE_MAPPINGS[note_clean]

        # Check partial matches (require minimum 4 chars to avoid false positives
        # like "is" matching "iris" or "or" matching "orange")
        if len(note_clean) >= 4:
            for variation, canonical in self.NOTE_MAPPINGS.items():
                if len(variation) >= 4 and (variation in note_clean or note_clean in variation):
                    return canonical

        # Return cleaned version if no mapping found
        return note_clean

    def normalize_list(self, notes: List[str]) -> List[str]:
        """
        Normalize a list of notes.

        Args:
            notes: List of raw note names

        Returns:
            List of canonical note names (deduplicated)
        """
        normalized = []
        seen = set()

        for note in notes:
            canonical = self.normalize(note)
            if canonical not in seen:
                normalized.append(canonical)
                seen.add(canonical)

        return normalized

    def get_category(self, note: str) -> Optional[str]:
        """
        Get the category for a note.

        Args:
            note: Note name (raw or canonical)

        Returns:
            Category name or None
        """
        canonical = self.normalize(note)
        return self._note_to_category.get(canonical)

    def get_all_variations(self, canonical_note: str) -> Set[str]:
        """
        Get all known variations of a canonical note.

        Args:
            canonical_note: Canonical note name

        Returns:
            Set of all known variations
        """
        return self._canonical_to_variations.get(canonical_note, {canonical_note})

    def find_similar_notes(self, note: str) -> List[Tuple[str, float]]:
        """
        Find notes similar to the input.

        Uses simple character matching for now.

        Args:
            note: Input note name

        Returns:
            List of (note, similarity_score) tuples
        """
        note_lower = note.lower().strip()
        results = []

        for canonical in self._canonical_to_variations.keys():
            # Check for substring match
            if note_lower in canonical or canonical in note_lower:
                similarity = min(len(note_lower), len(canonical)) / max(len(note_lower), len(canonical))
                results.append((canonical, similarity))
            # Check for common prefix
            elif note_lower[:3] == canonical[:3]:
                similarity = 0.5
                results.append((canonical, similarity))

        # Sort by similarity descending
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:5]

    def extract_notes_from_text(self, text: str) -> List[str]:
        """
        Extract note names from free-form text.

        Args:
            text: Text possibly containing note names

        Returns:
            List of detected note names
        """
        found_notes = []
        text_lower = text.lower()

        # Check each canonical note
        for canonical, variations in self._canonical_to_variations.items():
            for variation in variations:
                # Word boundary matching
                pattern = r'\b' + re.escape(variation) + r'\b'
                if re.search(pattern, text_lower):
                    if canonical not in found_notes:
                        found_notes.append(canonical)
                    break

        return found_notes


# Singleton instance for convenience
_normalizer = None


def get_normalizer() -> NoteNormalizer:
    """Get or create the global normalizer instance."""
    global _normalizer
    if _normalizer is None:
        _normalizer = NoteNormalizer()
    return _normalizer


def normalize_note(note: str) -> str:
    """Convenience function to normalize a single note."""
    return get_normalizer().normalize(note)


def normalize_notes(notes: List[str]) -> List[str]:
    """Convenience function to normalize a list of notes."""
    return get_normalizer().normalize_list(notes)
