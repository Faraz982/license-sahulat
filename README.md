# Licence Sahulat: Punjab Driving Licence Guide

A chatbot that answers Punjab driving licence questions in English, Urdu and Roman Urdu.
Answers come only from the knowledge base (`data/license_kb.csv`) and always show their source.
When the answer is not in the records, it says so and points to DLIMS.

## How it works
- TF-IDF search (word and character n-grams) with cosine similarity
- No LLM and no generated answers: text is copied from the retrieved passage
- Input limit of 500 characters, HTML stripped, prompt-injection and scam-passage filtering
- CNIC and phone numbers are masked

## Run locally
    pip install -r requirements.txt
    streamlit run app.py

## Files
- `app.py`: Streamlit interface and admin page
- `retrieval.py`: knowledge base loading and search
- `preprocessing.py`: text cleaning
- `security.py`: input and passage safety checks
- `answer.py`: builds the answer from retrieved passages
- `config.py`: settings
- `eval.py`: Recall@3 on `data/test_queries.csv`

Always confirm details at dlims.punjab.gov.pk or your nearest licence centre.