# Traducteur MP3

Application Python pour traduire directement un fichier MP3 en français avec l’API Mistral. Le MP3 est envoyé audio dans la requête et l’application affiche uniquement la traduction, sans transcription originale.

## Utilisation

1. Installez Python 3.10 ou une version plus récente.
2. Lancez `python traducteur_mp3.py`.
3. Collez votre clé API Mistral dans la fenêtre. Vous pouvez aussi définir la variable d’environnement `MISTRAL_API_KEY`.
4. Choisissez un fichier MP3 et, si vous la connaissez, sa langue d’origine.
5. Cliquez sur **Traduire**, puis **Enregistrer la traduction** pour créer un fichier texte.

La clé API n’est pas enregistrée dans le projet. L’utilisation de l’API peut consommer des crédits.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Documentation API

La traduction audio directe utilise la fonction `input_audio` de l’API Mistral : [Audio in chat completions](https://docs.mistral.ai/studio/audio/audio-in-chat).
