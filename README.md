# 🛡️ Disinfo Detector

**AI-powered misinformation analysis and fact-checking assistant.**

Disinfo Detector is a Python-based application that uses multiple AI models to analyze news, identify potentially misleading information, and generate a unified analytical conclusion.

## ✨ Features

- **Multi-AI Analysis** — uses Google Gemini, OpenRouter, and Groq.
- **Unified AI Conclusion** — combines model outputs into one comprehensive report.
- **Misinformation Detection** — evaluates credibility indicators and potential red flags.
- **File Analysis** — supports document and image-based analysis.
- **Multilingual Interface** — English, Ukrainian, Russian, and Polish.
- **Analysis History** — keeps track of previous analyses.
- **Modern Interпаface** — built with Streamlit.

## 🤖 AI Providers

| Provider      | Model                 |
| ------------- | --------------------- |
| Google Gemini | Gemini 3.5 Flash Lite |
| OpenRouter    | Free model routing    |
| Groq          | GPT-OSS 120B          |

*Model availability may change over time.*

## 🛠️ Technology Stack

- Python
- Streamlit
- Google Gemini API
- OpenRouter API
- Groq API

## 🚀 Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/Disinfo-Detector.git
cd Disinfo-Detector
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

**Windows:**

```powershell
.venv\Scripts\activate
```

### 4. Install dependencies

```bash
pip install streamlit python-dotenv google-genai python-docx openai groq pypdf
```

### 5. Configure API keys

Create a `.env` file in the project directory and add your API keys using the variable names expected by the application.

Never share or upload your API keys.

### 6. Run the application

```bash
streamlit run app.py
```

## ⚠️ Disclaimer

Disinfo Detector is an experimental AI-assisted analysis tool. Its results are not definitive proof that information is true or false. AI-generated assessments may contain errors and should be checked against reliable independent sources.

## 👨‍💻 Project

**Disinfo Detector**
An independent project focused on exploring how artificial intelligence can support media literacy and misinformation analysis.
