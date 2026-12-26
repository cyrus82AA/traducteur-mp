# Traducteur MP — Dictée vocale persane / française

Application Windows de dictée vocale : tu parles en **persan** ou en
**français**, et le texte est écrit directement à l'endroit du curseur,
dans n'importe quelle application (Word, navigateur, messagerie…).

- Raccourci global, comme Windows+H : **Win+Alt+H** par défaut (modifiable).
- Transcrit via l'API de ton choix : **Mistral (Voxtral)**, **OpenAI
  (Whisper)** ou **Gemini**.
- Langue : détection automatique, persan (`fa`) ou français (`fr`).
- Le texte est collé par presse-papiers (Ctrl+V simulé), ce qui gère
  correctement l'écriture persane et tous les caractères Unicode.

> Note : le projet initial de ce dépôt (traduction de fichiers MP3) n'est
> pas encore implémenté. Cette application de dictée est le premier outil
> livré.

## Installation (Windows)

### Option 1 — sans rien installer (recommandé)

1. Va sur la page [**Releases**](https://github.com/cyrus82AA/traducteur-mp/releases) du dépôt.
2. Télécharge **`Dictee.exe`** de la dernière version.
3. Double-clique dessus : l'application démarre, rien d'autre à installer.

### Option 2 — avec Python

1. Installe [Python 3.11+](https://www.python.org/downloads/) en cochant
   « Add python.exe to PATH ».
2. Dans un terminal, depuis le dossier du projet :

   ```bash
   py -m pip install -r requirements.txt
   py dictee.py
   ```

3. Clique sur **Réglages**, choisis ton fournisseur et colle ta clé API :
   - Mistral : [console.mistral.ai](https://console.mistral.ai) (clé API)
   - OpenAI : [platform.openai.com](https://platform.openai.com/api-keys)
   - Gemini : [aistudio.google.com](https://aistudio.google.com/apikey)

La configuration (et les clés) est enregistrée dans
`%USERPROFILE%\.dictee\config.json`, uniquement sur ton poste.

## Utilisation

1. Laisse la petite fenêtre « Dictée » ouverte (elle reste au premier plan).
2. Clique dans le champ de texte où tu veux écrire.
3. Appuie sur **Win+Alt+H**, parle, puis rappuie sur **Win+Alt+H** :
   l'audio est envoyé à l'API, puis le texte est collé sur place.

Tu peux dicter en persan, en français, ou alterner les deux en mode
« Détection automatique ».

### Pourquoi pas Win+H ?

Windows 10/11 réserve déjà **Win+H** à sa propre dictée vocale Microsoft :
l'application ne peut pas s'en emparer. Le raccourci par défaut est donc
**Win+Alt+H**, et tu peux choisir ce que tu veux dans les réglages
(ex. `ctrl+shift+d`, `win+alt+p`, `ctrl+f5`…).

## Structure

- `dictee.py` : interface et orchestration (enregistrement, transcription, collage).
- `providers.py` : appels aux API Mistral, OpenAI et Gemini.
- `audio.py` : capture micro 16 kHz mono et fabrication du WAV.
- `hotkey.py` : raccourci clavier global Windows (RegisterHotKey).
- `paste.py` : copie dans le presse-papiers et Ctrl+V simulé.
- `config.py` : sauvegarde de la configuration dans le profil utilisateur.
- `tests/` : tests automatisés (sans micro ni clé API).

## Tests

```bash
python -m unittest discover -s tests -t . -v
```

Les tests couvrent la configuration, les trois fournisseurs API (HTTP
simulé) et la fabrication du WAV. La capture micro, le raccourci global et
le collage ne peuvent être testés que sous Windows, en conditions réelles.
