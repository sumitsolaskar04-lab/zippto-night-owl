# ZIPPTO Night Owl — Streamlit Dashboard

This is the Streamlit deployment version of the ZIPPTO Night Owl dashboard.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Deploy
Push `app.py`, `requirements.txt`, and this README to the GitHub repository.
On Streamlit Community Cloud, select the repository, branch, and `app.py` as the main file.

## Important
This build uses the validated M1–M4 summary figures embedded in the application.
It is a static analytical snapshot, not an automated CSV refresh pipeline.
The source analysis scripts and original CSV outputs remain the audit trail.
