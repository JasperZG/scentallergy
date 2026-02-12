# ScentAllergy - Fragrance Allergen Prediction System

A sophisticated machine learning system to predict the presence and concentration of the 26 EU-regulated fragrance allergens in commercial perfumes.

## The Problem

Most perfume labels only say "fragrance" or "parfum" without disclosing specific allergenic compounds. This leaves individuals with fragrance sensitivities unable to identify safe products. While EU regulations require disclosure of 26 specific allergens above threshold concentrations, US products have no such requirement.

## The Solution

ScentAllergy reverse-engineers proprietary formulations using publicly available information:
- Scent descriptions and note pyramids
- Brand patterns and formulation styles
- Release years and reformulation history
- Chemical knowledge of natural materials
- Supervised learning on EU products with disclosed allergens

## Quick Start

### Prerequisites

- Python 3.10+
- Git
- SQLite (default) or PostgreSQL 14+ (production)

### Installation

```bash
# Clone the repository
git clone https://github.com/JasperZG/scentallergy.git
cd scentallergy

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment template
cp .env.example .env
# Edit .env with your database credentials

# Initialize database and seed data
python scripts/seed_database.py

# Run the API
python run.py
```

### API Documentation

Once running, access the API documentation at:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Project Structure

```
scentallergy/
├── src/
│   ├── api/              # FastAPI application
│   ├── database/         # SQLAlchemy models and migrations
│   ├── prediction/       # Rule-based prediction engine
│   ├── scraping/         # Data collection scrapers
│   ├── ml/               # Machine learning models (future)
│   └── chemistry/        # RDKit chemical analysis (future)
├── data/
│   ├── raw/              # Raw scraped data
│   ├── processed/        # Cleaned datasets
│   └── models/           # Trained ML models
├── tests/                # Test suite
├── scripts/              # Utility scripts
└── notebooks/            # Jupyter notebooks
```

## The 26 EU-Regulated Allergens

| Allergen | CAS Number | Primary Sources |
|----------|------------|-----------------|
| Limonene | 5989-27-5 | Citrus oils |
| Linalool | 78-70-6 | Lavender, bergamot |
| Geraniol | 106-24-1 | Rose, geranium |
| Citronellol | 106-22-9 | Rose, geranium |
| Coumarin | 91-64-5 | Tonka bean |
| Eugenol | 97-53-0 | Clove, cinnamon |
| ... | ... | ... |

See [EU Cosmetics Regulation (EC) No 1223/2009](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A02009R1223-20231201) for the complete list.

## API Endpoints

### Predictions
- `POST /api/predictions/` - Predict allergens for a perfume
- `POST /api/predictions/batch` - Batch analysis
- `GET /api/predictions/product/{id}` - Predict for stored product

### Products
- `GET /api/products/` - List products
- `GET /api/products/search` - Search products
- `POST /api/products/` - Add new product

### Allergens
- `GET /api/allergens/` - List all 26 allergens
- `GET /api/allergens/{id}` - Get allergen details
- `GET /api/allergens/by-cas/{cas}` - Lookup by CAS number

### Users
- `POST /api/users/` - Create account
- `PATCH /api/users/{id}/profile` - Update allergy profile
- `POST /api/users/{id}/risk-score` - Calculate personalized risk

## Development

```bash
# Run with auto-reload
python run.py --reload

# Run tests
pytest

# Format code
black src tests
isort src tests

# Type checking
mypy src
```

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests
5. Submit a pull request

## Contact

- GitHub: [@JasperZG](https://github.com/JasperZG)
- Repository: https://github.com/JasperZG/scentallergy
