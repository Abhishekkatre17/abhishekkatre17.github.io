# Train your own French tutor ("Camille")

Camille is the AI teacher inside [French Coach](https://abhishekkatre17.github.io/french-coach.html). By default she runs on Claude. This kit trains a small **open** model to play Camille, so she can run **free and offline on your own laptop**.

It uses [Unsloth](https://github.com/unslothai/unsloth) for fast, low-memory fine-tuning on a free Google Colab GPU.

## What's here

| File | What it is |
|---|---|
| `Train_Camille_with_Unsloth.ipynb` | Colab notebook: loads a small open model, trains it on the data below, tests it, and exports a `.gguf` file |
| `build_dataset.py` | Builds the training data from French Coach's own 12-week course |
| `camille_train.jsonl` / `camille_eval.jsonl` | Ready-made data: 847 training and 44 test conversations, in English and Hindi |

## Where the training data comes from

No AI model wrote it. `build_dataset.py` reads the phrases, vocabulary, Hindi meanings and Devanagari pronunciation from `french-coach.html`. It then creates realistic learner mistakes with rules (wrong gender, missing elision, dropped accents, *je suis 25 ans* instead of *j'ai 25 ans*, *je veux* instead of the polite *je voudrais*, tu/vous), plus perfect answers, vocabulary questions and translation tasks. Every answer is in the exact JSON format French Coach expects from Camille.

Rebuild it any time after editing the course:

```bash
python build_dataset.py --html ../french-coach.html
```

## Steps

1. Open the notebook in Colab: **[Open in Colab](https://colab.research.google.com/github/abhishekkatre17/abhishekkatre17.github.io/blob/main/tutor-training/Train_Camille_with_Unsloth.ipynb)**
2. `Runtime → Change runtime type → T4 GPU`, then run every cell (about 20–30 minutes).
3. Download the `.gguf` file it produces (about 2.5 GB).
4. Install [Ollama](https://ollama.com), then put a `Modelfile` next to the `.gguf` file containing `FROM ./your-file-name.gguf`, and run `ollama create camille -f Modelfile`.
5. Allow French Coach to reach Ollama (one time):
   - Mac: `launchctl setenv OLLAMA_ORIGINS "https://abhishekkatre17.github.io,null"`
   - Windows: `setx OLLAMA_ORIGINS "https://abhishekkatre17.github.io,null"`

   Then restart Ollama.
6. In French Coach: **Settings → Connect Camille → My own model**. Server `http://localhost:11434/v1`, model `camille`, then **Save & test**.

## Honest limits

- An 850-example, 4-billion-parameter model is much weaker than Claude. It will handle the course's common mistakes well, but it will make errors on free conversation. More and more varied data is the main way to improve it.
- It only works on the computer running Ollama. Friends using the public site keep using their own Claude key.
- Rules-based data is clean but repetitive. A good next step is to add real practice conversations that you have checked yourself.

## Licences

Unsloth's core package is Apache 2.0 (some optional parts, such as Unsloth Studio, are AGPL-3.0). Check the licence of whichever base model you pick on Hugging Face before sharing your trained model.
