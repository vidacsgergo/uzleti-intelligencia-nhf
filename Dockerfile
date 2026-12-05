FROM python:3.11-slim

# Ne pufferelje a Python a kimenetet (azonnal latszik a log),
# es ne gyartson .pyc fajlokat a bemountolt kodhoz.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /opt/project

# A csomagokat kulon retegben telepitjuk: ha csak a kod valtozik,
# ezt a reteget a Docker gyorsitotarbol veszi, nem telepit ujra.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# A kodot NEM masoljuk be: a compose bemountolja ./-t ide futasidoben,
# igy a gepen szerkesztett kodot azonnal latja a kontener.

# A pipeline/ csomag importalhato legyen barhonnan.
ENV PYTHONPATH=/opt/project