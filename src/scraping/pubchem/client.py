"""PubChem API client for fetching molecular data."""

import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import requests

from src.config import settings


@dataclass
class CompoundData:
    """Chemical compound data from PubChem."""

    cid: int
    name: str
    cas_number: Optional[str] = None
    molecular_formula: Optional[str] = None
    molecular_weight: Optional[float] = None
    smiles: Optional[str] = None
    inchi: Optional[str] = None
    inchi_key: Optional[str] = None
    iupac_name: Optional[str] = None
    synonyms: List[str] = None

    def __post_init__(self):
        if self.synonyms is None:
            self.synonyms = []

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "pubchem_cid": self.cid,
            "name": self.name,
            "cas_number": self.cas_number,
            "molecular_formula": self.molecular_formula,
            "molecular_weight": self.molecular_weight,
            "smiles": self.smiles,
            "inchi": self.inchi,
            "inchi_key": self.inchi_key,
            "iupac_name": self.iupac_name,
            "synonyms": self.synonyms,
        }


class PubChemClient:
    """
    Client for PubChem REST API.

    Fetches molecular data for fragrance compounds:
    - Molecular formula and weight
    - SMILES notation
    - InChI identifiers
    - Synonyms and CAS numbers

    API Documentation: https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest
    """

    BASE_URL = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"

    def __init__(self, delay: float = 0.5):
        """
        Initialize PubChem client.

        Args:
            delay: Delay between API requests (seconds)
        """
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": settings.user_agent,
            "Accept": "application/json",
        })
        self._last_request = 0.0

    def _rate_limit(self) -> None:
        """Apply rate limiting."""
        elapsed = time.time() - self._last_request
        if elapsed < self.delay:
            time.sleep(self.delay - elapsed)
        self._last_request = time.time()

    def _request(self, endpoint: str) -> Optional[Dict[str, Any]]:
        """Make API request."""
        self._rate_limit()

        url = f"{self.BASE_URL}/{endpoint}"

        try:
            response = self.session.get(url, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"PubChem API error: {e}")
            return None
        except ValueError:
            print(f"Invalid JSON response from PubChem")
            return None

    def get_compound_by_cid(self, cid: int) -> Optional[CompoundData]:
        """
        Get compound data by PubChem Compound ID.

        Args:
            cid: PubChem Compound ID

        Returns:
            CompoundData or None if not found
        """
        # Get basic properties
        props = self._get_properties(cid)
        if not props:
            return None

        # Get synonyms (includes CAS numbers)
        synonyms = self._get_synonyms(cid)

        # Extract CAS number from synonyms
        cas_number = None
        for syn in synonyms:
            if self._is_cas_number(syn):
                cas_number = syn
                break

        return CompoundData(
            cid=cid,
            name=props.get("Title", f"CID-{cid}"),
            cas_number=cas_number,
            molecular_formula=props.get("MolecularFormula"),
            molecular_weight=props.get("MolecularWeight"),
            smiles=props.get("CanonicalSMILES"),
            inchi=props.get("InChI"),
            inchi_key=props.get("InChIKey"),
            iupac_name=props.get("IUPACName"),
            synonyms=synonyms[:20],  # Limit synonyms
        )

    def get_compound_by_name(self, name: str) -> Optional[CompoundData]:
        """
        Get compound data by name.

        Args:
            name: Compound name (common name, IUPAC, etc.)

        Returns:
            CompoundData or None if not found
        """
        # Search for compound
        cids = self._search_by_name(name)
        if not cids:
            return None

        # Get data for first match
        return self.get_compound_by_cid(cids[0])

    def get_compound_by_cas(self, cas_number: str) -> Optional[CompoundData]:
        """
        Get compound data by CAS registry number.

        Args:
            cas_number: CAS registry number (e.g., "78-70-6")

        Returns:
            CompoundData or None if not found
        """
        # Search by CAS number (treated as synonym)
        endpoint = f"compound/name/{cas_number}/cids/JSON"
        data = self._request(endpoint)

        if not data or "IdentifierList" not in data:
            return None

        cids = data["IdentifierList"].get("CID", [])
        if not cids:
            return None

        compound = self.get_compound_by_cid(cids[0])
        if compound:
            compound.cas_number = cas_number

        return compound

    def get_compounds_batch(
        self,
        identifiers: List[str],
        id_type: str = "name",
    ) -> List[CompoundData]:
        """
        Get multiple compounds in batch.

        Args:
            identifiers: List of compound identifiers
            id_type: Type of identifier ("name", "cas", "cid")

        Returns:
            List of CompoundData objects
        """
        results = []

        for identifier in identifiers:
            try:
                if id_type == "cid":
                    compound = self.get_compound_by_cid(int(identifier))
                elif id_type == "cas":
                    compound = self.get_compound_by_cas(identifier)
                else:
                    compound = self.get_compound_by_name(identifier)

                if compound:
                    results.append(compound)
                    print(f"Found: {identifier} -> CID {compound.cid}")
                else:
                    print(f"Not found: {identifier}")

            except Exception as e:
                print(f"Error fetching {identifier}: {e}")

        return results

    def _get_properties(self, cid: int) -> Optional[Dict[str, Any]]:
        """Get compound properties."""
        properties = [
            "Title",
            "MolecularFormula",
            "MolecularWeight",
            "CanonicalSMILES",
            "InChI",
            "InChIKey",
            "IUPACName",
        ]
        props_str = ",".join(properties)

        endpoint = f"compound/cid/{cid}/property/{props_str}/JSON"
        data = self._request(endpoint)

        if not data or "PropertyTable" not in data:
            return None

        props_list = data["PropertyTable"].get("Properties", [])
        if not props_list:
            return None

        return props_list[0]

    def _get_synonyms(self, cid: int) -> List[str]:
        """Get compound synonyms."""
        endpoint = f"compound/cid/{cid}/synonyms/JSON"
        data = self._request(endpoint)

        if not data or "InformationList" not in data:
            return []

        info_list = data["InformationList"].get("Information", [])
        if not info_list:
            return []

        return info_list[0].get("Synonym", [])

    def _search_by_name(self, name: str) -> List[int]:
        """Search for compound CIDs by name."""
        endpoint = f"compound/name/{name}/cids/JSON"
        data = self._request(endpoint)

        if not data or "IdentifierList" not in data:
            return []

        return data["IdentifierList"].get("CID", [])

    @staticmethod
    def _is_cas_number(text: str) -> bool:
        """Check if text is a CAS registry number."""
        import re
        # CAS format: digits-digits-digit (e.g., 78-70-6)
        return bool(re.match(r"^\d{2,7}-\d{2}-\d$", text))


def update_allergens_from_pubchem():
    """
    Update allergen database with PubChem molecular data.

    Fetches molecular formulas, weights, and SMILES for all 26 allergens.
    """
    from src.database.connection import SessionLocal
    from src.database.models.allergen import Allergen

    client = PubChemClient()
    db = SessionLocal()

    try:
        allergens = db.query(Allergen).filter(Allergen.smiles.is_(None)).all()

        print(f"Updating {len(allergens)} allergens from PubChem...")

        for allergen in allergens:
            if allergen.cas_number:
                compound = client.get_compound_by_cas(allergen.cas_number)
            else:
                compound = client.get_compound_by_name(allergen.common_name)

            if compound:
                allergen.molecular_formula = compound.molecular_formula
                allergen.molecular_weight = compound.molecular_weight
                allergen.smiles = compound.smiles
                allergen.pubchem_cid = compound.cid
                print(f"Updated: {allergen.common_name}")
            else:
                print(f"Not found: {allergen.common_name}")

        db.commit()
        print("Database updated successfully")

    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    update_allergens_from_pubchem()
