# Quotes Website (Flask)

Generate quote images from an uploaded Excel file.
- Column A: Quote
- Column B: Author

## Local
```
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Deploy to Render
- Build: `pip install -r requirements.txt`
- Start: `gunicorn app:app`
(Optional) Add persistent disk if you need outputs to persist across deploys.
